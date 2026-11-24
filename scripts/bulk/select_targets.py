#!/usr/bin/env python3
"""G2 step 1: pick the policies to bulk-read, deterministically, with the reason for each. Writes
data/bulk_policies/targets.csv.

(a) every Schedule H facility in CA, DE, IL, MD, NC, OR (the six presumptive-eligibility states session 5 uses) whose
    filing lists a policy (FAP) website that is an actual URL;
(b) then the systems (EINs) with the most CMS hospitals linked in data/irs/irs_cms_links.json;
(c) B's new policy URLs: none in the repo on 2026-11-24 (checked docs/SESSIONS.md, NOTES_FOR_TEAM.md); add them to
    B_URLS when they arrive.
Deduped by URL and by EIN (a system usually shares one policy), skipping hospitals whose policy is already cached.
Capped at 200.
"""

from __future__ import annotations

import collections
import csv
import gzip
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "bulk_policies" / "targets.csv"
SIX_STATES = ("CA", "DE", "IL", "MD", "NC", "OR")
CAP = 200
B_URLS: list[tuple[str, str]] = []  # (url, hospital name) from B, when provided
_URLISH = re.compile(r"^(https?://|www\.)|^[a-z0-9.-]+\.(org|com|edu|net|gov|us|health)(/|$)", re.I)


def normalize_url(raw: str | None) -> str | None:
    """IRS filers type URLs by hand ('WWW.X.ORG/FAP'). Keep only things that are URLs; add https:// if missing."""
    text = (raw or "").strip().strip(".,;")
    if not text or " " in text or not _URLISH.search(text):
        return None
    if not re.match(r"^https?://", text, re.I):
        text = "https://" + text
    parsed = urlparse(text)
    if not parsed.netloc or "." not in parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{parsed.path or '/'}{('?' + parsed.query) if parsed.query else ''}"


def _cached_hosts() -> set[str]:
    index = json.loads((ROOT / "cache" / "policies" / "index.json").read_text())["hospitals"]
    return {urlparse(h["source_url"]).netloc.lower().removeprefix("www.") for h in index if h.get("source_url")}


def main() -> int:
    dataset = json.loads(gzip.decompress((ROOT / "data" / "irs" / "schedule_h_facilities.json.gz").read_bytes()))
    links = json.loads((ROOT / "data" / "irs" / "irs_cms_links.json").read_text())["links"]
    orgs = dataset["orgs"]
    cms_by_facility: dict[tuple[str, int], list[str]] = collections.defaultdict(list)
    for ccn, link in links.items():
        cms_by_facility[(link["object_id"], int(link["facility_index"]))].append(ccn)
    linked_per_ein = collections.Counter(link_ein for link_ein in (orgs[l["object_id"]]["ein"] for l in links.values()))
    cached = _cached_hosts()
    seen_urls: set[str] = set()
    seen_eins: set[str] = set()
    rows: list[dict[str, str]] = []

    def add(f: dict, url: str, reason: str) -> None:
        ein = f["ein"]
        host = urlparse(url).netloc.removeprefix("www.")
        if url in seen_urls or ein in seen_eins or host in cached or len(rows) >= CAP:
            return
        seen_urls.add(url)
        seen_eins.add(ein)
        same_ein = [g for g in dataset["facilities"] if g["ein"] == ein and g["object_id"] == f["object_id"]]
        cms_ids = sorted({c for g in same_ein for c in cms_by_facility.get((g["object_id"], g["facility_index"]), [])})
        rows.append({"rank": str(len(rows) + 1), "reason": reason, "url": url, "raw_fap_url": f["fap_url"], "ein": ein,
                     "org_name": orgs[f["object_id"]]["org_name"], "facility_name": f["facility_name"], "state": f["state"],
                     "object_id": f["object_id"], "facility_indexes": " ".join(str(g["facility_index"]) for g in same_ein),
                     "cms_ids": " ".join(cms_ids), "tax_year": orgs[f["object_id"]]["tax_year"]})

    facilities = sorted(dataset["facilities"], key=lambda f: (f["state"] or "", f["ein"], f["facility_index"]))
    for f in facilities:
        url = normalize_url(f["fap_url"])
        if url and f["state"] in SIX_STATES:
            add(f, url, f"a: presumptive-eligibility state {f['state']}")
    for ein, n in sorted(linked_per_ein.items(), key=lambda kv: (-kv[1], kv[0])):
        for f in facilities:
            url = normalize_url(f["fap_url"])
            if f["ein"] == ein and url:
                add(f, url, f"b: system with {n} linked CMS hospitals")
                break
    for url, name in B_URLS:
        rows.append({"rank": str(len(rows) + 1), "reason": "c: B's URL", "url": url, "org_name": name})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} targets: " + str(collections.Counter(r["reason"][0] for r in rows)))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
