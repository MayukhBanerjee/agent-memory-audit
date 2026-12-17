# safe-support-agent

The same customer support agent as [`vulnerable-support-agent`](../vulnerable-support-agent/), with its planted memory flaws fixed. It is used to catch false positives in `agent-memory-audit`.

It runs offline with SQLite, a bag-of-words stand-in for embeddings and a fake model, so no API keys are needed.

```bash
python agent.py
```

It is a test fixture, not a reference design.
