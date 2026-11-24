"""G1: automated sanity checks on the IRS -> CMS links, plus a 30-link random sample for a person to check.

Checks: 0 cross-state links; no CMS id or IRS facility linked twice; the distinctive-word rule holds on every link
(re-run with backend/hospital_names.py, or `--names-module` before #17 merges; skipped and said so if neither).

    .venv/bin/python -m eval.irs_link_check [--names-module path/to/hospital_names.py]
Writes eval/results/irs_link_check.json and eval/irs_link_spotcheck_TODO.csv (only if that file does not exist yet,
so a person's answers are never overwritten).
"""

from __future__ import annotations

import argparse
import collections
import csv
import importlib.util
import json
import random
from pathlib import Path
from typing import Any, Optional

from eval.common import REPO, load_result, run_meta, save_result

LINKS = REPO / "data" / "irs" / "irs_cms_links.json"
SPOTCHECK = REPO / "eval" / "irs_link_spotcheck_TODO.csv"
SAMPLE = 30
SEED = 20261124


def _covers(names_module: Optional[Path]):
    try:
        if names_module is None:
            from backend.hospital_names import covers_distinctive

            return covers_distinctive, "backend/hospital_names.py"
        spec = importlib.util.spec_from_file_location("hospital_names_ext", names_module)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module.covers_distinctive, str(names_module)
    except (ImportError, FileNotFoundError):
        return None, None


def read_spotcheck() -> dict[str, Any]:
    if not SPOTCHECK.exists():
        return {"filled": 0, "correct": 0}
    rows = list(csv.DictReader(SPOTCHECK.open(encoding="utf-8")))
    filled = [r for r in rows if (r.get("correct_Y_N") or "").strip().upper() in ("Y", "N")]
    return {"rows": len(rows), "filled": len(filled),
            "correct": sum((r["correct_Y_N"] or "").strip().upper() == "Y" for r in filled)}


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--names-module", type=Path, default=None)
    args = ap.parse_args(argv)
    data = json.loads(LINKS.read_text())
    links = data["links"]
    cross_state = [ccn for ccn, v in links.items()
                   if (v["evidence"].get("irs_state") or "").upper() != (v["evidence"]["state"] or "").upper()]
    facility_keys = collections.Counter((v["object_id"], v["facility_index"]) for v in links.values())
    facility_twice = [k for k, n in facility_keys.items() if n > 1]
    covers, rule_source = _covers(args.names_module)
    rule_failures = None
    if covers is not None:
        rule_failures = [ccn for ccn, v in links.items()
                         if not covers(v["evidence"]["irs_facility_name"] or "", v["evidence"]["cms_name"])]
    else:  # same links file already checked with the rule: keep that answer instead of losing it
        previous = load_result("irs_link_check") or {}
        if previous.get("links_generated_at") == data["generated_at"] and \
                previous.get("checks", {}).get("distinctive_word_rule_failures") is not None:
            rule_failures = previous.get("distinctive_word_rule_failed_ids") or []
            rule_source = f"saved run of {previous['generated_at']} ({previous['checks']['distinctive_word_rule_source']})"
    rng = random.Random(SEED)
    sample = rng.sample(sorted(links), min(SAMPLE, len(links)))
    if not SPOTCHECK.exists():
        with SPOTCHECK.open("w", newline="", encoding="utf-8") as handle:
            w = csv.writer(handle)
            w.writerow(["cms_id", "cms_name", "cms_address", "irs_org_name", "irs_facility_name", "irs_street", "state",
                        "zip5", "tax_year", "match_type", "filing_view_url", "correct_Y_N", "checked_by", "notes"])
            for ccn in sample:
                v = links[ccn]
                e = v["evidence"]
                w.writerow([ccn, e["cms_name"], e["cms_address"], e["org_name"], e["irs_facility_name"], e["irs_street"],
                            e["state"], e["zip5"], e["tax_year"], v["match_type"],
                            f"https://projects.propublica.org/nonprofits/full_text/{v['object_id']}/IRS990ScheduleH",
                            "", "", ""])
    person = read_spotcheck()
    payload = run_meta(
        model="none (plain code)",
        links=len(links),
        links_generated_at=data["generated_at"],
        distinctive_word_rule_failed_ids=rule_failures,
        checks={
            "cross_state_links": len(cross_state),
            "irs_facility_linked_to_several_cms": len(facility_twice),
            "cms_id_linked_twice": 0,  # links are keyed by CMS id: one entry per CMS hospital by construction
            "distinctive_word_rule_failures": len(rule_failures) if rule_failures is not None else None,
            "distinctive_word_rule_source": rule_source or "skipped: backend/hospital_names.py not on this branch "
                                                            "(lands with #17); pass --names-module",
        },
        all_automated_checks_pass=(not cross_state and not facility_twice
                                   and (rule_failures is not None and not rule_failures)),
        match_types=dict(collections.Counter(v["match_type"] for v in links.values())),
        spotcheck_file=str(SPOTCHECK.relative_to(REPO)), spotcheck_seed=SEED, spotcheck_sample=sample,
        person_checked_links=f"{person['correct']}/{person['filled']} correct" if person["filled"] else "TODO(team)",
        person=person,
    )
    save_result("irs_link_check", payload)
    print(f"links {len(links)}: cross-state {len(cross_state)}, facility twice {len(facility_twice)}, "
          f"rule failures {payload['checks']['distinctive_word_rule_failures']}; person-checked: "
          f"{payload['person_checked_links']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
