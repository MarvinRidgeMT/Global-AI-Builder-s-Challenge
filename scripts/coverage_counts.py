"""Coverage counts for the home page, map and README, from the data files (never typed by hand).

    .venv/bin/python scripts/coverage_counts.py   -> frontend/lib/coverage.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from backend import policies  # noqa: E402


def main() -> int:
    meta = json.loads((REPO / "data/cms_hospitals.meta.json").read_text())
    links = json.loads((REPO / "data/cms_policy_links.json").read_text())["links"]
    schedule_h = REPO / "data/schedule_h.json"
    estimates = 0
    if schedule_h.exists():
        estimates = sum(1 for r in json.loads(schedule_h.read_text()).get("records", []) if r.get("estimate_ready"))
    out = {
        "policies_read": len(policies.load_index()),
        "hospitals_covered_by_a_policy": len(links),
        "irs_filing_estimates": estimates,
        "hospitals_searchable": meta["rows"],
        "cms_released": meta["cms_released"],
        "source": "scripts/coverage_counts.py (cache/policies/index.json, data/cms_policy_links.json, data/cms_hospitals.meta.json)",
    }
    (REPO / "frontend/lib/coverage.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
