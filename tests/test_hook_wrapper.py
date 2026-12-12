"""Wrapper contract tests; runnable with pytest or unittest discovery."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


WRAPPER = Path(__file__).resolve().parents[1] / 'skills' / 'maskkeep' / 'hooks' / 'claude_pretooluse.py'
SPEC = importlib.util.spec_from_file_location('maskkeep_hook', str(WRAPPER))
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)


class HookWrapperTests(unittest.TestCase):
    def invoke(self, payload, code=0, error=None):
        with mock.patch.object(sys, 'stdin', io.StringIO(payload)), \
                mock.patch.object(sys, 'stderr', io.StringIO()) as stderr, \
                mock.patch.object(hook.subprocess, 'run', side_effect=error) as run:
            run.return_value = subprocess.CompletedProcess([], code, b'private', b'private')
            status = hook.main()
        self.assertNotIn('private', stderr.getvalue())
        return status, stderr.getvalue(), run

    def payload(self, path='private'):
        return json.dumps({'tool_name': 'Read', 'tool_input': {'file_path': path}})

    def test_clean_and_argument_boundaries(self):
        path = 'private path; $(echo private)'
        code, stderr, run = self.invoke(self.payload(path))
        self.assertEqual((code, stderr), (0, ''))
        self.assertEqual(run.call_args[0][0],
                         [sys.executable, '-I', str(hook.GUARD), 'guard', '--', path])
        self.assertNotIn('shell', run.call_args[1])

    def test_guard_timeout_blocks(self):
        error = subprocess.TimeoutExpired(['private'], hook.GUARD_TIMEOUT_SECONDS)
        status, stderr, run = self.invoke(self.payload(), error=error)
        self.assertEqual(status, 2)
        self.assertIn('timed out', stderr)
        self.assertEqual(run.call_args.kwargs['timeout'], 10)
        self.assertEqual(run.call_args.kwargs['stdin'], subprocess.DEVNULL)

    def test_oversized_payload_blocks_without_running_guard(self):
        status, stderr, run = self.invoke(self.payload('x' * hook.MAX_PAYLOAD_CHARS))
        self.assertEqual(status, 2)
        self.assertIn('payload exceeds', stderr)
        run.assert_not_called()

    def test_findings_block(self):
        code, stderr, _ = self.invoke(self.payload(), 1)
        self.assertEqual(code, 2)
        self.assertIn('findings', stderr)

    def test_internal_errors_and_signals_block(self):
        for code in (2, 3, -9):
            with self.subTest(code=code):
                status, stderr, _ = self.invoke(self.payload(), code)
                self.assertEqual(status, 2)
                self.assertIn('internal error', stderr)
        status, stderr, _ = self.invoke(self.payload(), error=OSError('private'))
        self.assertEqual(status, 2)
        self.assertIn('internal error', stderr)

    def test_bad_payloads_block_without_running_guard(self):
        for payload in ('{', 'null', '[]', '{}',
                        json.dumps({'tool_name': 'Bash', 'tool_input': {'file_path': 'private'}}),
                        json.dumps({'tool_name': 'Read', 'tool_input': []}),
                        self.payload(''), self.payload('-'), self.payload(42), self.payload('a\x00b')):
            with self.subTest(payload=payload):
                code, stderr, run = self.invoke(payload)
                self.assertEqual(code, 2)
                self.assertIn('invalid hook input', stderr)
                run.assert_not_called()

    def test_real_guard_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.txt'
            for content, expected in (('ordinary prose', 0), ('user@example.com', 2)):
                path.write_text(content, encoding='utf-8')
                result = subprocess.run([sys.executable, '-I', str(WRAPPER)],
                                        input=self.payload(str(path)), capture_output=True, text=True)
                self.assertEqual(result.returncode, expected)
                self.assertEqual(result.stdout, '')
                self.assertNotIn(content, result.stderr)
            path.unlink()
            result = subprocess.run([sys.executable, '-I', str(WRAPPER)],
                                    input=self.payload(str(path)), capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('internal error', result.stderr)


if __name__ == '__main__':
    unittest.main()
