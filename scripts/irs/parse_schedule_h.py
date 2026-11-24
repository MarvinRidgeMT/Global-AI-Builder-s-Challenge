#!/usr/bin/env python3
"""G1 step 2: harvested IRS returns -> data/irs/schedule_h_facilities.json(.gz) + .meta.json.

Reads `<work>/harvest_manifest.jsonl` and `<work>/xml/*.xml.gz` from scripts/irs/harvest.py. One row per hospital facility
(Schedule H Part V Section A), with the free/discounted-care FPG limits from its linked Section B group as reported to the
IRS. Org-level fields (EIN, name, tax year, Part I, line-13 notes, XML sha256) are stored once per return.

    python scripts/irs/parse_schedule_h.py [--work /tmp/billback_irs]
"""

from __future__ import annotations

import argparse
import collections
import csv
import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runnable as a script

from scripts.irs.schedule_h_xml import ELEMENTS_USED, PARSER_VERSION, UnsafeXMLError, parse_return  # noqa: E402

OUT = ROOT / "data" / "irs" / "schedule_h_facilities.json.gz"
META = ROOT / "data" / "irs" / "schedule_h_facilities.meta.json"
HOSPITAL_NTEE = ("E20", "E21", "E22", "E24")  # IRS Form 1023-EZ instructions, NTEE codes, "Health Care"
NTEE_SOURCE = "https://www.irs.gov/instructions/i1023ez (NTEE codes: E20 Hospitals, E21 Community Health Systems, " \
              "E22 General Hospitals, E24 Specialty Hospitals; opened 2026-11-24)"
VIEW_URL = "https://projects.propublica.org/nonprofits/full_text/{object_id}/IRS990ScheduleH"
SCHEMA_NOTE = (
    "The IRS distributes the e-file XSD packages only through the e-Services Secure Object Repository (MeF EO release "
    "memo, Dec 16 2024: https://www.irs.gov/charities-non-profits/mef-exempt-organizations-and-other-tax-exempt-entities-"
    "release-memo-dec-16-2024). We could not open them. Element names are taken from accepted returns, which passed IRS "
    "schema validation; every return's returnVersion is counted below. TODO(A): confirm `elements_used` against "
    "IRS990ScheduleH.xsd for 2024v5.x and 2025v4.x with e-Services access."
)


def load_bmf(work: Path) -> dict[str, str]:
    ntee: dict[str, str] = {}
    for path in sorted(work.glob("eo*.csv")):
        with path.open(encoding="latin-1", newline="") as handle:
            for row in csv.DictReader(handle):
                ntee[str(row.get("EIN") or "").zfill(9)] = (row.get("NTEE_CD") or "").strip().upper()
    return ntee


def _facility_row(ret: dict[str, Any], f: dict[str, Any], manifest_row: dict[str, Any]) -> dict[str, Any]:
    free = f["free_care"] or {}
    dscnt = f["discounted_care"] or {}
    text_bits = [field["raw"] for field in (free, dscnt) if field.get("status") == "text"]
    return {
        "id": f"{manifest_row['object_id']}:{f['order']}",
        "ein": ret["ein"] or manifest_row["ein"],
        "object_id": manifest_row["object_id"],
        "facility_index": f["order"],
        "line_number": f["line_number"],
        "reporting_group": f["reporting_group"],
        "facility_name": f["name"],
        "street": f["street"], "city": f["city"], "state": f["state"], "zip5": f["zip5"],
        "website": f["website"],
        "section_b_link": f["section_b_link"],
        "fpg_used": f["fpg_used"],
        "free_care_fpl_percent": free.get("percent"),
        "free_care_status": free.get("status") if f["section_b_link"] else "no_section_b_link",
        "discounted_care_fpl_percent": dscnt.get("percent"),
        "discounted_care_status": dscnt.get("status") if f["section_b_link"] else "no_section_b_link",
        "other_text": " | ".join(text_bits) or None,
        "fap_url": (f["fap_urls"] or {}).get("fap"),
        "fap_application_url": (f["fap_urls"] or {}).get("fap_application"),
        "fap_summary_url": (f["fap_urls"] or {}).get("fap_summary"),
    }


