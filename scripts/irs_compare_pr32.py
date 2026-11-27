"""Release check (session 7): PR #32's 8-state Schedule H batch vs the merged nationwide IRS dataset (#37).

    git show pr/32:eval/results/schedule_h.json > /tmp/pr32_schedule_h.json   # or origin/claude/schedule-h
    python scripts/irs_compare_pr32.py /tmp/pr32_schedule_h.json

Writes eval/results/irs_compare_pr32.json. Plain code, no network: #37's side is backend.irs_estimates.estimate_for_cms.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.irs_estimates import estimate_for_cms  # noqa: E402

OUT = REPO / "eval" / "results" / "irs_compare_pr32.json"


def compare(pr32: dict) -> dict:
    facilities = [o for o in pr32["outcomes"] if o["kind"] == "facility"]
    counts: Counter[str] = Counter()
    only_32, disagree = [], []
    for o in facilities:
        est = estimate_for_cms(o["key"])
        matched_32 = str(o["status"]).startswith("matched")
        counts["pr37_has_estimate"] += est is not None
        counts["pr32_matched"] += matched_32
        if not matched_32:
            continue
        if est is None:
            only_32.append({"ccn": o["key"], "state": o["state"], "ein": o["ein"],
                            "free": o["free_care_fpl_percent"], "discount": o["discounted_care_fpl_percent"]})
            continue
        a = (o["free_care_fpl_percent"], o["discounted_care_fpl_percent"])
        b = (est.get("free_care_fpl_percent"), est.get("discounted_care_fpl_percent"))
        if a == b:
            counts["both_same_limits"] += 1
        else:
            counts["both_different_limits"] += 1
            disagree.append({"ccn": o["key"], "state": o["state"], "pr32": {"ein": o["ein"], "free": a[0], "discount": a[1]},
                             "pr37": {"ein": est.get("ein"), "free": b[0], "discount": b[1], "org": est.get("org_name"),
                                      "value_level": est.get("value_level")}})
    return {"states": pr32.get("states"), "cms_facilities": len(facilities), **counts,
            "pr32_only": only_32, "disagreements": disagree}


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    result = compare(json.loads(Path(argv[0]).read_text()))
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print({k: v for k, v in result.items() if not isinstance(v, list)})
    print(f"pr32_only={len(result['pr32_only'])} disagreements={len(result['disagreements'])} -> {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
