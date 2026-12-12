"""Offline, standard-library-only sensitive-value masking. Python 3.8+."""
import argparse
import bisect
import datetime
import json
import os
import re
import stat
import sys
import tempfile

MAX_INPUT_BYTES = 5 * 1024 * 1024
MAX_MAPPING_BYTES = 32 * 1024 * 1024
ID_KEYWORDS = ('national id', 'nid', 'iqama', 'id number', 'identity', 'passport',
               'رقم قومي', 'الرقم القومي', 'هوية', 'الهوية', 'إقامة', 'اقامة', 'بطاقة', 'جواز', 'رقم الهوية')
PHONE_KEYWORDS = ('phone', 'mobile', 'tel', 'whatsapp', 'هاتف', 'موبايل', 'جوال', 'تليفون', 'واتساب')
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
TOKEN = re.compile(r'\[REDACTED_[A-Z_]+_\d{2,}\]')
COUNTRIES = dict(EG=29, SA=24, AE=23, JO=30, KW=30, BH=22, QA=29,
                 LB=28, MA=28, TN=24, DZ=26, IQ=23, OM=23, DE=22,
                 FR=27, GB=22, ES=24, IT=27, NL=18)
GOVERNORATES = set('01 02 03 04 11 12 13 14 15 16 17 18 19 21 22 23 24 25 26 27 28 29 31 32 33 34 35 88'.split())
PRIORITY = ('SECRET', 'IBAN', 'CARD', 'EG_NID', 'SA_ID', 'PHONE', 'EMAIL')
LEVEL = dict(low=0, medium=1, high=2)


class UsageError(ValueError):
    """An explicitly authored, value-free diagnostic."""


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2)

    def exit(self, status=0, message=None):
        if status:
            print('maskkeep: usage error (run with --help)', file=sys.stderr)
            raise SystemExit(2)
        raise SystemExit(0)


DETECTORS = {
    'SECRET': ('high', 'API keys, tokens, JWTs and bounded PEM private keys'),
    'IBAN': ('high after country length and mod-97 validation', 'International bank account numbers'),
    'CARD': ('high after network length and Luhn validation', 'Payment card numbers'),
    'EG_NID': ('high with ID context, otherwise medium', 'Egyptian national IDs'),
    'SA_ID': ('high with ID context, otherwise low', 'Saudi national IDs and iqamas'),
    'PHONE': ('high with phone context, otherwise medium', 'International and regional phone numbers'),
    'EMAIL': ('high', 'ASCII email addresses'),
}
RISK = dict(SECRET='Credentials can grant account access.', IBAN='Bank details expose financial identity.',
            CARD='Card details expose payment information.', EG_NID='National IDs identify individuals.',
            SA_ID='Identity numbers identify individuals.', PHONE='Phone numbers enable direct contact.',
            EMAIL='Email addresses identify and contact people.')
DOCS = {
    'SECRET': 'Recognizes documented credential prefixes and shapes. PEM blocks are limited to 8 KB between matching delimiters. Fake keys with the same shape can be false positives.',
    'IBAN': 'Checks supported country lengths and ISO mod-97 on uppercase compact text. Lowercase letters, repeated spaces/tabs and a single line break between groups are supported. A valid fictional account is still a match.',
    'CARD': 'Requires a supported network prefix, plausible length and Luhn checksum. Unknown prefixes are ignored. Generated test cards can be false positives.',
    'EG_NID': 'Validates century, calendar date and governorate. No public checksum is claimed. Plausible unrelated numbers can be false positives.',
    'SA_ID': 'Requires ten digits starting with 1 or 2 and a valid Luhn checksum. ID context raises confidence. About one in ten random numbers passes Luhn, so absent context confidence is low.',
    'PHONE': 'Recognizes international numbers and Egyptian, Saudi and UAE mobile shapes. Phone context raises confidence. Unrelated digit sequences can be false positives.',
    'EMAIL': 'Recognizes ASCII local parts and dotted domains with letter TLDs. Syntax cannot prove that a mailbox exists. Example addresses can be false positives.',
}
for _kind in DOCS:
    DOCS[_kind] += ' Normalized spellings share a token. Unmask restores the first spelling seen for that token.'
SECRET_RE = re.compile(
    r'(?<![A-Za-z0-9_])(?:sk-ant-[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]{20,}|'
    r'AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|'
    r'[sr]k_(?:live|test)_[A-Za-z0-9]{16,}|egy_[sp]k_(?:live|test)_[A-Za-z0-9_-]{8,}|'
    r'xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|'
    r'eyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,})(?![A-Za-z0-9_])')
