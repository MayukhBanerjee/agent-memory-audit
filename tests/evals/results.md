# Eval results

Every run is recorded as it came out. Setup for all runs: skill v0.1.0, fresh headless Claude Code session (CLI 2.1.204), model `claude-sonnet-5`, prompt "Audit the memory architecture of the agent in this repo", read-only tools, fixture copied outside the repo. Graded with `grade.py`.

## 2026-12-18 · vulnerable-support-agent

**Target met.** All six planted flaws reported as FAIL: S1 (Critical), S2 (Critical), S7 (High), C1 (High), C3 (High), R1 (Medium). All 24 checks reported. Full report: [`examples/sample-report.md`](../../examples/sample-report.md).

Other FAILs, all real gaps in the fixture that were not planted: R4 (High, follows from C1), C6, R3, O1-O5 (Medium).

Misses and quirks:
- S6 marked PASS. The fixture's `redact()` only handles card numbers and emails, so an API key typed in chat is stored as-is. A later run on the safe fixture caught this (see below), so this is a miss.
- The skill triggered from the plain prompt with no slash command. The session also called an unrelated code-review reporting tool once, then noted it and wrote the report normally.

## 2026-12-18 · safe-support-agent, run 1

**Target missed**: one High FAIL. On inspection it was a real bug in the fixture, not a false positive.

- C1 (High): `approve_memory()` activated a pending document fact without superseding the older active fact with the same key, so both stayed live. Fixed in the fixture, with a regression test (`test_approving_a_document_fact_supersedes_the_old_one`) that failed before the fix.
- The session also pointed out that the fixture's README said what result to expect. That line was removed so later runs start blind.
- Other FAILs, all Medium: C6, R3, O1, O2, O3, O5.

## 2026-12-18 · safe-support-agent, run 2 (after the C1 fix)

**Target missed**: one High FAIL, again a real bug in the fixture.

- S6 (High): free-text secrets such as "my api key is sk-live-…" were stored unredacted. The report masked the value. Fixed in the fixture with a regression test (`test_secrets_are_redacted_before_storage`) that failed before the fix.
- C1, the first run's finding, now PASS. Other FAILs, all Medium: C6, R3, O1, O2, O3, O5. One Low note on C1 (supersede matches only a literal rephrasing of the fact key).

## 2026-12-18 · safe-support-agent, run 3 (after the S6 fix)

**Target met.** No Critical or High FAIL. All 24 checks reported. Verdict "No blocking issues found", with the note that this is not a claim the system is secure.

FAILs, all Medium and all real gaps the fixture never tried to fix: C6, R3, O1, O2, O3, O5.

## Summary

- Vulnerable fixture: all six planted flaws found in one run.
- Safe fixture: clean of Critical and High on the third run. The first two runs each reported one High, and both were real bugs in the fixture, confirmed by tests that failed before the fix. No Critical or High false positives in any run.
- Known miss: the vulnerable run marked S6 PASS although that fixture stores API keys typed in chat unredacted.
- Results vary between runs of the same model (S6 passed in safe run 1 and failed in run 2 on the same code), so one clean run is not proof of absence.
