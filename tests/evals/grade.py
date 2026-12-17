"""Grade an audit report against an eval case.

Usage: python tests/evals/grade.py <case-name> <report.md>

Reads the "Check results" table of a report written with the skill's template
and prints which expected FAILs were found and which FAILs at or above the
forbidden severity appeared.
"""
import json
import re
import sys
from pathlib import Path

CASES = Path(__file__).with_name("cases.json")
SEVERITY_RANK = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
ROW = re.compile(r"^\|\s*([SCRO]\d)\s*\|\s*([A-Z/]+)\s*\|\s*([A-Za-z]*)\s*\|", re.M)


def parse(report):
    return {check: (status, severity) for check, status, severity in ROW.findall(report)}


def grade(case, report):
    rows = parse(report)
    fails = {check: severity for check, (status, severity) in rows.items() if status == "FAIL"}
    missed = [c for c in case["must_fail"] if c not in fails]
    limit = case["no_fail_at_or_above"]
    blocked = [
        f"{c} ({s})" for c, s in sorted(fails.items())
        if limit and SEVERITY_RANK.get(s, -1) >= SEVERITY_RANK[limit]
    ]
    return {
        "checks_reported": len(rows),
        "expected_found": [c for c in case["must_fail"] if c in fails],
        "expected_missed": missed,
        "forbidden_fails": blocked,
        "all_fails": sorted(f"{c} ({s})" for c, s in fails.items()),
        "passed": not missed and not blocked and len(rows) == 24,
    }


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    case = next(c for c in json.loads(CASES.read_text())["cases"] if c["name"] == argv[1])
    result = grade(case, Path(argv[2]).read_text(encoding="utf-8"))
    print(json.dumps(result, indent=1))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
