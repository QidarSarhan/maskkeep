"""Fictional generated data and public documentation examples only."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'skills' / 'maskkeep' / 'scripts' / 'maskkeep.py'
SPEC = importlib.util.spec_from_file_location('maskkeep', str(SCRIPT))
mv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mv)


def luhn_complete(prefix, length):
    stem = prefix + '0' * (length - len(prefix) - 1)
    return next(stem + str(digit) for digit in range(10) if mv.luhn(stem + str(digit)))


def make_eg_nid(century, y, m, d, gov, seq):
    return '{}{:02d}{:02d}{:02d}{}{:05d}'.format(century, y, m, d, gov, seq)


def make_iban(country, bban_length):
    bban = '0' * (bban_length - 1) + '1'
    expanded = bban + ''.join(str(ord(c) - 55) for c in country) + '00'
    return country + '{:02d}'.format(98 - int(expanded) % 97) + bban


class MaskkeepTests(unittest.TestCase):
    def kinds(self, text):
        return [item['type'] for item in mv.find_values(text)]

    def cli(self, *args, **kwargs):
        return subprocess.run([sys.executable, '-I', str(SCRIPT)] + list(args),
                              input=kwargs.get('data', b''), stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_metadata(self):
        self.assertEqual(set(mv.DETECTORS), set(mv.RISK))
        self.assertEqual(set(mv.DOCS), set(mv.RISK))

    def test_ibans(self):
        public = ('SA0380000000608010167519 AE070331234567890123456 '
                  'EG380019000500000000263180002 JO94CBJO0010000000000131000302 '
                  'KW81CBKU0000000000001234560101 BH67BMAG00001299123456 '
                  'QA58DOHB00001234567890ABCDEFG').split()
        for value in public:
            self.assertEqual(self.kinds(value), ['IBAN'], value[:2])
        for country, length in mv.COUNTRIES.items():
            value = make_iban(country, length - 4)
            self.assertEqual(self.kinds(value), ['IBAN'])
            self.assertNotIn('IBAN', self.kinds(value[:2] + '00' + value[4:]))
            self.assertNotIn('IBAN', self.kinds(value + '0'))

    def test_cards(self):
        for value in ('4111111111111111', '5555555555554444', '378282246310005'):
            self.assertIn('CARD', self.kinds(value))
        for value in (luhn_complete('9', 16), '1700000000000', '9999999999999', '4111111111111112'):
            self.assertNotIn('CARD', self.kinds(value))

    def test_eg(self):
        value = make_eg_nid(3, 0, 2, 29, '01', 1234)
        self.assertIn('EG_NID', self.kinds(value))
        self.assertEqual(mv.find_values('nid ' + value)[0]['confidence'], 'high')
        for params in ((3, 1, 13, 1, '01'), (3, 1, 4, 31, '01'),
                       (3, 0, 2, 30, '01'), (3, 1, 2, 29, '01'),
                       (4, 0, 1, 1, '01'), (3, 0, 1, 1, '99')):
            self.assertNotIn('EG_NID', self.kinds(make_eg_nid(*params, seq=0)))

    def test_sa_confidence(self):
        value = luhn_complete('2', 10)
        findings = mv.find_values(value)
        self.assertEqual(findings[0]['confidence'], 'low')
        self.assertEqual(mv.mask_text(value, findings)[0], value)
        self.assertEqual(mv.mask_text(value, findings, 'low')[0], '[REDACTED_SA_ID_01]')
        self.assertEqual(mv.find_values('رقم الهوية ' + value)[0]['confidence'], 'high')
        self.assertNotIn('SA_ID', self.kinds(value[:-1] + str((int(value[-1]) + 1) % 10)))

    def test_secrets(self):
        values = ['sk-ant-FAKE', 'sk-' + 'F' * 20, 'AKIA' + 'F' * 16,
                  'ghp_' + 'F' * 30, 'github_pat_' + 'F' * 40,
                  'rk_test_' + 'F' * 16, 'egy_sk_test_FAKEFAKE1234',
                  'xoxb-' + 'F' * 10, 'AIza' + 'F' * 35,
                  'eyJFAKEFAKE.eyJFAKEFAKE.FAKEFAKE']
        for value in values:
            self.assertEqual(self.kinds(value), ['SECRET'])
        self.assertNotIn('SECRET', self.kinds('sk-short ghp_short'))
        pem = '-----BEG' 'IN RSA PRIVATE KEY-----\r\nFAKE\r\n-----END RSA PRIVATE KEY-----'
        self.assertEqual(mv.mask_text(pem, mv.find_values(pem))[0], '[REDACTED_SECRET_01]')
        self.assertNotIn('SECRET', self.kinds(pem.replace('END RSA', 'END EC')))

    def test_email_phone(self):
        self.assertEqual(self.kinds('fake@example.com'), ['EMAIL'])
        self.assertNotIn('EMAIL', self.kinds('fake@example'))
        for value in ('+20 10 0000 0000', '00201000000000', '010 0000 0000', '0500000000'):
            self.assertIn('PHONE', self.kinds(value))
        self.assertNotIn('PHONE', self.kinds('99901000000000999'))

    def test_offsets_tokens_and_crlf(self):
        card = '4111111111111111'
        arabic = card.translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
        text = 'مرحبا ' + arabic + '\r\n4111 1111 1111 1111\r\n5555555555554444\r\nfake@example.com'
        findings = mv.find_values(text)
        self.assertEqual(mv.public_findings(text, findings)[0]['column'], 7)
        masked, tokens, summary = mv.mask_text(text, findings)
        self.assertEqual(masked.count('[REDACTED_CARD_01]'), 2)
        self.assertIn('[REDACTED_CARD_02]', masked)
        self.assertIn('[REDACTED_EMAIL_01]', masked)
        self.assertEqual(masked.count('\r\n'), 3)
        self.assertTrue(masked.startswith('مرحبا '))
        self.assertEqual(summary['total'], 4)

    def test_cli_and_mapping(self):
        value = 'fake@example.com'
        data = ('مرحبا\r\n' + value + '\r\n4111111111111111').encode('utf-8')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            output = Path(directory) / 'output'
            mapping = Path(directory) / 'map'
            restored = Path(directory) / 'restored'
            source.write_bytes(data)
            result = self.cli('mask', str(source), '-o', str(output), '--map', str(mapping), '--format', 'json')
            self.assertEqual(result.returncode, 0, result.stderr)
            for original in (value, '4111111111111111'):
                self.assertNotIn(original.encode(), result.stdout + result.stderr)
            self.assertTrue(json.loads(result.stdout)['reversible'])
            if os.name != 'nt':
                self.assertEqual(mapping.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.cli('mask', str(source), '--map', str(mapping)).returncode, 2)
            self.assertEqual(self.cli('mask', str(source), '--map', str(source)).returncode, 2)
            self.assertEqual(self.cli('mask', str(source), '--map', str(mapping), '--force', '-o', str(output)).returncode, 0)
            self.assertEqual(self.cli('unmask', str(output), '--map', str(mapping), '-o', str(restored)).returncode, 0)
            self.assertEqual(restored.read_bytes(), data)
            result = self.cli('unmask', '-', '--map', str(mapping), data=b'[REDACTED_EMAIL_99]')
            self.assertEqual(result.stdout, b'[REDACTED_EMAIL_99]')
            self.assertIn(b'unknown=1', result.stderr)
            self.assertEqual(self.cli('mask', '-', '--map', str(mapping), data=b'[REDACTED_EMAIL_01]').returncode, 2)
            mapping.write_text('{"version": 2, "tool": "maskkeep", "tokens": {}}', encoding='utf-8')
            self.assertEqual(self.cli('unmask', '-', '--map', str(mapping)).returncode, 2)

    def test_scan_and_filters(self):
        value = b'fake@example.com'
        for fmt in ('text', 'json'):
            result = self.cli('scan', '-', '--format', fmt, data=value)
            self.assertEqual(result.returncode, 0)
            self.assertNotIn(value, result.stdout + result.stderr)
        self.assertEqual(self.cli('scan', '-', '--fail-on-find', data=value).returncode, 1)
        self.assertEqual(self.cli('scan', '-', '--fail-on-find', data=b'plain').returncode, 0)
        self.assertEqual(self.cli('scan', '-', '--types', 'NOPE').returncode, 2)
        self.assertEqual(self.cli('scan', '-', '--types', 'CARD', '--fail-on-find', data=value).returncode, 0)
        result = self.cli('mask', '-', '--format', 'json', data=value)
        self.assertEqual(result.stdout, b'[REDACTED_EMAIL_01]')
        self.assertNotIn(value, result.stderr)
        self.assertIn(b'one-way', result.stderr)

    def test_size_and_console(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            source.write_bytes(b'12345')
            with mock.patch.object(mv, 'MAX_INPUT_BYTES', 4):
                with self.assertRaises(ValueError):
                    mv.read_input(str(source))
        stream = mock.Mock()
        stream.isatty.return_value = False
        with mock.patch.object(mv.sys, 'stdout', stream), mock.patch.object(mv.sys, 'stderr', stream):
            mv.reconfigure_streams()
        stream.reconfigure.assert_called_with(encoding='utf-8', errors='backslashreplace')


class RoundTwoTests(unittest.TestCase):
    kinds = MaskkeepTests.kinds
    cli = MaskkeepTests.cli

    def test_arabic_keywords(self):
        ids = ('رقم قومي', 'الرقم القومي', 'بطاقة', 'هوية', 'الهوية',
               'إقامة', 'اقامة', 'رقم الهوية')
        phones = ('جوال', 'موبايل', 'هاتف', 'تليفون', 'واتساب')
        for word in ids:
            self.assertIn(word, mv.ID_KEYWORDS)
            self.assertEqual(mv.find_values(word + ' ' + luhn_complete('2', 10))[0]['confidence'], 'high')
        for word in phones:
            self.assertIn(word, mv.PHONE_KEYWORDS)
            self.assertEqual(mv.find_values(word + ' 01000000000')[0]['confidence'], 'high')

    def test_digit_scripts_exact_offsets(self):
        fixtures = [('CARD', '4111111111111111'),
                    ('EG_NID', make_eg_nid(3, 0, 2, 29, '01', 1234)),
                    ('SA_ID', luhn_complete('2', 10)),
                    ('IBAN', 'SA0380000000608010167519'),
                    ('PHONE', '01000000000')]
        for alphabet in ('٠١٢٣٤٥٦٧٨٩', '۰۱۲۳۴۵۶۷۸۹'):
            for kind, value in fixtures:
                with self.subTest(kind=kind, alphabet=alphabet):
                    translated = value.translate(str.maketrans('0123456789', alphabet))
                    prefix, suffix = 'سطر أول\r\nمرحبا ', ' نهاية\r\n'
                    text = prefix + translated + suffix
                    findings = mv.find_values(text)
                    self.assertEqual(len(findings), 1)
                    self.assertEqual(findings[0]['type'], kind)
                    self.assertEqual((findings[0]['start'], findings[0]['end']),
                                     (len(prefix), len(prefix) + len(value)))
                    public = mv.public_findings(text, findings)[0]
                    self.assertEqual((public['line'], public['column'], public['length']), (2, 7, len(value)))
                    masked, _, _ = mv.mask_text(text, findings, 'low')
                    self.assertEqual(masked, prefix + '[REDACTED_{}_01]'.format(kind) + suffix)

    def test_overlap_iban_beats_card(self):
        card = '4111111111111111'
        bban = 'AB' + card
        expanded = bban + 'GB00'
        numeric = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in expanded)
        iban = 'GB{:02d}{}'.format(98 - int(numeric) % 97, bban)
        self.assertIn('CARD', self.kinds(iban[4:]))
        self.assertEqual(self.kinds(iban), ['IBAN'])
        self.assertEqual(mv.mask_text(iban, mv.find_values(iban))[0], '[REDACTED_IBAN_01]')

    def test_token_identity_and_numbering(self):
        # Shared tokens restore the first spelling seen, including later variants.
        text = 'fake@example.com\n4111111111111111\nother@example.com\n4111-1111-1111-1111\n5555555555554444\nfake@example.com'
        masked, tokens, summary = mv.mask_text(text, mv.find_values(text))
        self.assertEqual(masked.splitlines(), ['[REDACTED_EMAIL_01]', '[REDACTED_CARD_01]',
                         '[REDACTED_EMAIL_02]', '[REDACTED_CARD_01]', '[REDACTED_CARD_02]', '[REDACTED_EMAIL_01]'])
        self.assertEqual(len(tokens), 4)
        self.assertEqual(summary['total'], 6)

    def test_pem_single_token_and_bound(self):
        pem = '-----BEG' 'IN PRIVATE KEY-----\r\nFAKE\r\nFAKE\r\n-----END PRIVATE KEY-----'
        findings = mv.find_values(pem)
        self.assertEqual(len(findings), 1)
        self.assertEqual((findings[0]['start'], findings[0]['end']), (0, len(pem)))
        self.assertEqual(mv.mask_text(pem, findings)[0], '[REDACTED_SECRET_01]')
        oversized = pem.replace('FAKE\r\nFAKE', 'F' * 8193)
        self.assertNotIn('SECRET', self.kinds(oversized))

    def test_negative_boundaries_and_uae(self):
        self.assertEqual(self.kinds('0520000000'), ['PHONE'])
        for value in ('123', 'fake@example.c', 'sk-short', '059000000',
                      '1700000000000', '9999999999999'):
            self.assertEqual(self.kinds(value), [])
        for value in ('4111111111111111', make_eg_nid(3, 0, 1, 1, '01', 1234),
                      luhn_complete('2', 10), '01000000000'):
            self.assertEqual(self.kinds('999' + value + '999'), [])
        self.assertEqual(mv.find_values(make_eg_nid(3, 0, 1, 1, '01', 1234))[0]['confidence'], 'medium')

    @unittest.skipIf(os.name == 'nt', 'POSIX mode bits are not enforced on Windows')
    def test_mapping_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping = Path(directory) / 'map.json'
            result = self.cli('mask', '-', '--map', str(mapping), data=b'fake@example.com')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(mapping.stat().st_mode & 0o777, 0o600)

    def test_mapping_refusals_are_non_destructive(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output, mapping = [Path(directory) / name for name in ('input', 'output', 'map')]
            source.write_bytes(b'fake@example.com')
            mapping.write_bytes(b'existing map')
            output.write_bytes(b'existing output')
            for args in (('--map', str(mapping)), ('-o', str(output)),
                         ('--map', str(source), '--force'),
                         ('--map', str(output), '-o', str(output), '--force')):
                self.assertEqual(self.cli('mask', str(source), *args).returncode, 2)
            self.assertEqual(source.read_bytes(), b'fake@example.com')
            self.assertEqual(output.read_bytes(), b'existing output')
            self.assertEqual(mapping.read_bytes(), b'existing map')
            fresh = Path(directory) / 'fresh'
            result = self.cli('mask', '-', '--map', str(fresh), data=b'[REDACTED_EMAIL_01]')
            self.assertEqual(result.returncode, 2)
            self.assertFalse(fresh.exists())
            self.assertEqual(self.cli('mask', '-', '--map', str(fresh), '--force', data=b'[REDACTED_EMAIL_01]').returncode, 0)

    def test_mapping_roundtrip_and_unknown_single_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping = Path(directory) / 'map'
            original = 'مرحبا\r\nfake@example.com\r\n4111111111111111\r\nfake@example.com\r\n'.encode('utf-8')
            masked = self.cli('mask', '-', '--map', str(mapping), data=original)
            self.assertEqual(masked.returncode, 0, masked.stderr)
            restored = self.cli('unmask', '-', '--map', str(mapping), data=masked.stdout)
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertEqual(restored.stdout, original)
            mapping.write_text(json.dumps(dict(version=1, tool='maskkeep', tokens={
                '[REDACTED_EMAIL_01]': '[REDACTED_CARD_01]', '[REDACTED_CARD_01]': 'fictional'})), encoding='utf-8')
            result = self.cli('unmask', '-', '--map', str(mapping),
                              data=b'[REDACTED_EMAIL_01] [REDACTED_EMAIL_99] [REDACTED_EMAIL_99]')
            self.assertEqual(result.stdout, b'[REDACTED_CARD_01] [REDACTED_EMAIL_99] [REDACTED_EMAIL_99]')
            self.assertIn(b'unknown=2', result.stderr)
            for version, tool in ((2, 'maskkeep'), (1, 'other'), (True, 'maskkeep')):
                mapping.write_text(json.dumps(dict(version=version, tool=tool, tokens={})), encoding='utf-8')
                result = self.cli('unmask', '-', '--map', str(mapping))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b'')

    def test_all_fixture_values_absent_from_output(self):
        values = ['egy_sk_test_FAKEFAKEFAKEFAKE1234', 'SA0380000000608010167519',
                  '4111111111111111', make_eg_nid(3, 0, 1, 1, '01', 1234),
                  luhn_complete('2', 10), 'fake@example.com', '01000000000']
        values.extend(['AE070331234567890123456', 'EG380019000500000000263180002',
                       'JO94CBJO0010000000000131000302', 'KW81CBKU0000000000001234560101',
                       'BH67BMAG00001299123456', 'QA58DOHB00001234567890ABCDEFG',
                       '5555555555554444', '378282246310005', 'sk-ant-FAKE',
                       'sk-' + 'F' * 20, 'AKIA' + 'F' * 16, 'ghp_' + 'F' * 30,
                       'github_pat_' + 'F' * 40, 'rk_test_' + 'F' * 16,
                       'xoxb-' + 'F' * 10, 'AIza' + 'F' * 35,
                       'eyJFAKEFAKE.eyJFAKEFAKE.FAKEFAKE',
                       '+20 10 0000 0000', '00201000000000', '010 0000 0000', '0500000000',
                       '-----BEG' 'IN RSA PRIVATE KEY-----\r\nFAKE\r\n-----END RSA PRIVATE KEY-----',
                       '٤١١١١١١١١١١١١١١١'])
        data = ('\r\n'.join(values)).encode('utf-8')
        for command in ('scan', 'mask'):
            for fmt in ('text', 'json'):
                result = self.cli(command, '-', '--min-confidence', 'low', '--format', fmt, data=data)
                self.assertEqual(result.returncode, 0, result.stderr)
                for value in values:
                    self.assertNotIn(value.encode('utf-8'), result.stdout + result.stderr)
                if command == 'scan' and fmt == 'json':
                    payload = json.loads(result.stdout)
                    self.assertEqual(payload['count'], len(values))
                    for finding in payload['findings']:
                        self.assertEqual(set(finding), {'type', 'line', 'column', 'length', 'confidence'})
                if command == 'mask' and fmt == 'json':
                    payload = json.loads(result.stderr.splitlines()[0])
                    self.assertEqual(payload['total'], len(values))
                    self.assertFalse(payload['reversible'])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'masked'
            result = self.cli('mask', '-', '-o', str(output), '--format', 'json', '--min-confidence', 'low', data=data)
            self.assertEqual(json.loads(result.stdout)['total'], len(values))
            for value in values:
                self.assertNotIn(value.encode('utf-8'), result.stdout + result.stderr)
            self.assertEqual(list(Path(directory).iterdir()), [output])

    def test_cli_confidence_filters_and_errors(self):
        sa = luhn_complete('2', 10).encode('ascii')
        self.assertEqual(self.cli('mask', '-', data=sa).stdout, sa)
        self.assertEqual(self.cli('mask', '-', '--min-confidence', 'low', data=sa).stdout, b'[REDACTED_SA_ID_01]')
        self.assertEqual(self.cli('scan', '-', '--fail-on-find', data=sa).returncode, 0)
        self.assertEqual(self.cli('scan', '-', '--fail-on-find', '--min-confidence', 'low', data=sa).returncode, 1)
        result = self.cli('mask', '-', '--types', 'CARD', data=b'fake@example.com\n4111111111111111')
        self.assertEqual(result.stdout, b'fake@example.com\n[REDACTED_CARD_01]')
        for command in ('scan', 'mask'):
            self.assertEqual(self.cli(command, '-', '--types', 'UNKNOWN').returncode, 2)
        self.assertEqual(self.cli('explain', 'UNKNOWN').returncode, 2)
        self.assertEqual(self.cli('unmask', '-').returncode, 2)
        self.assertEqual(self.cli('unknown').returncode, 2)
        self.assertEqual(self.cli('detectors').returncode, 0)

    def test_low_confidence_summary_and_no_eg_checksum(self):
        value = luhn_complete('2', 10)
        masked, tokens, summary = mv.mask_text(value, mv.find_values(value))
        self.assertEqual(masked, value)
        self.assertEqual(tokens, {})
        self.assertEqual(summary, dict(masked={}, total=0, skipped_low_confidence=1))
        for sequence in range(10):
            nid = make_eg_nid(3, 0, 2, 29, '01', sequence)
            self.assertEqual(self.kinds(nid), ['EG_NID'])

    def test_stdin_limit_and_decode(self):
        fake = io.TextIOWrapper(io.BytesIO(b'12345'), encoding='utf-8')
        with mock.patch.object(mv.sys, 'stdin', fake), mock.patch.object(mv, 'MAX_INPUT_BYTES', 4):
            with self.assertRaises(mv.UsageError):
                mv.read_input('-')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            source.write_bytes(b'12345')
            with mock.patch.object(mv, 'MAX_INPUT_BYTES', 4), mock.patch.object(mv.sys, 'stderr', io.StringIO()):
                self.assertEqual(mv.main(['scan', str(source)]), 2)
        result = self.cli('mask', '-', data=b'\xff\r\nfake@example.com\r\n')
        self.assertEqual(result.stdout, '\ufffd\r\n[REDACTED_EMAIL_01]\r\n'.encode('utf-8'))

    def test_windows_permission_notice(self):
        notice = b'map file permissions are not enforced on Windows; keep it in a private folder'
        with tempfile.TemporaryDirectory() as directory:
            mapping = Path(directory) / 'map'
            masked = self.cli('mask', '-', '--map', str(mapping), data=b'fake@example.com')
            restored = self.cli('unmask', '-', '--map', str(mapping), data=masked.stdout)
            for result in (masked, restored):
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr.count(notice), int(os.name == 'nt'))

    def test_guard(self):
        for data, code, expected in (
                (b'ordinary text', 0, b'maskkeep guard: clean\n'),
                (luhn_complete('2', 10).encode('ascii'), 0, b'maskkeep guard: clean\n'),
                (b'fake@example.com\n4111111111111111\nfake@example.com', 1,
                 b'maskkeep guard: 3 findings (types: CARD, EMAIL)\n')):
            result = self.cli('guard', '-', data=data)
            self.assertEqual(result.returncode, code)
            self.assertEqual(result.stdout.replace(b'\r\n', b'\n'), expected)
            self.assertEqual(result.stderr, b'')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            source.write_bytes(b'fake@example.com')
            self.assertEqual(self.cli('guard', str(source)).returncode, 1)
            self.assertEqual(self.cli('guard', str(source.parent / 'missing')).returncode, 2)
        for args in (('--help',), ('guard', '--help'), ('detectors',)):
            self.assertIn(b'guard', self.cli(*args).stdout)


class RoundThreeTests(unittest.TestCase):
    kinds = MaskkeepTests.kinds
    cli = MaskkeepTests.cli

    def test_adjacent_values(self):
        for value, kind in (('4111111111111111', 'CARD'), ('01012345678', 'PHONE')):
            text = value + ' ' + value + ' 7'
            findings = mv.find_values(text)
            self.assertEqual([item['type'] for item in findings], [kind, kind])
            self.assertEqual([(item['start'], item['end']) for item in findings],
                             [(0, len(value)), (len(value) + 1, 2 * len(value) + 1)])
        self.assertEqual(self.kinds('4111111111111111 7'), ['CARD'])
        self.assertEqual(self.kinds('4111 1111 1111 1111 4111-1111-1111-1111 7'), ['CARD', 'CARD'])
        self.assertEqual(self.kinds('010 1234 5678 01012345678 4111111111111111'),
                         ['PHONE', 'PHONE', 'CARD'])

    def test_grouped_ids_and_cards(self):
        eg = make_eg_nid(2, 99, 1, 1, '01', 12345)
        sa = luhn_complete('1', 10)
        for separator in (' ', '-'):
            values = [('EG_NID', separator.join((eg[:1], eg[1:7], eg[7:9], eg[9:]))),
                      ('SA_ID', separator.join((sa[:1], sa[1:9], sa[9:]))),
                      ('SA_ID', separator.join((sa[:1], sa[1:5], sa[5:9], sa[9:]))),
                      ('CARD', separator.join(['4111', '1111', '1111', '1111']))]
            for kind, value in values:
                text = '????? ?????? ' + value + ' end'
                findings = mv.find_values(text)
                self.assertEqual([item['type'] for item in findings], [kind])
                self.assertEqual(text[findings[0]['start']:findings[0]['end']], value)
        self.assertNotIn('CARD', self.kinds('41111111 11111111'))

    def test_iban_original_spans(self):
        compact = 'sa0380000000608010167519'
        for separator in ('  ', '\t\t', ' \t\n\t '):
            value = compact[:4] + separator + compact[4:]
            text = 'before ' + value + ' after'
            findings = mv.find_values(text)
            self.assertEqual([item['type'] for item in findings], ['IBAN'])
            self.assertEqual(mv.mask_text(text, findings)[0], 'before [REDACTED_IBAN_01] after')
        self.assertEqual(self.kinds(compact), ['IBAN'])
        value = 'sa03  \t8000\t\t0000\r\n6080  1016\t7519'
        self.assertEqual(mv.mask_text(value, mv.find_values(value))[0], '[REDACTED_IBAN_01]')

    def test_phone_identifier_boundaries(self):
        for value in ('order-ABC01000000000XYZ', 'x01000000000', '01000000000x',
                      '_01000000000', '01000000000_', 'order-01000000000',
                      '01000000000-order', '0010000000', '+0100000000'):
            self.assertNotIn('PHONE', self.kinds(value), value)
            self.assertEqual(mv.mask_text(value, mv.find_values(value))[0], value)
        for value in ('+201000000000', '00201000000000', '+1 202 555 0123'):
            self.assertIn('PHONE', self.kinds(value))

    def test_many_emails_performance(self):
        # Context matching must use the compiled keyword expressions.
        with mock.patch.object(mv.re, 'search', side_effect=AssertionError('uncompiled context')):
            self.assertEqual(mv.find_values('phone 01000000000')[0]['confidence'], 'high')
        text = 'a@b.com\n' * 20000
        started = time.time()
        findings = mv.find_values(text)
        elapsed = time.time() - started
        self.assertEqual(len(findings), 20000)
        self.assertLess(elapsed, 3)

    def test_argparse_errors_are_value_free(self):
        for args in (('mask', '-', '--format', 'fake@example.com'),
                     ('fake@example.com',), ('mask', '-', '--fake@example.com')):
            result = self.cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b'')
            self.assertEqual(result.stderr.replace(b'\r\n', b'\n'),
                             b'maskkeep: usage error (run with --help)\n')

    @unittest.skipIf(os.name == 'nt', 'POSIX mode bits are not enforced on Windows')
    def test_forced_map_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping = Path(directory) / 'map'
            mapping.write_bytes(b'old')
            os.chmod(str(mapping), 0o644)
            result = self.cli('mask', '-', '--map', str(mapping), '--force', data=b'fake@example.com')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(mapping.stat().st_mode & 0o777, 0o600)

    def test_map_symlink_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            target, link = Path(directory) / 'target', Path(directory) / 'link'
            original = b'{"version":1,"tool":"maskkeep","tokens":{}}'
            target.write_bytes(original)
            try:
                os.symlink(str(target), str(link))
            except (OSError, NotImplementedError, AttributeError):
                self.skipTest('symlinks unsupported')
            for command in ('mask', 'unmask'):
                result = self.cli(command, '-', '--map', str(link), '--force', data=b'fake@example.com')
                self.assertEqual(result.returncode, 2)
                self.assertEqual(target.read_bytes(), original)

    def test_unmask_same_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            source, mapping = Path(directory) / 'input', Path(directory) / 'map'
            source.write_bytes(b'[REDACTED_EMAIL_01]')
            mapping.write_text(json.dumps(dict(version=1, tool='maskkeep', tokens={
                '[REDACTED_EMAIL_01]': 'fake@example.com'})), encoding='utf-8')
            before = mapping.read_bytes()
            for output in (source, mapping):
                result = self.cli('unmask', str(source), '--map', str(mapping), '-o', str(output), '--force')
                self.assertEqual(result.returncode, 2)
                self.assertEqual(source.read_bytes(), b'[REDACTED_EMAIL_01]')
                self.assertEqual(mapping.read_bytes(), before)

    def test_shared_token_first_spelling_and_docs(self):
        first, second = '4111-1111-1111-1111', '4111111111111111'
        masked, tokens, _ = mv.mask_text(first + ' ' + second, mv.find_values(first + ' ' + second))
        self.assertEqual(len(tokens), 1)
        self.assertEqual(mv.TOKEN.sub(lambda match: tokens[match.group()], masked), first + ' ' + first)
        for description in mv.DOCS.values():
            self.assertIn('first spelling seen', description)
        root = SCRIPT.parents[1]
        self.assertIn('first spelling seen', (root / 'references' / 'limits.md').read_text(encoding='utf-8'))
        skill = (root / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('| `guard INPUT` |', skill)
        self.assertIn('Both `scan --fail-on-find` and `guard` exit 1', skill)


class AuditFileSafetyTests(unittest.TestCase):
    def test_mapping_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, mapping = root / 'input', root / 'map'
            source.write_bytes(b'ordinary text')
            mapping.write_bytes(b'invalid JSON')
            with mock.patch.object(mv, 'MAX_MAPPING_BYTES', 8), mock.patch.object(mv.sys, 'stderr', io.StringIO()) as stderr:
                self.assertEqual(mv.main(['unmask', str(source), '--map', str(mapping)]), 2)
            self.assertIn('mapping exceeds 8 bytes', stderr.getvalue())

    def make_symlink(self, link, target):
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest('symlinks unsupported')

    def test_input_changed_in_place_while_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input'
            source.write_bytes(b'old')
            bounded_read = mv.bounded_read

            def read_and_modify(handle, limit, label):
                data = bounded_read(handle, limit, label)
                with source.open('ab') as writer:
                    writer.write(b' appended')
                return data

            with mock.patch.object(mv, 'bounded_read', side_effect=read_and_modify):
                with self.assertRaisesRegex(mv.UsageError, 'changed while reading'):
                    mv.read_input(str(source))

    def test_input_link_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / 'inputs'
            inputs.mkdir()
            local, outside = inputs / 'local', root / 'outside'
            for path in (local, outside):
                path.write_bytes(b'ordinary text')
            self.make_symlink(inputs / 'local-link', local)
            self.make_symlink(inputs / 'outside-link', outside)
            self.assertEqual(mv.read_input(str(inputs / 'local-link')), 'ordinary text')
            with mock.patch.object(mv.sys, 'stderr', io.StringIO()) as stderr:
                self.assertEqual(mv.main(['guard', str(inputs / 'outside-link')]), 2)
            self.assertIn('outside its directory', stderr.getvalue())

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'FIFO support required')
    def test_guard_refuses_fifo(self):
        with tempfile.TemporaryDirectory() as directory:
            fifo = Path(directory) / 'input'
            os.mkfifo(fifo)
            result = subprocess.run([sys.executable, '-I', str(SCRIPT), 'guard', str(fifo)],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b'must be a regular file', result.stderr)

    def test_force_refuses_output_symlink_before_writing_map(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, target, output, mapping = (root / name for name in
                                                ('input', 'target', 'output', 'map'))
            source.write_bytes(b'ordinary text')
            target.write_bytes(b'original')
            self.make_symlink(output, target)
            result = subprocess.run([sys.executable, '-I', str(SCRIPT), 'mask', str(source),
                                     '-o', str(output), '--map', str(mapping), '--force'],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b'must not be a symlink', result.stderr)
            self.assertTrue(output.is_symlink())
            self.assertEqual(target.read_bytes(), b'original')
            self.assertFalse(mapping.exists())

    def test_failed_replace_preserves_old_output_and_cleans_temp_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'output'
            output.write_bytes(b'old')

            def fail_replace(source, destination):
                self.assertEqual(Path(source).read_bytes(), b'new')
                self.assertEqual(Path(destination).read_bytes(), b'old')
                raise OSError('replace failed')

            with mock.patch.object(mv.os, 'replace', side_effect=fail_replace):
                with self.assertRaises(OSError):
                    mv.atomic_write(str(output), b'new', force=True)
            self.assertEqual(list(root.iterdir()), [output])
            self.assertEqual(output.read_bytes(), b'old')

    def test_force_preserves_other_names_for_old_inode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output, alias = root / 'output', root / 'alias'
            output.write_bytes(b'old')
            os.link(output, alias)
            mv.atomic_write(str(output), b'new', force=True)
            self.assertEqual(output.read_bytes(), b'new')
            self.assertEqual(alias.read_bytes(), b'old')

    def test_exclusive_publish_preserves_concurrent_writer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'output'
            link = os.link

            def publish_after_competitor(source, destination):
                Path(destination).write_bytes(b'competitor')
                link(source, destination)

            with mock.patch.object(mv.os, 'link', side_effect=publish_after_competitor):
                with self.assertRaises(FileExistsError):
                    mv.atomic_write(str(output), b'new', force=False)
            self.assertEqual(list(root.iterdir()), [output])
            self.assertEqual(output.read_bytes(), b'competitor')


class EngineGapTests(unittest.TestCase):
    def test_engine_pem_repeated_delimiter_bound(self):
        class SearchBudgetText(str):
            searched = 0
            calls = 0

            def find(self, value, start=0, end=None):
                self.calls += 1
                self.searched += min(len(self), end) - start
                if end - start > 8192 + 85:
                    raise AssertionError('unbounded PEM search')
                return super().find(value, start, end)

        header = '-----BEG' 'IN PRIVATE KEY-----\n'
        wrong_end = '-----END RSA PRIVATE KEY-----\n'
        for unit in (header, header + wrong_end):
            with self.subTest(unit=unit):
                text = SearchBudgetText((unit * (mv.MAX_INPUT_BYTES // len(unit) + 1))[:mv.MAX_INPUT_BYTES])
                with mock.patch.object(mv, 'PEM_RE') as pattern:
                    self.assertEqual(list(mv.pem_matches(text)), [])
                    pattern.match.assert_not_called()
                self.assertLessEqual(text.searched, text.calls * (8192 + 85))
                self.assertLessEqual(text.calls, len(text) // len(header) + 1)
                self.assertEqual(mv.find_values(text), [])

    def test_engine_pem_guard_preserves_regex_spans(self):
        begin = '-----BEG' 'IN PRIVATE KEY-----'
        end = '-----END PRIVATE KEY-----'
        rsa_begin = '-----BEG' 'IN RSA PRIVATE KEY-----'
        rsa_end = '-----END RSA PRIVATE KEY-----'
        for text in (begin + end, begin + 'F' * 8192 + end,
                     begin + 'F' * 8193 + end, begin + rsa_end,
                     begin + begin + end, begin + rsa_begin + rsa_end + end,
                     begin + end + '\r\n' + rsa_begin + 'FAKE' + rsa_end):
            with self.subTest(length=len(text)):
                expected = [match.span() for match in mv.PEM_RE.finditer(text)]
                self.assertEqual([match.span() for match in mv.pem_matches(text)], expected)
                findings = mv.find_values(text, {'SECRET'})
                self.assertEqual([(item['start'], item['end']) for item in findings], expected)

    def test_engine_nonbreaking_group_spaces_and_digit_scripts(self):
        eg = make_eg_nid(3, 0, 2, 29, '01', 1234)
        sa = luhn_complete('1', 10)
        cases = [('CARD', ['4111', '1111', '1111', '1111']),
                 ('EG_NID', [eg[:1], eg[1:7], eg[7:9], eg[9:]]),
                 ('EG_NID', [eg[:4], eg[4:8], eg[8:12], eg[12:]]),
                 ('SA_ID', [sa[:1], sa[1:9], sa[9:]]),
                 ('SA_ID', [sa[:1], sa[1:5], sa[5:9], sa[9:]])]
        for separator in ('\u00a0', '\u2007', '\u202f'):
            for digits in ('0123456789', '٠١٢٣٤٥٦٧٨٩', '۰۱۲۳۴۵۶۷۸۹'):
                for kind, groups in cases:
                    with self.subTest(separator=repr(separator), digits=digits, kind=kind, groups=groups):
                        value = separator.join(groups).translate(str.maketrans('0123456789', digits))
                        text = 'هوية ' + value + '\r\nend'
                        findings = mv.find_values(text, {kind})
                        self.assertEqual(len(findings), 1)
                        item = findings[0]
                        self.assertEqual((item['start'], item['end']), (5, 5 + len(value)))
                        self.assertEqual(mv.public_findings(text, findings)[0]['column'], 6)
                        masked, tokens, summary = mv.mask_text(text, findings)
                        self.assertEqual(masked, 'هوية [REDACTED_' + kind + '_01]\r\nend')
                        self.assertEqual(list(tokens.values()), [value])
                        self.assertEqual(summary['total'], 1)
                        compact = ''.join(groups)
                        both = value + ' ' + compact
                        _, tokens, summary = mv.mask_text(both, mv.find_values(both, {kind}), 'low')
                        self.assertEqual(len(tokens), 1)
                        self.assertEqual(summary['total'], 2)

    def test_engine_egyptian_four_group_validation(self):
        for separator in (' ', '-', '\u00a0', '\u2007', '\u202f'):
            value = separator.join(('2950', '1023', '2019', '52'))
            findings = mv.find_values(value, {'EG_NID'})
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]['confidence'], 'medium')
            text = 'national id ' + value
            self.assertEqual(mv.find_values(text, {'EG_NID'})[0]['confidence'], 'high')
            for invalid in (make_eg_nid(2, 95, 13, 2, '32', 1952),
                            make_eg_nid(3, 1, 2, 29, '32', 1952),
                            make_eg_nid(2, 95, 1, 2, '99', 1952)):
                grouped = separator.join((invalid[:4], invalid[4:8], invalid[8:12], invalid[12:]))
                self.assertEqual(mv.find_values(grouped, {'EG_NID'}), [])
            self.assertEqual(mv.find_values('9' + value + '9', {'EG_NID'}), [])
            self.assertEqual(mv.find_values(value + ' ' + value, {'EG_NID'})[1]['start'], len(value) + 1)

    def test_engine_group_separator_limits_remain_explicit(self):
        for value in ('4111\u200b111111111111', '4111\n1111\n1111\n1111',
                      '4111\t1111\t1111\t1111', '4111\u00a01111 1111\u00a01111',
                      '4111\u00a01111\u00a01111\u00a01112'):
            self.assertEqual(mv.find_values(value, {'CARD'}), [])
        text = '2950 1023 2019 52'
        self.assertEqual(mv.find_values(text, {'CARD'}), [])


if __name__ == '__main__':
    unittest.main()