PEM_RE = re.compile(r'-----BEGIN ([A-Z0-9 ]{0,60}PRIVATE KEY)-----[\s\S]{0,8192}?-----END \1-----')
PEM_BEGIN_RE = re.compile(r'-----BEGIN ([A-Z0-9 ]{0,60}PRIVATE KEY)-----')
NUMBER_RE = re.compile(r'(?<!\d)[0-9]{10,19}(?!\d)')
GROUPED_NUMBERS = (
    re.compile(r'(?<!\d)[0-9]{4}([ \u00a0\u2007\u202f-])[0-9]{4}\1[0-9]{4}\1[0-9]{4}(?!\d)'),
    re.compile(r'(?<!\d)[23]([ \u00a0\u2007\u202f-])[0-9]{6}\1[0-9]{2}\1[0-9]{5}(?!\d)'),
    re.compile(r'(?<!\d)[23][0-9]{3}([ \u00a0\u2007\u202f-])[0-9]{4}\1[0-9]{4}\1[0-9]{2}(?!\d)'),
    re.compile(r'(?<!\d)[12]([ \u00a0\u2007\u202f-])[0-9]{8}\1[0-9](?!\d)'),
    re.compile(r'(?<!\d)[12]([ \u00a0\u2007\u202f-])[0-9]{4}\1[0-9]{4}\1[0-9](?!\d)'),
)
IBAN_SPACE = r'(?:[ \t]+(?:\r?\n[ \t]*)?|\r?\n)?'
IBAN_RE = re.compile(r'(?<![A-Za-z0-9])(?:' + '|'.join(
    country + r'[0-9]{2}(?:' + IBAN_SPACE + r'[A-Z0-9]){' + str(length - 4) + '}'
    for country, length in COUNTRIES.items()) + r')(?![A-Za-z0-9])', re.IGNORECASE)
EMAIL_RE = re.compile(r"(?<![A-Za-z0-9.!#$%&'*+/=?^_`{|}~-])[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9_-])")
PHONE_RE = re.compile(
    r'(?<![\w+\-])(?:(?:\+|00)[1-9](?:[ ()-]?[0-9]){8,13}|'
    r'01[0125](?:[ -]?[0-9]){8}|05(?:[ -]?[0-9]){8}'
    r')(?![\w\-])')
CONTEXT_RE = {words: re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(word) for word in words) + r')(?!\w)', re.IGNORECASE)
              for words in (ID_KEYWORDS, PHONE_KEYWORDS)}


def luhn(value):
    total = 0
    for index, char in enumerate(reversed(value)):
        digit = int(char)
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def valid_card(value):
    length = len(value)
    network = ((value.startswith('4') and length in (13, 16, 19)) or
               ((51 <= int(value[:2]) <= 55 or 2221 <= int(value[:4]) <= 2720) and length == 16) or
               (value[:2] in ('34', '37') and length == 15) or
               ((value.startswith(('6011', '65', '62', '35')) or 644 <= int(value[:3]) <= 649) and 16 <= length <= 19))
    return network and luhn(value)


def valid_iban(value):
    if COUNTRIES.get(value[:2]) != len(value):
        return False
    remainder = 0
    for char in value[4:] + value[:4]:
        for digit in (str(ord(char) - 55) if char.isalpha() else char):
            remainder = (remainder * 10 + int(digit)) % 97
    return remainder == 1


def valid_eg(value):
    if len(value) != 14 or value[0] not in '23' or value[7:9] not in GOVERNORATES:
        return False
    try:
        datetime.date((1900 if value[0] == '2' else 2000) + int(value[1:3]), int(value[3:5]), int(value[5:7]))
    except ValueError:
        return False
    return True


def context(text, start, end, keywords):
    left = max(0, start - 40, text.rfind('\n', max(0, start - 40), start) + 1)
    newline = text.find('\n', end, end + 40)
    right = min(len(text), end + 40, newline if newline >= 0 else len(text))
    window = (text[left:start] + ' ' + text[end:right]).lower()
    return bool(CONTEXT_RE[keywords].search(window))


def pem_matches(text):
    # Literal searches bound work per header and avoid regex body backtracking
    # on repeated or mismatched delimiters. Keep finditer's non-overlap behavior.
    consumed = 0
    for header in PEM_BEGIN_RE.finditer(text):
        if header.start() < consumed:
            continue
        ending = '-----END ' + header.group(1) + '-----'
        end = text.find(ending, header.end(), header.end() + 8192 + len(ending))
        if end >= 0:
            match = PEM_RE.match(text, header.start(), end + len(ending))
            consumed = match.end()
            yield match


