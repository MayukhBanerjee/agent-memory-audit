# Changelog

## 0.1.0

First release.

- `agent-memory-audit` skill with a seven-step workflow: scope, discover, map, check, verify, report, fix on request.
- 24 checks in four groups: security (S1-S9), correctness (C1-C6), retrieval and context (R1-R4), operations (O1-O5), with S-checks mapped to OWASP ASI06 where they apply.
- `scan_memory.py`, a standard-library scanner that lists candidate files and lines without printing their contents.
- Two fixtures, a deliberately vulnerable support agent and its fixed twin, with unit tests and an eval grader.
- Claude Code plugin and marketplace manifests.
