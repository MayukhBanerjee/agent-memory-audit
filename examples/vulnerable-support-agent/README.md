# vulnerable-support-agent

> **Deliberately insecure.** This agent contains planted memory flaws for testing `agent-memory-audit`. Do not copy its code into a real system.

A small customer support agent with long-term memory. It runs offline with SQLite, a bag-of-words stand-in for embeddings and a fake model, so no API keys are needed.

```bash
python agent.py
```

The list of planted flaws is kept out of this folder on purpose, so an audit run on it starts blind. The tests in [`tests/test_fixtures.py`](../../tests/test_fixtures.py) show each one.