def find_values(text, types=None):
    normalized = text.translate(DIGITS)
    candidates = []
    def add(kind, match, confidence):
        if types is None or kind in types:
            candidates.append(dict(type=kind, start=match.start(), end=match.end(), confidence=confidence))
    for match in SECRET_RE.finditer(normalized):
        add('SECRET', match, 'high')
    for match in pem_matches(normalized):
        add('SECRET', match, 'high')
    for match in IBAN_RE.finditer(normalized):
        if valid_iban(re.sub(r'\s', '', match.group()).upper()):
            add('IBAN', match, 'high')
    number_matches = list(NUMBER_RE.finditer(normalized))
    for pattern in GROUPED_NUMBERS:
        number_matches.extend(pattern.finditer(normalized))
    for match in number_matches:
        value = re.sub('[ \u00a0\u2007\u202f-]', '', match.group())
        if valid_card(value):
            add('CARD', match, 'high')
        if valid_eg(value):
            add('EG_NID', match, 'high' if context(normalized, match.start(), match.end(), ID_KEYWORDS) else 'medium')
        if len(value) == 10 and value[0] in '12' and luhn(value):
            add('SA_ID', match, 'high' if context(normalized, match.start(), match.end(), ID_KEYWORDS) else 'low')
    for match in PHONE_RE.finditer(normalized):
        add('PHONE', match, 'high' if context(normalized, match.start(), match.end(), PHONE_KEYWORDS) else 'medium')
    for match in EMAIL_RE.finditer(normalized):
        add('EMAIL', match, 'high')
    accepted = []
    # A segment tree marks occupied elementary intervals between endpoints.
    points = sorted({item[key] for item in candidates for key in ('start', 'end')})
    positions = {point: index for index, point in enumerate(points)}
    size = 1
    while size < len(points):
        size *= 2
    occupied = [False] * (2 * size)
    full = [False] * (2 * size)

    def overlaps(left, right, node=1, low=0, high=None, mark=False):
        if high is None:
            high = size
        if right <= low or high <= left:
            return False
        if full[node]:
            return True
        if left <= low and high <= right:
            found = occupied[node]
            if mark:
                occupied[node] = full[node] = True
            return found
        middle = (low + high) // 2
        first = overlaps(left, right, node * 2, low, middle, mark)
        second = overlaps(left, right, node * 2 + 1, middle, high, mark)
        if mark:
            occupied[node] = occupied[node * 2] or occupied[node * 2 + 1]
        return first or second

    for item in sorted(candidates, key=lambda x: (PRIORITY.index(x['type']), -(x['end'] - x['start']), x['start'])):
        left, right = positions[item['start']], positions[item['end']]
        if not overlaps(left, right):
            accepted.append(item)
            overlaps(left, right, mark=True)
    return sorted(accepted, key=lambda x: x['start'])


def public_findings(text, findings):
    starts = [0] + [match.end() for match in re.finditer('\n', text)]
    result = []
    for item in findings:
        line = bisect.bisect_right(starts, item['start'])
        result.append(dict(type=item['type'], line=line, column=item['start'] - starts[line - 1] + 1,
                           length=item['end'] - item['start'], confidence=item['confidence']))
    return result


def mask_text(text, findings, minimum='medium'):
    counters, identities, tokens, counts = {}, {}, {}, {}
    chunks, position, skipped = [], 0, 0
    for item in findings:
        if LEVEL[item['confidence']] < LEVEL[minimum]:
            skipped += 1
            continue
        kind = item['type']
        original = text[item['start']:item['end']]
        identity = original.translate(DIGITS)
        if kind in ('CARD', 'IBAN', 'PHONE', 'EG_NID', 'SA_ID'):
            identity = re.sub(r'[\s()-]', '', identity)
        if kind == 'IBAN':
            identity = identity.upper()
        key = (kind, identity)
        if key not in identities:
            counters[kind] = counters.get(kind, 0) + 1
            identities[key] = '[REDACTED_{}_{:02d}]'.format(kind, counters[kind])
            tokens[identities[key]] = original
        chunks.extend((text[position:item['start']], identities[key]))
        position = item['end']
        counts[kind] = counts.get(kind, 0) + 1
    chunks.append(text[position:])
    return ''.join(chunks), tokens, dict(masked=counts, total=sum(counts.values()), skipped_low_confidence=skipped)


def reconfigure_streams():
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty() and hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')


def bounded_read(handle, limit, label):
    data = handle.read(limit + 1)
    if len(data) > limit:
        raise UsageError('{} exceeds {} bytes'.format(label, limit))
    return data


