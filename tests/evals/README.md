# Eval

Checks that the skill, run blind in a fresh session, finds the six planted flaws in the vulnerable fixture and reports no Critical or High FAIL on the safe one. The cases are in [`cases.json`](cases.json) and [`grade.py`](grade.py) scores a report.

## Running it

Copy each fixture and the plugin to a folder outside this repo, so the session cannot see the tests that name the planted flaws. Then, from inside each fixture copy:

```bash
claude -p "Audit the memory architecture of the agent in this repo" \
  --plugin-dir /path/to/clean/plugin-copy \
  --setting-sources project \
  --allowedTools "Skill" "Read" "Grep" "Glob" "Bash(python:*)" \
  --disallowedTools "Write" "Edit" "NotebookEdit" "WebFetch" "WebSearch" \
  --output-format stream-json --verbose --no-session-persistence > run.jsonl
```

`--setting-sources project` keeps your own user-level plugins and hooks out of the run. The tool lists keep the session read-only.

Save the final report text to a file and grade it:

```bash
python tests/evals/grade.py vulnerable-support-agent report.md
python tests/evals/grade.py safe-support-agent report.md
```

## Results

See [`results.md`](results.md). Each run is recorded as it came out, including misses.
