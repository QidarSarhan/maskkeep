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

Quote the script path in the command if it contains spaces. On Windows the
documented interpreter spelling elsewhere in this project is `py -3 -I`;
The wrapper tests cover exit codes. On Windows, use the checks below with your actual
installation before relying on it.

The supplied evidence records the existing engine tests on Linux with Python
3.8.20, 3.9.25, 3.11.18, 3.12.3 and 3.13.18 only. It proves no wrapper test or
live Claude Code hook run. The new wrapper tests have not been executed in this
rename task (Python execution is prohibited). Run
`python3 -m unittest discover -s tests -p test_hook_wrapper.py` or
`pytest tests/test_hook_wrapper.py` when Python execution is allowed.

Exit 2 is the blocking protocol in Claude Code's hooks documentation (docs.anthropic.com/en/docs/claude-code/hooks). Use the manual Read check below to test the client.
This example covers Read only, not Bash, other tools, subprocess reads or other
agents. No enforcement for other platforms is claimed. Guard still checks only
medium/high findings; a clean result is not proof of safety. Platform permissions
and sandbox controls must cover other read paths. Use the manual checks above to verify Read blocking in your Claude Code session.