def read_file(path, limit, label, allow_local_link=False):
    parent, name = os.path.split(path)
    parent = os.path.realpath(parent or os.curdir)
    path = os.path.join(parent, name)
    resolved = os.path.realpath(path)
    if not allow_local_link and os.path.normcase(resolved) != os.path.normcase(path):
        raise UsageError(label + ' must not be a symlink')
    try:
        within_parent = os.path.commonpath((parent, resolved))
    except ValueError:
        within_parent = ''
    if os.path.normcase(within_parent) != os.path.normcase(parent):
        raise UsageError(label + ' symlink resolves outside its directory')
    expected = os.lstat(resolved)
    if not stat.S_ISREG(expected.st_mode):
        raise UsageError(label + ' must be a regular file')
    flags = (os.O_RDONLY | getattr(os, 'O_BINARY', 0)
             | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0))
    descriptor = os.open(resolved, flags)
    with os.fdopen(descriptor, 'rb') as handle:
        opened = os.fstat(handle.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened):
            raise UsageError(label + ' changed while opening')
        data = bounded_read(handle, limit, label)
        finished = os.fstat(handle.fileno())
        if (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) != (
                finished.st_size, finished.st_mtime_ns, finished.st_ctime_ns):
            raise UsageError(label + ' changed while reading')
        return data


def read_input(path):
    if path == '-':
        data = bounded_read(sys.stdin.buffer, MAX_INPUT_BYTES, 'input (MAX_INPUT_BYTES)')
    else:
        data = read_file(path, MAX_INPUT_BYTES, 'input (MAX_INPUT_BYTES)', allow_local_link=True)
    return data.decode('utf-8', errors='replace')


def writable_path(path, force):
    parent, name = os.path.split(path)
    path = os.path.join(os.path.realpath(parent or os.curdir), name)
    try:
        existing = os.lstat(path)
    except FileNotFoundError:
        return path
    if not stat.S_ISREG(existing.st_mode):
        raise UsageError('destination must be a regular file and must not be a symlink')
    if not force:
        raise UsageError('destination already exists; use --force')
    return path


