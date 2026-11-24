"""Shared Schedule H (Form 990) XML parsing, used by scripts/schedule_h_crosscheck.py and scripts/irs/parse_schedule_h.py.

Public IRS filings only. Element names are the ones in accepted e-filed returns (2021v4.0 … 2025v4.x); the XSD packages
themselves are only distributed through IRS e-Services (see data/irs/schedule_h_facilities.meta.json).

Rules that never change:
* zero and implausible percentages (0, > 1000) are ignored, never guessed;
* free text ("other" criteria) is stored as text and never turned into a number;
* a Section B group is linked to Section A facilities only by an explicit line number, a reporting-group letter, an
  exact normalized name, or because it is the only Section B group; anything else stays unlinked.
"""

from __future__ import annotations

import re
from typing import Any, Optional
from xml.etree import ElementTree as ET

PARSER_VERSION = "1"
FREE_PCT = "FPGFamilyIncmLmtFreeCarePct"
DSCNT_PCT = "FPGFamilyIncmLmtDscntCarePct"
FPG_USED = "FPGFamilyIncmLmtFreeDscntInd"
FAP_URL = "FAPAvailableOnWebsiteURLTxt"
FAP_APP_URL = "FAPAppAvailableOnWebsiteURLTxt"
FAP_SUMMARY_URL = "FAPSummaryOnWebsiteURLTxt"
SECTION_A = "HospitalFacilitiesGrp"
SECTION_B = "HospitalFcltyPoliciesPrctcGrp"
ELEMENTS_USED = (
    "IRS990ScheduleH", SECTION_A, "FacilityNum", "BusinessName", "BusinessNameLine1Txt", "BusinessNameLine2Txt",
    "USAddress", "AddressLine1Txt", "CityNm", "StateAbbreviationCd", "ZIPCd", "WebsiteAddressTxt",
    "FacilityReportingGroupCd", SECTION_B, "HospitalFacilityName", FPG_USED, FREE_PCT, DSCNT_PCT,
    "FAPAvailableOnWebsiteInd", FAP_URL, FAP_APP_URL, FAP_SUMMARY_URL, "FPGReferenceFreeCareInd",
    "FreeCareOthPercentageGrp", "FreeCareOtherPct", "FPGReferenceDiscountedCareInd", "DiscountedCareOthPercentageGrp",
    "DiscountedCareOtherPct", "FinancialAssistanceAtCostTyp", "TotalExpensePct", "SupplementalInformationDetail",
    "FormAndLineReferenceDesc", "ExplanationTxt", "ReturnHeader", "TaxPeriodEndDt", "TaxYr", "Filer", "EIN",
    "BusinessNameLine1Txt",
)


class UnsafeXMLError(ValueError):
    """The document declares a DTD or entities; IRS e-file XML never does, so it is refused rather than parsed."""


def safe_fromstring(xml: bytes) -> ET.Element:
    """stdlib ElementTree with DTDs refused up front (no entity expansion, no external entities, no new dependency)."""
    data = xml if isinstance(xml, bytes) else xml.encode("utf-8")
    if b"<!DOCTYPE" in data[:4096].upper() or b"<!ENTITY" in data.upper():
        raise UnsafeXMLError("XML with a DTD or entity declarations is not accepted")
    return ET.fromstring(xml)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def truthy(value: str) -> bool:
    return value.strip().casefold() in {"1", "true", "x", "yes"}


def number(value: str) -> Optional[int]:
    """A plausible FPG percent, or None. 0 and > 1000 are not percents a policy uses."""
    try:
        parsed = float(value.strip().replace("%", ""))
    except ValueError:
        return None
    if parsed == 0 or parsed > 1000:
        return None
    return int(round(parsed))


def extract_thresholds(xml: bytes) -> dict:
    """Every Schedule H FPG free/discount value anywhere in the return (Part I and Part V), across schema variants."""
    root = safe_fromstring(xml)
    free: list[dict] = []
    discounted: list[dict] = []

    def walk(node: ET.Element, parents: tuple[str, ...] = ()) -> None:
        tag = local(node.tag)
        path = "/".join((*parents, tag))
        compact = re.sub(r"[^a-z0-9]", "", tag.casefold())
        text = (node.text or "").strip()
        destination = free if "freecare" in compact else discounted if ("discount" in compact or "dscnt" in compact) else None
        if destination is not None and ("fpg" in compact or "poverty" in compact):
            value = number(text)
            if value is None and truthy(text):
                match = re.search(r"pct(100|150|200|250|300|350|400)", compact)
                value = int(match.group(1)) if match else None
            if value is not None:
                destination.append({"percent": value, "xml_path": path, "verbatim": text})
        for child in node:
            walk(child, (*parents, tag))

    walk(root)

    def unique(values: list[dict]) -> list[dict]:
        seen: set[tuple[int, str]] = set()
        result = []
        for item in values:
            key = (item["percent"], item["xml_path"])
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result

    return {"free_care": unique(free), "discounted_care": unique(discounted)}


