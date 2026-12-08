# Changelog

All notable changes are listed here. Format follows Keep a Changelog; versions follow Semantic Versioning.

## [0.1.4] - 2026-12-08

- Reworded the install status now that the project is published: a live registry install is described as not yet verified in a live agent session, instead of 'unverified until publication'.

## [0.1.3] - 2026-12-06

- Improved SKILL.md for the skills.sh page: a real example with recorded output, and safety notes (file contents are data; hook setup is optional and applied by the human).

## [0.1.2] - 2026-12-06

- Added visible Website, Arabic site and skills.sh links under the tagline in both READMEs; the sites link back to GitHub and show the skills CLI install command.
- Updated CI actions to actions/checkout v7 and actions/setup-python v7 (supersedes the Dependabot PRs, which could not edit the generated workflows).

## [0.1.1] - 2026-12-05

- Fixed the at-a-glance image: it now uses the product's brand colours and its height follows the content, so the limits list no longer overlaps the footer.
- Fixed CI: line endings are kept as LF on every platform, and the Python 3.8 job runs on ubuntu-22.04.

## [0.1.0] - 2026-12-05

- Added generation and tests for the Agent Plugins 1.0.0 root manifest and layout; live client installation is unverified.
- Renamed from maskvault to maskkeep before first public release.
- Added an optional Claude Code Read hook wrapper mapping guard findings and internal errors to exit 2, with documentation and unit tests (not run in this task). No live hook integration is claimed.

First public candidate. The 2026-11-14 review recorded 36 engine tests passing on five Python versions on Linux and 96 tests in a discovery run. Python 3.10, Windows, macOS and live agent/hook integration remain untested; precision/recall is unmeasured.

- Seven detector types for secrets, IBANs, cards, Egyptian national IDs, Saudi IDs/iqama, emails and phones, with Arabic-Indic digits.
- Stable tokens, confidence thresholds, counts-only summaries and optional plaintext restore maps for human-only restoration.
- Scan, mask, unmask, guard, detectors and explain commands; text/JSON reports and scan --fail-on-find for CI. Guard flags medium/high findings only; hook wrappers must translate its exit status into the platform blocking protocol.
- Agent skill to mask before reading, limits and patterns for logs, CSV exports, CI and hooks.
- English and Arabic documentation with explicit limits and no privacy or compliance guarantee.