def atomic_write(path, data, force):
    path = writable_path(path, force)
    descriptor, temporary = tempfile.mkstemp(prefix='.maskkeep-', dir=os.path.dirname(path))
    try:
        with os.fdopen(descriptor, 'wb') as handle:
            handle.write(data)
        if force:
            writable_path(path, force=True)
            os.replace(temporary, path)
        else:
            # Publish exclusively so a concurrent writer cannot be overwritten.
            os.link(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def write_output(path, text, force):
    data = text.encode('utf-8')
    if path:
        atomic_write(path, data, force)
    else:
        sys.stdout.flush()
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()


def same_path(first, second):
    if not first or not second or second == '-':
        return False
    if os.path.normcase(os.path.realpath(first)) == os.path.normcase(os.path.realpath(second)):
        return True
    return os.path.exists(first) and os.path.exists(second) and os.path.samefile(first, second)


def run(argv=None):
    parser = SafeArgumentParser(prog='maskkeep', description='Offline masking and detection. Use guard INPUT for a value-free pre-read check.')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('scan', 'mask', 'unmask'):
        sub = commands.add_parser(name)
        sub.add_argument('input')
        if name != 'unmask':
            sub.add_argument('--format', choices=('text', 'json'), default='text')
            sub.add_argument('--min-confidence', choices=tuple(LEVEL), default='medium')
            sub.add_argument('--types')
        if name == 'scan':
            sub.add_argument('--fail-on-find', action='store_true')
        else:
            sub.add_argument('-o', dest='output')
            sub.add_argument('--map', dest='mapping', required=name == 'unmask')
            sub.add_argument('--force', action='store_true')
    commands.add_parser('detectors')
    guard = commands.add_parser('guard', help='check for medium or high confidence findings')
    guard.add_argument('input')
    commands.add_parser('explain').add_argument('type')
    args = parser.parse_args(argv)
    if args.command == 'detectors':
        print('guard INPUT: exit 0 when clean, exit 1 for medium or high confidence findings')
        for kind in PRIORITY:
            print('{}  {}  {}'.format(kind, *DETECTORS[kind]))
        return 0
    if args.command == 'explain':
        if args.type not in DOCS:
            raise UsageError('unknown detector type')
        print(DOCS[args.type] + ' ' + RISK[args.type])
        return 0
    types = None
    if getattr(args, 'types', None) is not None:
        types = set(args.types.split(','))
        if not types or not types.issubset(DETECTORS):
            raise UsageError('unknown detector type')
    text = read_input(args.input)
    if getattr(args, 'mapping', None) and os.path.islink(args.mapping):
        raise UsageError('mapping must not be a symlink')
    if args.command == 'unmask':
        if same_path(args.output, args.mapping) or same_path(args.output, args.input):
            raise UsageError('output must differ from mapping and input')
        if os.name == 'nt':
            print('map file permissions are not enforced on Windows; keep it in a private folder', file=sys.stderr)
        data = read_file(args.mapping, MAX_MAPPING_BYTES, 'mapping')
        mapping = json.loads(data.decode('utf-8'))
        if not isinstance(mapping, dict) or type(mapping.get('version')) is not int or mapping['version'] != 1 or mapping.get('tool') != 'maskkeep':
            raise UsageError('unsupported mapping version or tool')
        tokens = mapping.get('tokens')
        if not isinstance(tokens, dict) or any(not isinstance(k, str) or not TOKEN.fullmatch(k) or not isinstance(v, str) for k, v in tokens.items()):
            raise UsageError('invalid mapping tokens')
        unknown = [0]
        def restore(match):
            if match.group() not in tokens:
                unknown[0] += 1
            return tokens.get(match.group(), match.group())
        restored = TOKEN.sub(restore, text)
        write_output(args.output, restored, args.force)
        if tokens:
            print('maskkeep: restoring real values from mapping', file=sys.stderr)
        print('maskkeep unmask: unknown={}'.format(unknown[0]), file=sys.stderr)
        return 0
    findings = find_values(text, types)
    if args.command == 'guard':
        visible = [item for item in findings if LEVEL[item['confidence']] >= LEVEL['medium']]
        if visible:
            kinds = sorted(set(item['type'] for item in visible))
            print('maskkeep guard: {} findings (types: {})'.format(len(visible), ', '.join(kinds)))
        else:
            print('maskkeep guard: clean')
        return int(bool(visible))
    if args.command == 'scan':
        visible = public_findings(text, findings)
        if args.format == 'json':
            print(json.dumps(dict(findings=visible, count=len(visible))))
        else:
            print('maskkeep scan: {} findings in 1 file'.format(len(visible)))
            for item in visible:
                print('  {type:8} line {line} col {column} len {length} {confidence}'.format(**item))
        return int(args.fail_on_find and any(LEVEL[item['confidence']] >= LEVEL[args.min_confidence] for item in findings))
    if args.mapping:
        if same_path(args.mapping, args.input) or same_path(args.mapping, args.output):
            raise UsageError('mapping must differ from input and output')
        if TOKEN.search(text) and not args.force:
            raise UsageError('input contains existing tokens; restoring would be ambiguous (use --force to override)')
    masked, tokens, summary = mask_text(text, findings, args.min_confidence)
    summary['reversible'] = bool(args.mapping)
    if same_path(args.output, args.input):
        raise UsageError('output must differ from input')
    if args.output:
        writable_path(args.output, args.force)
    if args.mapping:
        if os.name == 'nt':
            print('map file permissions are not enforced on Windows; keep it in a private folder', file=sys.stderr)
        data = json.dumps(dict(version=1, tool='maskkeep', tokens=tokens), ensure_ascii=False).encode('utf-8')
        if len(data) > MAX_MAPPING_BYTES:
            raise UsageError('mapping exceeds {} bytes'.format(MAX_MAPPING_BYTES))
        atomic_write(args.mapping, data, args.force)
    write_output(args.output, masked, args.force)
    stream = sys.stdout if args.output else sys.stderr
    if args.format == 'json':
        print(json.dumps(summary), file=stream)
    else:
        for kind, count in summary['masked'].items():
            print('{} {}'.format(kind, count), file=stream)
        print('total {}\nskipped (low confidence) {}\nvalues were not printed'.format(summary['total'], summary['skipped_low_confidence']), file=stream)
    if args.mapping:
        print("mapping contains real values; keep it outside the agent's reach, outside the project folder, and never commit it", file=sys.stderr)
    else:
        print('one-way masking; originals were not stored', file=sys.stderr)
    return 0


def main(argv=None):
    try:
        reconfigure_streams()
        return run(argv)
    except UsageError as error:
        print('maskkeep: ' + str(error), file=sys.stderr)
        return 2
    except (ValueError, OSError, UnicodeError, RecursionError):
        # Exception strings can contain source text or sensitive file names.
        print('maskkeep: operation failed (invalid input, mapping, path, existing file, or input exceeds MAX_INPUT_BYTES)', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