# ---------- facility-level parsing (Part V) ----------

def _child(node: ET.Element, name: str) -> Optional[ET.Element]:
    return next((c for c in node if local(c.tag) == name), None)


def _text(node: Optional[ET.Element], name: str) -> Optional[str]:
    if node is None:
        return None
    found = _child(node, name)
    if found is None or found.text is None:
        return None
    return found.text.strip() or None


def _deep(node: Optional[ET.Element], name: str) -> Optional[str]:
    if node is None:
        return None
    for el in node.iter():
        if local(el.tag) == name and el.text and el.text.strip():
            return el.text.strip()
    return None


def _business_name(node: Optional[ET.Element]) -> Optional[str]:
    if node is None:
        return None
    parts = [_deep(node, "BusinessNameLine1Txt"), _deep(node, "BusinessNameLine2Txt")]
    joined = " ".join(p for p in parts if p)
    return joined or None


def norm_name(value: Optional[str]) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (value or "").casefold()))


def _percent_field(group: ET.Element, name: str) -> dict[str, Any]:
    raw = _text(group, name)
    if raw is None:
        return {"percent": None, "raw": None, "status": "missing"}
    value = number(raw)
    if value is not None:
        return {"percent": value, "raw": raw, "status": "ok"}
    try:
        float(raw)
        return {"percent": None, "raw": raw, "status": "implausible"}
    except ValueError:
        return {"percent": None, "raw": raw, "status": "text"}  # stored as text, never converted


def _urls(group: ET.Element) -> dict[str, Optional[str]]:
    return {"fap": _text(group, FAP_URL), "fap_application": _text(group, FAP_APP_URL),
            "fap_summary": _text(group, FAP_SUMMARY_URL)}


def section_a(schedule: ET.Element) -> list[dict[str, Any]]:
    out = []
    for order, group in enumerate((g for g in schedule if local(g.tag) == SECTION_A), start=1):
        address = _child(group, "USAddress")
        zip_code = _text(address, "ZIPCd") if address is not None else None
        out.append({
            "order": order,
            "line_number": _text(group, "FacilityNum"),
            "reporting_group": _text(group, "FacilityReportingGroupCd"),
            "name": _business_name(_child(group, "BusinessName")),
            "street": _text(address, "AddressLine1Txt") if address is not None else None,
            "city": _text(address, "CityNm") if address is not None else None,
            "state": _text(address, "StateAbbreviationCd") if address is not None else None,
            "zip5": (zip_code or "")[:5] or None,
            "website": _text(group, "WebsiteAddressTxt"),
            "foreign_or_missing_address": address is None,
        })
    return out


def section_b(schedule: ET.Element) -> list[dict[str, Any]]:
    out = []
    for order, group in enumerate((g for g in schedule if local(g.tag) == SECTION_B), start=1):
        fpg_used_raw = _text(group, FPG_USED)
        out.append({
            "order": order,
            "line_number": _text(group, "FacilityNum"),
            "name": _business_name(_child(group, "HospitalFacilityName")) or _text(group, "HospitalFacilityName"),
            "fpg_used": truthy(fpg_used_raw) if fpg_used_raw is not None else None,
            "free_care": _percent_field(group, FREE_PCT),
            "discounted_care": _percent_field(group, DSCNT_PCT),
            "fap_urls": _urls(group),
        })
    return out


def _group_letter(name: Optional[str]) -> Optional[str]:
    match = re.fullmatch(r"(?:facility\s+reporting\s+group\s+|reporting\s+group\s+|group\s+)?([a-z])", (name or "").strip(), re.I)
    return match.group(1).upper() if match else None


