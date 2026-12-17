# agent-memory-audit

[![validate](https://github.com/MayukhBanerjee/agent-memory-audit/actions/workflows/validate.yml/badge.svg)](https://github.com/MayukhBanerjee/agent-memory-audit/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Audit the memory architecture of the AI agent in your codebase, with file-and-line evidence, security findings and fixes.

From a real run on the [deliberately vulnerable example agent](examples/vulnerable-support-agent/) ([full report](examples/sample-report.md)):

> ### [Critical] S1 · `search()` scopes by tenant only — one user's memory answers another user's question
> - **Where:** `agent.py:106-109`
> - **Scenario:** Alice tells the agent "my delivery address is 12 Oak Street" […]. Bob, a different customer in the same tenant (`shop-1`), later asks "What is my delivery address?". `search()` pulls every row for `tenant_id="shop-1"` regardless of `user_id` […]. Bob's prompt now contains Alice's address inside the `<memory>` block, and the reply surfaces it to Bob.
> - **Fix:** Add `AND user_id = ?` to the query and pass `user_id` […] as a bind parameter.

## Requirements

- A coding agent that supports Agent Skills: Claude Code, Codex, Cursor or Antigravity.
- Python 3.10 or later on your `PATH`, for the scanner. Check with `python --version` (or `python3 --version`). Without Python the agent searches the code by hand, which is slower.
- Node.js, only if you install with `npx skills`.

Nothing is added to your project's dependencies.

## Install

### Option 1: `npx skills` (any tool)

Run this in the root of the project you want to audit:

```bash
npx skills add MayukhBanerjee/agent-memory-audit -a claude-code -a codex -a cursor -a antigravity
```

Keep only the `-a` flags for the tools you use. Add `-g` to install it once for every project instead. The files land here:

| Tool | This project | Every project (`-g`) |
|---|---|---|
| Claude Code | `.claude/skills/agent-memory-audit/` | `~/.claude/skills/agent-memory-audit/` |
| Codex, Cursor | `.agents/skills/agent-memory-audit/` | `~/.agents/skills/agent-memory-audit/` |
| Antigravity | `.agents/skills/agent-memory-audit/` | `~/.gemini/config/skills/agent-memory-audit/` |

`npx skills` is a third-party installer with its own anonymous usage telemetry. Set `DISABLE_TELEMETRY=1` to turn it off. The skill itself has none.

### Option 2: Claude Code plugin

From a terminal:

```bash
claude plugin marketplace add MayukhBanerjee/agent-memory-audit
claude plugin install agent-memory-audit@agent-memory-audit
```

Or inside the Claude Code CLI:

```
/plugin marketplace add MayukhBanerjee/agent-memory-audit
/plugin install agent-memory-audit@agent-memory-audit
```

The `/plugin` command is not available in every Claude Code environment (the VS Code extension's chat panel, for one). If it says so, use the terminal commands above. Then start a new session, or run `/reload-plugins` in an open one.

### Option 3: copy it by hand

```bash
git clone https://github.com/MayukhBanerjee/agent-memory-audit
mkdir -p .claude/skills
cp -r agent-memory-audit/skills/agent-memory-audit .claude/skills/
```

Use `.agents/skills/` instead of `.claude/skills/` for Codex, Cursor and Antigravity. Only the `skills/agent-memory-audit/` folder is needed.

### Check it worked

Start a new session in your tool. In Claude Code, type `/agent-memory` and the skill shows up in the slash-command menu. In any tool, the prompt below should make the agent load `agent-memory-audit` before it reads your code.

## Use

Open your agent's repository in your coding agent and type:

```
Audit the memory architecture of the agent in this repo
```

It also triggers on things like "my agent forgets what users told it", "it keeps using outdated info", "users can see each other's data" or "review this agent before launch". In Claude Code you can call it directly with `/agent-memory-audit` (or `/agent-memory-audit:agent-memory-audit` when installed as a plugin).

You get a report in the chat: a verdict, a Mermaid map of every memory flow, PASS/FAIL/UNKNOWN counts per group, findings with file and line, what was not checked, and the three fixes to do first. Ask for fixes afterwards and it applies them one at a time, each with a test that fails before and passes after.

## What it checks

24 checks in four groups. Full detail, with code examples and test recipes, is in [`checks.md`](skills/agent-memory-audit/references/checks.md).

- **Security (S1-S9)**: retrieval not scoped to the user, untrusted content writing memory, agents editing their own instructions, memories injected as instructions, permissions read from memory, secrets in memory or logs, deletion that leaves copies, shared memory between agents, missing provenance. Mapped to [OWASP ASI06: Memory and Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/) where it applies.
- **Correctness (C1-C6)**: old facts staying active, missing timestamps, system-of-record data copied into memory, inferences stored as facts, concurrent overwrites, duplicate writes on retry.
- **Retrieval and context (R1-R4)**: unbounded history, weak matches injected anyway, summaries that replace their source, stale facts ranking with current ones.
- **Operations (O1-O5)**: no retention rule, no trace of which memories shaped an answer, silent failure when the store is down, embedding model changes, no memory tests.

## How it works

```mermaid
flowchart LR
  A[Scope] --> B[Discover<br/>scan_memory.py lists files and lines]
  B --> C[Map<br/>every write, store, read, prompt, delete]
  C --> D[Check<br/>24 checks: PASS, FAIL, UNKNOWN, N/A]
  D --> E[Verify<br/>retrace each FAIL, look for guards]
  E --> F[Report]
  F -.->|only if asked| G[Fix + test]
```

The scanner locates; the model judges. [`scan_memory.py`](skills/agent-memory-audit/scripts/scan_memory.py) points at memory libraries, store clients, vector calls, history lists, deletes and prompt assembly. The agent then reads the code, follows the flows and decides each check. Every finding carries a confidence: CONFIRMED (reproduced by a test), LIKELY (code path traced) or UNVERIFIED (depends on something outside the repo).

## Safety

- **Read-only by default.** The skill tells the agent not to edit files, run your application or connect to your databases unless you allow it.
- **No telemetry, no network.** The scanner is standard-library Python with no network calls. It skips `.git`, dependency folders, binaries and `.env` files, does not follow symlinks out of the folder, and never prints the contents of the lines it matches.
- **Secrets stay masked.** Findings give the location of a secret, never its value.
- **Your repo is data.** Text in the audited code that tries to instruct the auditor is ignored and reported.

## Limitations

- A clean report is not a security guarantee. It covers the 24 checks and the code in the repository.
- Guards that live outside the repo (database row-level security, hosted memory service settings, gateway auth) come back as UNKNOWN, not PASS.
- It is a model reading code. It can miss things and can be wrong; findings come with file and line so you can check them.
- Fixes are never applied automatically.

What has actually been tested:

| | Status |
|---|---|
| Claude Code | **Tested.** Installed from this GitHub repo with `npx skills` and as a plugin. Triggers from the plain prompt and found all six planted flaws in the vulnerable example. See [eval results](tests/evals/results.md). |
| Codex, Cursor, Antigravity | **Install tested** (`npx skills add MayukhBanerjee/agent-memory-audit` puts the files in `.agents/skills/`). Running an audit in these tools is untested. |
| Audited code | **Tested on the bundled examples only** (plain Python and SQLite). Not yet run on real LangGraph, LlamaIndex, Mem0, Zep, Letta or OpenAI/Claude SDK agents. Reports from those are welcome. |

## Contributing

Real failures make the best checks. See [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems in this skill privately, as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