def build(work: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest: dict[str, dict[str, Any]] = {}
    with (work / "harvest_manifest.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            manifest[row["object_id"]] = row  # dedupe on resume
    counts = collections.Counter()
    versions = collections.Counter()
    links = collections.Counter()
    orgs: dict[str, dict[str, Any]] = {}
    facilities: list[dict[str, Any]] = []
    for object_id, mrow in sorted(manifest.items()):
        counts["candidate_returns"] += 1
        xml = gzip.decompress((work / "xml" / f"{object_id}.xml.gz").read_bytes())
        try:
            ret = parse_return(xml)
        except UnsafeXMLError:
            counts["refused_unsafe_xml"] += 1
            continue
        if ret is None:
            counts["no_schedule_h_element"] += 1
            continue
        counts["schedule_h_returns"] += 1
        versions[ret["return_version"]] += 1
        if not ret["facilities"]:
            counts["schedule_h_without_part_v_facilities"] += 1
        counts["unlinked_section_b_groups"] += len(ret["unlinked_section_b_groups"])
        orgs[object_id] = {
            "ein": ret["ein"] or mrow["ein"], "org_name": ret["org_name"] or mrow["taxpayer_name"],
            "tax_year": ret["tax_year"], "tax_period_end": ret["tax_period_end"], "return_version": ret["return_version"],
            "source_zip": mrow["source_zip"], "member": mrow["member"], "xml_sha256": mrow["sha256"],
            "filing_view_url": VIEW_URL.format(object_id=object_id), "part_i": ret["part_i"],
            "line13_notes": ret["line13_notes"], "facility_count": len(ret["facilities"]),
        }
        for f in ret["facilities"]:
            row = _facility_row(ret, f, mrow)
            links[row["section_b_link"] or "none"] += 1
            facilities.append(row)
    return {"orgs": orgs, "facilities": facilities}, {"counts": counts, "versions": versions, "links": links}


def summarize(dataset: dict[str, Any], stats: dict[str, Any], bmf: dict[str, str], work: Path) -> dict[str, Any]:
    fac = dataset["facilities"]
    status_free = collections.Counter(f["free_care_status"] for f in fac)
    status_dscnt = collections.Counter(f["discounted_care_status"] for f in fac)
    eins = {o["ein"] for o in dataset["orgs"].values()}
    hospital_bmf = {ein for ein, code in bmf.items() if code[:3] in HOSPITAL_NTEE}
    harvest = json.loads((work / "harvest_summary.json").read_text()) if (work / "harvest_summary.json").exists() else {}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "parser_version": PARSER_VERSION,
        "output": str(OUT.relative_to(ROOT)),
        "sources": {
            "download_page": harvest.get("download_page"),
            "index_urls": harvest.get("index_urls"),
            "zip_urls": harvest.get("zip_urls"),
            "eo_bmf_urls": harvest.get("bmf_urls"),
            "ntee_codes": NTEE_SOURCE,
            "schedule_h_instructions": "https://www.irs.gov/instructions/i990sh",
        },
        "selection": "Latest Form 990 per EIN across the 2026 and 2025 IRS publication-year indexes (max TAX_PERIOD, "
                     "SUB_DATE, RETURN_ID); kept when the return contains an IRS990ScheduleH element. NTEE codes are used "
                     "only to report gaps, never to drop a return.",
        "harvest": {k: harvest.get(k) for k in ("bytes_downloaded", "seconds", "finished_at", "zips_done", "latest_990_eins")},
        "schema": {"note": SCHEMA_NOTE, "return_versions": dict(stats["versions"].most_common()),
                   "elements_used": sorted(set(ELEMENTS_USED))},
        "counts": {
            **dict(stats["counts"]),
            "orgs": len(dataset["orgs"]),
            "facilities": len(fac),
            "facilities_numeric_free_care": status_free.get("ok", 0),
            "facilities_numeric_discounted_care": status_dscnt.get("ok", 0),
            "free_care_status": dict(status_free),
            "discounted_care_status": dict(status_dscnt),
            "facilities_with_fap_url": sum(bool(f["fap_url"]) for f in fac),
            "facility_section_b_links": dict(stats["links"]),
        },
        "ntee_check": {
            "bmf_hospital_ntee_eins": len(hospital_bmf),
            "schedule_h_eins_with_hospital_ntee": len(eins & hospital_bmf),
            "schedule_h_eins_without_hospital_ntee": len(eins - hospital_bmf),
            "hospital_ntee_eins_without_schedule_h_here": len(hospital_bmf - eins),
            "note": "A hospital-NTEE EIN without Schedule H here may file Schedule H under a parent EIN, have its latest "
                    "return outside these two publication years, or not operate a hospital facility.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=Path("/tmp/billback_irs"))
    args = parser.parse_args()
    dataset, stats = build(args.work)
    meta = summarize(dataset, stats, load_bmf(args.work), args.work)
    payload = {"schema_version": 1, "generated_at": meta["generated_at"], "parser_version": PARSER_VERSION, **dataset}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    OUT.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    meta["bytes_json"] = len(raw)
    meta["bytes_gzip"] = OUT.stat().st_size
    META.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    c = meta["counts"]
    print(f"orgs {c['orgs']} facilities {c['facilities']} numeric free {c['facilities_numeric_free_care']} "
          f"numeric discount {c['facilities_numeric_discounted_care']} fap urls {c['facilities_with_fap_url']} "
          f"gzip {meta['bytes_gzip']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
