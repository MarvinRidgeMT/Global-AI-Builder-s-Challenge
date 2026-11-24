#!/usr/bin/env python3
"""eval/results/live_mode_check.csv -> frontend/public/hand_check.json, for the "Hand-checked by the team" chip.

A row counts as checked only when `checked_by` is filled in AND `reader_right` is yes or no. Until someone checks,
`checked` is 0 and the UI says "not yet checked": the chip never shows a number nobody produced.

    .venv/bin/python -m scripts.hand_check_json
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = REPO_ROOT / "eval" / "results" / "live_mode_check.csv"
DEFAULT_OUT = REPO_ROOT / "frontend" / "public" / "hand_check.json"
VERDICTS = {"yes": True, "no": False}


def build(csv_path: Path) -> dict[str, Any]:
    policies: dict[str, dict[str, Any]] = {}
    with Path(csv_path).open(newline="") as f:
        for row in csv.DictReader(f):
            url = (row.get("url") or "").strip()
            if not url:
                continue
            entry = policies.setdefault(url, {"hospital": (row.get("hospital") or "").strip(), "fields": 0,
                                              "checked": 0, "reader_right": 0})
            entry["fields"] += 1
            verdict = VERDICTS.get((row.get("reader_right") or "").strip().lower())
            if verdict is None or not (row.get("checked_by") or "").strip():
                continue
            entry["checked"] += 1
            entry["reader_right"] += int(verdict)
    return {"source": "eval/results/live_mode_check.csv", "policies": policies}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    data = build(args.csv)
    args.out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {args.out} ({len(data['policies'])} policies)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
