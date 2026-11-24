"""Dated list of what changed during the challenge, from git log (for docs/DEVPOST.md "Built during the event").

    .venv/bin/python scripts/changes_since.py                     # since 2026-11-23, on HEAD
    .venv/bin/python scripts/changes_since.py --since 2026-11-23 --ref origin/main

Prints Markdown: one line per non-merge commit whose subject starts with feat/fix/eval/test, grouped by day (ET), with
the short hash so a judge can open each one. Docs-only and chore commits are counted, not listed.
"""

from __future__ import annotations

import argparse
import subprocess
from collections import OrderedDict
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[1]
DEVPOST = REPO / "docs" / "DEVPOST.md"
START, END = "<!-- changes:start (scripts/changes_since.py --write) -->", "<!-- changes:end -->"
LISTED = ("feat", "fix", "eval", "test", "perf", "refactor")


def commits(since: str, ref: str) -> list[tuple[str, str, str]]:
    out = subprocess.check_output(
        ["git", "log", ref, "--no-merges", f"--since={since} 00:00 -0500", "--date=format-local:%Y-%m-%d",
         "--format=%h%x09%ad%x09%s"], cwd=REPO, text=True, env={"TZ": "America/New_York", "PATH": "/usr/bin:/bin"})
    return [tuple(line.split("\t", 2)) for line in out.splitlines() if line.count("\t") == 2]  # type: ignore[misc]


def markdown(rows: list[tuple[str, str, str]]) -> str:
    by_day: "OrderedDict[str, list[str]]" = OrderedDict()
    other = 0
    for sha, day, subject in reversed(rows):
        kind = subject.split(":", 1)[0].split("(", 1)[0].strip()
        if kind in LISTED and "offline re-run" not in subject:
            by_day.setdefault(day, []).append(f"- `{sha}` {subject}")
        else:
            other += 1
    lines = []
    for day, items in by_day.items():
        lines += [f"**{day}**", "", *items, ""]
    lines.append(f"Plus {other} docs, results and chore commits. Full list: `git log --since=2026-11-23 --no-merges`.")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default="2026-11-23")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--write", action="store_true", help=f"replace the block between the markers in {DEVPOST.name}")
    args = ap.parse_args(argv)
    text = markdown(commits(args.since, args.ref))
    if not args.write:
        print(text)
        return 0
    doc = DEVPOST.read_text()
    start, end = doc.index(START) + len(START), doc.index(END)
    DEVPOST.write_text(doc[:start] + "\n" + text + "\n" + doc[end:])
    print(f"updated {DEVPOST.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
