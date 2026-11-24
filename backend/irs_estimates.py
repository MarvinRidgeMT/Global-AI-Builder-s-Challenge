"""Read-only lookup: what a hospital reported to the IRS (Form 990 Schedule H) about its financial-assistance limits.

Data: data/irs/schedule_h_facilities.json.gz + data/irs/irs_cms_links.json (built by scripts/irs/). Loaded once,
cached, no network at request time. Public filings only; nothing about any patient.

Rules for anyone wiring this into the product (week-2, "3b"):
* A read policy always wins. Show this only when no policy has been read for the hospital.
* Always label it: "Estimate from <org_name>'s <tax_year> IRS filing" and link `filing_view_url` / `filing_url`.
* `other_text` set and no number -> say "see the filing", never a number.
* `value_level == "organization"` means the facility's own line was blank and the organization-wide Part I answer is
  shown instead; say so.
"""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "irs"
DATASET = DATA_DIR / "schedule_h_facilities.json.gz"
LINKS = DATA_DIR / "irs_cms_links.json"


@lru_cache(maxsize=1)
def _data() -> tuple[dict[str, Any], dict[tuple[str, int], dict[str, Any]], dict[str, Any]]:
    dataset = json.loads(gzip.decompress(DATASET.read_bytes()))
    facilities = {(f["object_id"], int(f["facility_index"])): f for f in dataset["facilities"]}
    links = json.loads(LINKS.read_text(encoding="utf-8")).get("links") or {}
    return dataset["orgs"], facilities, links


def _single(values: list[int]) -> Optional[int]:
    return values[0] if len(values) == 1 else None


def _value(facility: dict[str, Any], org: dict[str, Any], kind: str) -> tuple[Optional[int], str]:
    status = facility.get(f"{kind}_status")
    if status == "ok":
        return facility.get(f"{kind}_fpl_percent"), "facility"
    if status == "text":
        return None, "facility"  # text is never turned into a number
    part_i = org.get("part_i") or {}
    key = "free_care_percents" if kind == "free_care" else "discounted_care_percents"
    org_value = _single(list(part_i.get(key) or []))
    return (org_value, "organization") if org_value is not None else (None, "none")


def estimate_for_cms(cms_id: str) -> Optional[dict[str, Any]]:
    """The IRS-filing estimate for a CMS hospital (CCN), or None when no conservative link exists."""
    orgs, facilities, links = _data()
    link = links.get(str(cms_id).strip().upper()) or links.get(str(cms_id).strip())
    if not link:
        return None
    facility = facilities.get((link["object_id"], int(link["facility_index"])))
    org = orgs.get(link["object_id"])
    if facility is None or org is None:
        return None
    free, free_level = _value(facility, org, "free_care")
    discount, discount_level = _value(facility, org, "discounted_care")
    levels = {lvl for lvl, v in ((free_level, free), (discount_level, discount)) if v is not None}
    return {
        "free_care_fpl_percent": free,
        "discounted_care_fpl_percent": discount,
        "other_text": facility.get("other_text"),
        "value_level": ("none" if not levels else "organization" if levels == {"organization"}
                        else "mixed" if len(levels) > 1 else "facility"),
        # Per number: "facility" (the hospital's own Part V line) or "organization" (Part I, the whole org).
        "free_care_level": free_level if free is not None else None,
        "discounted_care_level": discount_level if discount is not None else None,
        "tax_year": org.get("tax_year"),
        "ein": org.get("ein"),
        "org_name": org.get("org_name"),
        "facility_name": facility.get("facility_name"),
        "object_id": link["object_id"],
        "filing_url": org.get("source_zip"),
        "filing_member": org.get("member"),
        "filing_view_url": org.get("filing_view_url"),
        "fap_url": facility.get("fap_url"),
        "match_type": link["match_type"],
        "label": "estimate",
    }
