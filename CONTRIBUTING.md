# Contributing

The most useful contributions come from real failures: a memory bug you hit in a real agent that the checks missed, a false positive on code that was safe, or a framework the scanner does not recognise.

## Reporting a missed issue or a false positive

Open an issue with the matching template. Include the check ID, a minimal code sample (not your whole codebase, and no secrets or real user data), what the audit said and what was true.

## Adding or changing a check

A new check needs all of these in [`skills/agent-memory-audit/references/checks.md`](skills/agent-memory-audit/references/checks.md):

- an ID in the right group (S, C, R or O) and a default severity
- **Fails when**: one sentence a reviewer can decide from code
- **Where to look**: concrete calls, files or patterns
- a bad and a good example
- a test recipe
- a fix, with a matching section in `fix-patterns.md` if it needs code

Then update the count in `SKILL.md` and the report template, and add a CHANGELOG line. If the check can be planted in the vulnerable fixture without breaking the existing tests, add it there with a probe in `tests/test_fixtures.py` and fix it in the safe fixture.

Keep `SKILL.md` under 200 lines. Detail goes in `references/`.

## Changing the scanner

`scan_memory.py` must stay standard-library only, make no network calls, and never print matched line contents. Add a pattern to `PATTERNS`, and a test in `tests/test_scan.py` that shows it matching.

## Running the checks locally

```bash
python -m unittest discover -s tests -v
pip install "git+https://github.com/agentskills/agentskills#subdirectory=skills-ref"
skills-ref validate skills/agent-memory-audit
claude plugin validate .
```

To rerun the eval, see [`tests/evals/README.md`](tests/evals/README.md).

## Style

Plain sentences, no hype. Examples in the docs must be correct for the framework they name; if you are not sure, write a generic sketch instead.
