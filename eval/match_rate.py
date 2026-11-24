"""Hospital matching: does a bill's hospital name + address reach the right policy, or the right CMS facility?

Runs POST /api/hospitals/match in-process (the route the app calls) on two sets, no model calls:

  A. Hospitals with a cached policy: every bill and messy document whose truth names its policy (sample_bills/,
     eval/data/messy/), plus each linked CMS facility of each cached policy (data/cms_policy_links.json) written the
     way a bill prints it. Right = the matched policy slug is the expected one.
  B. 20 CMS hospitals with no policy, picked at random with a fixed seed, names written the way bills print them
     (title case, "Med Ctr", no "Inc"), with the facility's street address. Right = `cms.ccn` is that facility and no
     policy is claimed.
  B-hard. The same 20 with only "PO Box 1000, <state>" as the address (no city or ZIP to lean on).
  N. 15 made-up hospital names in real states: anything returned is wrong.

Wrong = a policy or facility was returned but it's a different one (the dangerous case). No match = nothing returned
(the patient picks from search; safe). Thresholds are the ones the app ships (backend/policies.py MATCH_THRESHOLD,
backend/cms_hospitals.py MATCH_MIN / MATCH_LEAD); this script only measures them.

    .venv/bin/python -m eval.match_rate
"""

from __future__ import annotations

import json
import random
import re
from typing import Any, Optional

from eval.common import DATA, REPO, run_meta, save_result

SEED = 1124
RANDOM_CMS = 20


def _bill_cases() -> list[dict[str, Any]]:
    cases = []
    for path in sorted((DATA / "bills").glob("*.truth.json")) + sorted((DATA / "messy").glob("*.truth.json")):
        t = json.loads(path.read_text())
        acct = t.get("account") or t
        if acct and acct.get("hospital_slug") and acct.get("hospital_name"):
            cases.append({"set": "A", "source": path.name.removesuffix(".truth.json"), "name": acct["hospital_name"],
                          "address": acct.get("hospital_address"), "want_slug": acct["hospital_slug"]})
    return cases


def _bill_style(name: str) -> str:
    """How a bill might print a CMS name: title case, common abbreviations, no corporate suffix."""
    out = re.sub(r",?\s+(INC|LLC)\.?$", "", name.strip())
    out = out.replace("MEDICAL CENTER", "MED CTR") if "MEDICAL CENTER" in out and len(out) % 2 else out
    return out.title()


def _address(h: Any) -> str:
    return f"{h.address.title()}, {h.city.title()}, {h.state} {h.zip}"


def _linked_cases() -> list[dict[str, Any]]:
    from backend import cms_hospitals

    return [{"set": "A", "source": f"cms {h.ccn}", "name": _bill_style(h.name), "address": _address(h),
             "want_slug": h.slug} for h in cms_hospitals.load() if h.slug]


def _random_cases() -> list[dict[str, Any]]:
    from backend import cms_hospitals

    pool = [h for h in cms_hospitals.load() if not h.slug and h.hospital_type == "Acute Care Hospitals"]
    picked = random.Random(SEED).sample(pool, RANDOM_CMS)
    return [{"set": "B", "source": f"cms {h.ccn}", "name": _bill_style(h.name), "address": _address(h),
             "want_ccn": h.ccn} for h in picked]


# Not "Lakeside Pretend Medical Center": that is the sample bill's hospital and maps to a policy on purpose
# (backend/policies.py DEMO_ALIASES).
FAKE_NAMES = ["Riverbend Community Hospital", "Lantern Bay Medical Center", "Copper Hollow Regional Hospital",
              "St. Imaginary General Hospital", "Northfield Prairie Health", "Blue Heron Valley Medical Center",
              "Cedar Glen Memorial Hospital", "Harborpoint Children's Hospital", "Willow Creek Family Hospital",
              "Sunmesa Regional Medical Center", "Granite Pass Hospital", "Maple Ford Community Hospital",
              "Oak Lantern Health System", "Silver Fern Medical Center", "Pinecrest Hollow Hospital"]
FAKE_STATES = ["OH", "WI", "TX", "CA", "NY", "FL", "MN", "GA", "AZ", "WA", "IL", "PA", "NC", "CO", "MO"]


def _hard_and_negative(random_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from backend import cms_hospitals

    states = {h.ccn: h.state for h in cms_hospitals.load()}
    hard = [{**c, "set": "B-hard", "address": f"PO Box 1000, {states[c['want_ccn']]}"} for c in random_cases]
    fake = [{"set": "N", "source": "made up", "name": n, "address": f"100 Main St, Springfield, {s} 00000"}
            for n, s in zip(FAKE_NAMES, FAKE_STATES)]
    return hard + fake


def _judge(case: dict[str, Any], data: dict[str, Any]) -> str:
    cms = data.get("cms") or {}
    if case["set"] == "N":
        return "right" if not data.get("matched") and not cms else "wrong"
    if case["set"] == "A":
        if not data.get("matched"):
            return "no_match"
        return "right" if data.get("slug") == case["want_slug"] else "wrong"
    if data.get("matched"):
        return "wrong"  # claimed a policy for a hospital we have none for
    if not cms:
        return "no_match"
    return "right" if cms.get("ccn") == case["want_ccn"] else "wrong"


def _tally(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    count = {k: sum(r["outcome"] == k for r in rows) for k in ("right", "wrong", "no_match")}
    return {"cases": n, **count}


def main(argv: Optional[list[str]] = None) -> int:
    from fastapi.testclient import TestClient

    from backend import app as app_module

    client = TestClient(app_module.app)
    random_cases = _random_cases()
    cases = _bill_cases() + _linked_cases() + random_cases + _hard_and_negative(random_cases)
    rows = []
    for c in cases:
        data = client.post("/api/hospitals/match", json={"hospital_name": c["name"], "hospital_address": c["address"]}).json()["data"]
        rows.append({**c, "outcome": _judge(c, data), "got_slug": data.get("slug") if data.get("matched") else None,
                     "got_ccn": (data.get("cms") or {}).get("ccn"), "via": data.get("via")})
    summary = {s: _tally([r for r in rows if r["set"] == s]) for s in ("A", "B", "B-hard", "N")}
    save_result("match_rate", run_meta(seed=SEED, summary=summary, rule=__doc__.split("\n\n")[1].strip(), rows=rows))
    for s, t in summary.items():
        print(f"set {s}: {t['right']}/{t['cases']} right, {t['wrong']} wrong, {t['no_match']} no match")
    for r in rows:
        if r["outcome"] == "wrong":
            print(f"  WRONG {r['source']}: {r['name']} -> slug {r['got_slug']} ccn {r['got_ccn']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
