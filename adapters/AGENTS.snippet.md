<!-- Paste into your project's AGENTS.md. For tools that read AGENTS.md but not agent skills. -->
## MaskKeep

When the task matches the following, read `.agents/skills/maskkeep/SKILL.md` first and follow it:
Mask sensitive values in a local file BEFORE the agent reads it. Use for logs, tickets and CSV exports containing MENA IDs, IBANs, cards or API keys; also handles supported emails and phones. Does not detect names or addresses. اخفِ القيم الحساسة من ملف محلي قبل ما يقرأه الوكيل، وغطِ أرقام الهوية وIBAN ومفاتيح API والإيميلات وأرقام الهاتف في logs وملفات CSV. Not for migration lock-risk reviews, pre-code architecture, payment gateway flows, schema compatibility proofs or spreadsheet conversion.

Copy the `maskkeep` skill folder to `.agents/skills/maskkeep/` so the paths above resolve. Run its scripts with `python3 -I` (on Windows: `py -3 -I`); never report a check as passed without the script output.
