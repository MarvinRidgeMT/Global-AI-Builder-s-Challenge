"""Refresh data/cms_hospitals.csv: every hospital registered with Medicare (CMS Hospital General Information).

Source: data.cms.gov Provider Data Catalog, dataset xubh-q36u ("Hospital General Information"). The script reads the
dataset's metadata for the current download URL and release date, downloads the CSV in memory, keeps the columns the
app needs, and writes data/cms_hospitals.meta.json with the source, release date, row count and fetch time.
Public reference data only (no patient data).

    .venv/bin/python scripts/update_cms_hospitals.py
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[1]
DATASET = "xubh-q36u"
META_URL = f"https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{DATASET}?show-reference-ids=false"
PAGE_URL = f"https://data.cms.gov/provider-data/dataset/{DATASET}"
OUT_CSV = REPO / "data" / "cms_hospitals.csv"
OUT_META = REPO / "data" / "cms_hospitals.meta.json"

# CMS column -> our column
COLUMNS = {
    "Facility ID": "ccn",
    "Facility Name": "name",
    "Address": "address",
    "City/Town": "city",
    "State": "state",
    "ZIP Code": "zip",
    "County/Parish": "county",
    "Telephone Number": "phone",
    "Hospital Type": "hospital_type",
    "Hospital Ownership": "ownership",
    "Emergency Services": "emergency_services",
}


def main() -> int:
    with httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "BillBack data refresh"}) as http:
        meta = http.get(META_URL).raise_for_status().json()
        url = next(d.get("downloadURL") or d.get("data", {}).get("downloadURL") for d in meta["distribution"])
        text = http.get(url).raise_for_status().content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    missing = [c for c in COLUMNS if c not in rows[0]]
    if missing:
        raise SystemExit(f"CMS changed the file: missing columns {missing}")
    slim = [{ours: (r[theirs] or "").strip() for theirs, ours in COLUMNS.items()} for r in rows]
    slim.sort(key=lambda r: (r["state"], r["name"], r["ccn"]))
    with OUT_CSV.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS.values()))
        writer.writeheader()
        writer.writerows(slim)
    OUT_META.write_text(json.dumps({
        "dataset": DATASET,
        "title": meta.get("title"),
        "source_page": PAGE_URL,
        "download_url": url,
        "cms_modified": meta.get("modified"),
        "cms_released": meta.get("released"),
        "rows": len(slim),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "columns": COLUMNS,
    }, indent=2) + "\n")
    print(f"wrote {len(slim)} hospitals ({meta.get('title')}, released {meta.get('released')}) to {OUT_CSV.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
