#!/usr/bin/env python3
"""Translate a Claude Code Read PreToolUse payload into guard exit semantics."""
import json
from pathlib import Path
import subprocess
import sys


GUARD = Path(__file__).resolve().parents[1] / 'scripts' / 'maskkeep.py'

MAX_PAYLOAD_CHARS = 64 * 1024
GUARD_TIMEOUT_SECONDS = 10


def main():
    try:
        raw = sys.stdin.read(MAX_PAYLOAD_CHARS + 1)
        if len(raw) > MAX_PAYLOAD_CHARS:
            print('MaskKeep hook: blocked; hook payload exceeds {} characters.'.format(
                MAX_PAYLOAD_CHARS), file=sys.stderr)
            return 2
        payload = json.loads(raw)
        if not isinstance(payload, dict) or payload.get('tool_name') != 'Read':
            raise ValueError('expected Read payload')
        tool_input = payload.get('tool_input')
        if not isinstance(tool_input, dict):
            raise ValueError('expected tool_input')
        path = tool_input.get('file_path')
        if not isinstance(path, str) or not path.strip() or path == '-' or '\x00' in path:
            raise ValueError('expected file_path')
        result = subprocess.run(
            [sys.executable, '-I', str(GUARD), 'guard', '--', path],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=GUARD_TIMEOUT_SECONDS)
        if result.returncode == 0:
            return 0
        if result.returncode == 1:
            print('MaskKeep hook: blocked; guard found medium/high findings. '
                  'Mask the file before reading.', file=sys.stderr)
            return 2
    except subprocess.TimeoutExpired:
        print('MaskKeep hook: blocked; guard timed out.', file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError):
        # Never echo the payload, file path, child output or exception text.
        pass
    print('MaskKeep hook: blocked; invalid hook input or guard internal error. '
          'Check the hook configuration and local file access.', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