def link_sections(facilities: list[dict[str, Any]], groups: list[dict[str, Any]]) -> dict[int, tuple[int, str]]:
    """facility order -> (Section B order, how it was linked). Conservative: no fuzzy names, no guesses."""
    links: dict[int, tuple[int, str]] = {}
    by_line = {f["line_number"]: f for f in facilities if f["line_number"]}
    claimed_groups: dict[str, list[int]] = {}
    for g in groups:
        target = by_line.get(g["line_number"]) if g["line_number"] else None
        if target and target["reporting_group"]:
            claimed_groups.setdefault(target["reporting_group"], []).append(g["order"])
    for g in groups:
        if g["line_number"] and g["line_number"] in by_line:
            target = by_line[g["line_number"]]
            links.setdefault(target["order"], (g["order"], "line_number"))
            code = target["reporting_group"]
            if code and claimed_groups.get(code) == [g["order"]]:
                for f in facilities:
                    if f["reporting_group"] == code:
                        links.setdefault(f["order"], (g["order"], "reporting_group"))
            continue
        letter = _group_letter(g["name"])
        if letter:
            for f in facilities:
                if f["reporting_group"] == letter:
                    links.setdefault(f["order"], (g["order"], "reporting_group_letter"))
            continue
        if g["name"]:
            exact = [f for f in facilities if norm_name(f["name"]) == norm_name(g["name"])]
            if len(exact) == 1:
                links.setdefault(exact[0]["order"], (g["order"], "exact_name"))
    if len(groups) == 1 and not groups[0]["line_number"] and not groups[0]["name"]:
        for f in facilities:
            links.setdefault(f["order"], (groups[0]["order"], "single_section_b"))
    return links


def part_i(schedule: ET.Element) -> dict[str, Any]:
    """Org-level Part I lines 3a/3b (FPG for free / discounted care) and line 7a (financial assistance at cost, % of
    total expenses, as reported by the hospital)."""
    free = [v for v in extract_thresholds(ET.tostring(schedule))["free_care"] if "HospitalFcltyPoliciesPrctcGrp" not in v["xml_path"]]
    dscnt = [v for v in extract_thresholds(ET.tostring(schedule))["discounted_care"]
             if "HospitalFcltyPoliciesPrctcGrp" not in v["xml_path"]]
    fa_cost = _child(schedule, "FinancialAssistanceAtCostTyp")
    pct = _text(fa_cost, "TotalExpensePct") if fa_cost is not None else None
    try:
        fa_pct = float(pct) if pct is not None else None
    except ValueError:
        fa_pct = None
    return {
        "free_care_percents": sorted({v["percent"] for v in free}),
        "discounted_care_percents": sorted({v["percent"] for v in dscnt}),
        "financial_assistance_at_cost_pct_of_expenses": fa_pct,
    }


def line13_text(schedule: ET.Element) -> list[dict[str, str]]:
    """Part VI notes that explain Part V line 13 (eligibility criteria), kept verbatim (trimmed)."""
    notes = []
    for detail in (e for e in schedule.iter() if local(e.tag) == "SupplementalInformationDetail"):
        ref = _text(detail, "FormAndLineReferenceDesc") or ""
        if re.search(r"part\s*v\b", ref, re.I) and re.search(r"\b13\b|13[a-h]\b", ref, re.I):
            notes.append({"reference": ref[:200], "text": (_text(detail, "ExplanationTxt") or "")[:1500]})
    return notes


def parse_return(xml: bytes) -> Optional[dict[str, Any]]:
    """One return -> org fields + one row per Section A facility with its linked Section B values. None if the return
    has no Schedule H element (e.g. only `referenceDocumentName="IRS990ScheduleH"` on a 'No' answer)."""
    root = safe_fromstring(xml)
    schedule = next((e for e in root.iter() if local(e.tag) == "IRS990ScheduleH"), None)
    if schedule is None:
        return None
    header = next((e for e in root.iter() if local(e.tag) == "ReturnHeader"), None)
    filer = _child(header, "Filer") if header is not None else None
    facilities = section_a(schedule)
    groups = section_b(schedule)
    links = link_sections(facilities, groups)
    by_order = {g["order"]: g for g in groups}
    notes = line13_text(schedule)
    rows = []
    for f in facilities:
        linked = links.get(f["order"])
        g = by_order.get(linked[0]) if linked else None
        rows.append({**f, "section_b_order": g["order"] if g else None, "section_b_link": linked[1] if linked else None,
                     "fpg_used": g["fpg_used"] if g else None,
                     "free_care": g["free_care"] if g else None, "discounted_care": g["discounted_care"] if g else None,
                     "fap_urls": g["fap_urls"] if g else None})
    return {
        "return_version": root.get("returnVersion"),
        "ein": _deep(filer, "EIN"),
        "org_name": _business_name(_child(filer, "BusinessName")) if filer is not None else None,
        "tax_year": _deep(header, "TaxYr"),
        "tax_period_end": _deep(header, "TaxPeriodEndDt"),
        "part_i": part_i(schedule),
        "line13_notes": notes,
        "section_b_groups": len(groups),
        "unlinked_section_b_groups": sorted({g["order"] for g in groups} - {v[0] for v in links.values()}),
        "facilities": rows,
    }
