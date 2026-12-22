# Claude Code Read hook wrapper

`hooks/claude_pretooluse.py` is an optional standard-library wrapper around
`scripts/maskkeep.py guard`. It reads one JSON object from stdin, requires
`tool_name: "Read"` and a nonempty string `tool_input.file_path`, and invokes
the guard with an argument list, without a shell. Relative paths use the hook's
working directory. It discards child output and never echoes the path or payload.

Guard clean (0) becomes 0; findings (1) become 2. Invalid JSON, missing fields,
unexpected tool names, launch failures and every other guard status fail closed
with exit 2 and a generic, clear stderr message. The guard itself is unchanged.

Merge this snippet into the project's `.claude/settings.json` `hooks` settings.
Replace the absolute wrapper path with your installed copy; keep the Read matcher.
The command assumes `python3` is available on PATH:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Read",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -I /absolute/path/to/skills/maskkeep/hooks/claude_pretooluse.py"
          }
        ]
      }
    ]
  }
}
```

Quote the script path if it contains spaces. On Windows, use `py -3 -I` in
place of `python3 -I`.

## What CI checks

CI runs `python -I -W error -m unittest discover -s tests` and
`python -I tools/build.py --check` on Linux, Windows and macOS. The suite
includes the engine tests and `test_hook_wrapper.py`. The wrapper tests
cover clean reads, findings, invalid and oversized input, timeouts and
guard failures. They also run the wrapper with the real guard subprocess.
CI does not exercise a live Claude Code hook session.

To run just the wrapper tests from the repository root, use
`python3 -I -W error -m unittest discover -s tests -p test_hook_wrapper.py`
(on Windows, replace `python3` with `py -3`).

## Check Read blocking in Claude Code

After configuring the hook, ask Claude Code to read two disposable files
with the Read tool. Use ordinary prose in one and `user@example.com` in the
other. The first read should succeed. The second should be blocked with
exit code 2, as described in the [Claude Code hooks documentation](https://docs.anthropic.com/en/docs/claude-code/hooks).

This example covers Read only, not Bash, other tools, subprocess reads or other
agents. No enforcement for other platforms is claimed. Guard still checks only
medium/high findings; a clean result is not proof of safety. Platform permissions
and sandbox controls must cover other read paths.
