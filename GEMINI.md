# MaskKeep

This extension bundles the `maskkeep` agent skill in `skills/maskkeep/`.

Activate the skill when: Mask sensitive values in a local file BEFORE the agent reads it. Use for logs, tickets and CSV exports containing MENA IDs, IBANs, cards or API keys; also handles supported emails and phones. Does not detect names or addresses. اخفِ القيم الحساسة من ملف محلي قبل ما يقرأه الوكيل، وغطِ أرقام الهوية وIBAN ومفاتيح API والإيميلات وأرقام الهاتف في logs وملفات CSV. Not for migration lock-risk reviews, pre-code architecture, payment gateway flows, schema compatibility proofs or spreadsheet conversion.

Its scripts live in `skills/maskkeep/scripts/` inside this extension's directory. Run them with `python3 -I` from the skill directory (on Windows: `py -3 -I`). They need Python 3.8+ and the standard library only, and make no network calls.

Never report a check as passed unless the script printed that result for the current files.
