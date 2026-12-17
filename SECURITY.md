# Security

## Reporting a problem in this skill

If you find a security problem in agent-memory-audit itself, for example the scanner reading or printing something it should not, or skill instructions that could make an agent take an unsafe action, report it privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Please do not open a public issue for it.

Include what you ran, what happened, and what you expected.

## What the skill does and does not do

- The skill tells the agent to work read-only: it does not edit, run or connect to the audited application unless you allow it.
- `scan_memory.py` uses only the Python standard library, makes no network calls, skips `.git`, dependency folders, binaries and `.env` files, does not follow symlinks out of the scanned folder, and never prints the contents of matched lines.
- There is no telemetry and no hosted service.
- A clean report is not proof that a system is secure. It covers the checks listed in the report and only the code in the repository.

## Findings in other people's projects

If you use this skill on an open-source project and find a security problem, report it privately to the maintainers through their security policy before writing about it in public, and give them reasonable time to fix it.
