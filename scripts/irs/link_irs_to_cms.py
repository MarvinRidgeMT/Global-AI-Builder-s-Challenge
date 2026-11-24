#!/usr/bin/env python3
"""G1 step 3: link IRS Schedule H facilities to the CMS hospital list. Deterministic and conservative.

Rule, in order (no cross-state links, no many-to-one guesses):
1. same state;
2. same ZIP5, and the CMS name's distinctive words all appear in the IRS facility name
   (`backend/hospital_names.covers_distinctive`, the rule #17 uses for bill matching; no looser matcher here);
3. if several CMS rows pass, the street-address number breaks the tie; still several -> ambiguous;
4. a CMS hospital claimed by several IRS facilities keeps the one whose street number matches, if exactly one does;
   otherwise none of them.
Everything that does not link goes to data/irs/irs_unmatched.csv with the reason.

    python scripts/irs/link_irs_to_cms.py --cms data/cms_hospitals.csv
Until #17 merges, pass #17's files explicitly (see --names-module); the meta records which commit was used.
"""

from __future__ import annotations

import argparse
import collections
import csv
import gzip
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data" / "irs" / "schedule_h_facilities.json.gz"
LINKS = ROOT / "data" / "irs" / "irs_cms_links.json"
UNMATCHED = ROOT / "data" / "irs" / "irs_unmatched.csv"

Covers = Callable[[str, str], bool]


def street_number(address: Optional[str]) -> Optional[str]:
    match = re.match(r"\s*(\d+)", address or "")
    return match.group(1) if match else None


def load_cms(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [{**row, "zip5": (row.get("zip") or "")[:5].zfill(5) if row.get("zip") else ""} for row in csv.DictReader(handle)]


def candidates_for(facility: dict[str, Any], by_state_zip: dict[tuple[str, str], list[dict[str, str]]],
                   covers: Covers) -> tuple[list[dict[str, str]], str]:
    state, zip5, name = facility.get("state"), facility.get("zip5"), facility.get("facility_name") or ""
    if not state:
        return [], "no_state"
    if not zip5:
        return [], "no_zip"
    in_zip = by_state_zip.get((state.upper(), zip5), [])
    if not in_zip:
        return [], "no_cms_hospital_in_zip"
    named = [row for row in in_zip if covers(name, row["name"])]
    if not named:
        return [], "name_rule_failed"
    if len(named) == 1:
        return named, "zip_name"
    number = street_number(facility.get("street"))
    by_number = [row for row in named if number and street_number(row["address"]) == number]
    if len(by_number) == 1:
        return by_number, "zip_name_street_number"
    return named, "ambiguous_several_cms"


def link(dataset: dict[str, Any], cms_rows: list[dict[str, str]], covers: Covers) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    by_state_zip: dict[tuple[str, str], list[dict[str, str]]] = collections.defaultdict(list)
    for row in cms_rows:
        by_state_zip[(row["state"].upper(), row["zip5"])].append(row)
    orgs = dataset["orgs"]
    proposals: dict[str, list[tuple[dict[str, Any], dict[str, str], str]]] = collections.defaultdict(list)
    unmatched: list[dict[str, Any]] = []
    for f in dataset["facilities"]:
        found, how = candidates_for(f, by_state_zip, covers)
        if len(found) == 1:
            proposals[found[0]["ccn"]].append((f, found[0], how))
        else:
            unmatched.append({"facility": f, "reason": how, "candidates": [r["ccn"] for r in found]})
    links: dict[str, Any] = {}
    for ccn, claims in sorted(proposals.items()):
        chosen = claims
        if len(claims) > 1:
            chosen = [c for c in claims if street_number(c[0].get("street")) and
                      street_number(c[0].get("street")) == street_number(c[1]["address"])]
            for f, _, _ in claims:
                if len(chosen) != 1 or f is not chosen[0][0]:
                    unmatched.append({"facility": f, "reason": "cms_claimed_by_several_irs_facilities", "candidates": [ccn]})
            if len(chosen) != 1:
                continue
        f, row, how = chosen[0]
        org = orgs[f["object_id"]]
        links[ccn] = {
            "ein": f["ein"], "object_id": f["object_id"], "facility_index": f["facility_index"],
            "match_type": how if len(claims) == 1 else f"{how}+street_number_among_claims",
            "evidence": {"irs_facility_name": f["facility_name"], "cms_name": row["name"], "state": row["state"],
                         "zip5": row["zip5"], "irs_street": f.get("street"), "cms_address": row["address"],
                         "org_name": org["org_name"], "tax_year": org["tax_year"], "irs_state": f.get("state")},
        }
    return links, unmatched


def _load_covers(names_module: Optional[Path]) -> Covers:
    if names_module is None:
        from backend.hospital_names import covers_distinctive

        return covers_distinctive
    spec = importlib.util.spec_from_file_location("hospital_names_pr17", names_module)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.covers_distinctive


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cms", type=Path, default=ROOT / "data" / "cms_hospitals.csv")
    parser.add_argument("--cms-meta", type=Path, default=None, help="CMS list meta (source, release date)")
    parser.add_argument("--names-module", type=Path, default=None,
                        help="path to hospital_names.py when it is not importable yet (before #17 merges)")
    parser.add_argument("--source-note", default="data/cms_hospitals.csv + backend/hospital_names.py on this branch")
    args = parser.parse_args()
    covers = _load_covers(args.names_module)
    dataset = json.loads(gzip.decompress(DATASET.read_bytes()))
    cms_rows = load_cms(args.cms)
    links, unmatched = link(dataset, cms_rows, covers)
    reasons = collections.Counter(u["reason"] for u in unmatched)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rule": "same state -> ZIP5 + CMS distinctive words present in the IRS name (backend/hospital_names."
                "covers_distinctive) -> street-number tiebreak; no cross-state links, no many-to-one guesses",
        "cms_source": args.source_note,
        "cms_meta": json.loads(args.cms_meta.read_text()) if args.cms_meta else None,
        "cms_hospitals": len(cms_rows),
        "irs_facilities": len(dataset["facilities"]),
        "linked": len(links),
        "unmatched": len(unmatched),
        "unmatched_by_reason": dict(reasons.most_common()),
        "cms_by_ownership": dict(collections.Counter(r.get("ownership") or "" for r in cms_rows).most_common()),
        "linked_by_ownership": dict(collections.Counter(
            next(r.get("ownership") or "" for r in cms_rows if r["ccn"] == ccn) for ccn in links).most_common()),
        "links": links,
    }
    LINKS.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    with UNMATCHED.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["reason", "candidate_cms_ids", "ein", "object_id", "facility_index", "facility_name", "street",
                         "city", "state", "zip5"])
        for u in sorted(unmatched, key=lambda x: (x["reason"], x["facility"].get("state") or "",
                                                  x["facility"].get("facility_name") or "")):
            f = u["facility"]
            writer.writerow([u["reason"], " ".join(u["candidates"]), f.get("ein"), f.get("object_id"), f.get("facility_index"),
                             f.get("facility_name"), f.get("street"), f.get("city"), f.get("state"), f.get("zip5")])
    print(f"linked {len(links)} of {len(cms_rows)} CMS hospitals; unmatched IRS facilities {len(unmatched)} {dict(reasons)}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
