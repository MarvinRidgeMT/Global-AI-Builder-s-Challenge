#!/usr/bin/env python3
"""IRS Schedule H for many hospitals: find each one's filing conservatively and read its financial-assistance limits.

Builds on Codex's scripts/schedule_h_crosscheck.py (F4), which found 3 of 22. What changes, and why:

1. Candidates come from ProPublica searches on every name we know (the policy's name and aliases, and the CMS
   names of the facilities it covers), filtered to the hospital's state. Codex searched the system name only.
2. A candidate EIN is accepted only when ALL of these hold (plain code, recorded as `match_evidence`):
     - it isn't a foundation, auxiliary, trust, guild or fund (they never file Schedule H);
     - its legal name and a name we know share their distinctive words (backend/hospital_names.py), both ways round;
     - it is in the hospital's state;
     - its latest Form 990 (IRS e-file index) has a Schedule H;
     - that Schedule H lists the facility in Part V (name, or city + state), or for a system, at least one of the
       facilities its policy covers.
   Codex required a name ratio >= 0.9, which missed legal names like "Fort Healthcare Inc" for "Fort HealthCare" and
   systems whose filer name differs from the policy title. Nothing is guessed: no EIN is accepted on a name alone.
3. Limits are read from ProPublica's rendering of the e-filed XML (element ids keep the XML paths):
     - Part I line 3a/3b: the organization's free-care and discounted-care FPG checkboxes (alt text says which).
     - Part V line 13: per-facility "FPG family income limit" for free and discounted care.
   A facility's own Part V value wins; Part I is used only when Part V has no value for it.

Outputs:
  data/schedule_h.json     `records` (cached policies; Codex's badge reads these, same fields) and `facilities`
                           (CMS hospitals, by CCN, for the "estimate from the IRS filing" result).
  eval/results/schedule_h.json   counts: attempted, EIN matched, filing found, Schedule H found, limits parsed,
                                 agreement with cached policies.
Network responses are cached in cache/schedule_h/ (git-ignored); at most one request per second to each host.

    .venv/bin/python scripts/schedule_h_batch.py                       # the 22 cached policies
    .venv/bin/python scripts/schedule_h_batch.py --states WI,CO,MN     # + CMS non-profit hospitals in these states
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html as html_lib
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Optional
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.hospital_names import covers_distinctive, distinctive  # noqa: E402

CACHE = ROOT / "cache" / "schedule_h"
OUT = ROOT / "data" / "schedule_h.json"
RESULTS = ROOT / "eval" / "results" / "schedule_h.json"
CMS_CSV = ROOT / "data" / "cms_hospitals.csv"
LINKS = ROOT / "data" / "cms_policy_links.json"
POLICY_INDEX = ROOT / "cache" / "policies" / "index.json"
SEARCH = "https://projects.propublica.org/nonprofits/api/v2/search.json?q={q}&state%5Bid%5D={state}"
RENDERED = "https://projects.propublica.org/nonprofits/full_text/{object_id}/IRS990ScheduleH"
IRS_INDEX = "https://apps.irs.gov/pub/epostcard/990/xml/{year}/index_{year}.csv"
IRS_ZIP = "https://apps.irs.gov/pub/epostcard/990/xml/{year}/{batch}.zip"
YEARS = (2026, 2025, 2024)
USER_AGENT = "BillBack public-data research (Schedule H)"
MIN_INTERVAL_S = 1.0
NOT_A_HOSPITAL = re.compile(r"\b(AUXILIARY|AUXILLIARY|GUILD|TRUST|FUND|VOLUNTEERS?|ALUMNI|ENDOWMENT|"
                            r"PHYSICIANS?|PHYSICIAN GROUP|EMPLOYEES|INSURANCE|HEALTH PLAN|PAC)\b", re.I)
MAX_CANDIDATES = 4

# ---------------------------------------------------------------- parsing (pure, unit-tested)

_SPAN_RE = re.compile(r'<span[^>]*\bid="(/AppData/[^"]+)"[^>]*>([^<]*)</span>', re.I)
_INPUT_RE = re.compile(r"<input\b[^>]*>", re.I)
_ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
_PCT_RE = re.compile(r"(\d{2,3}(?:\.\d+)?)\s*%")


@dataclass
class Facility:
    num: str
    name: str
    city: str = ""
    state: str = ""
    zip: str = ""


@dataclass
class Group:
    """One Part V Section B block: a facility (or reporting group) and its line 13 limits."""

    index: int
    name: str
    free: Optional[int] = None
    discounted: Optional[int] = None


@dataclass
class ScheduleH:
    filer: str = ""
    part_i_free: Optional[int] = None
    part_i_discounted: Optional[int] = None
    facilities: list[Facility] = field(default_factory=list)
    groups: list[Group] = field(default_factory=list)


def _pct(text: str) -> Optional[int]:
    try:
        value = float(text.strip().replace("%", ""))
    except ValueError:
        return None
    return int(round(value)) if 0 < value <= 1000 else None


def parse_rendered(page: str) -> ScheduleH:
    """Read the fields BillBack needs from ProPublica's rendering of an IRS Schedule H (XML paths in element ids)."""
    sh = ScheduleH()
    spans = [(path, html_lib.unescape(text).strip()) for path, text in _SPAN_RE.findall(page)]
    facilities: dict[int, Facility] = {}
    groups: dict[int, Group] = {}
    for path, text in spans:
        if not text:
            continue
        if path.endswith("ReturnHeader[1]/Filer[1]/BusinessName[1]/BusinessNameLine1Txt[1]"):
            sh.filer = text
        m = re.search(r"HospitalFacilitiesGrp\[(\d+)\]/(.+)$", path)
        if m:
            fac = facilities.setdefault(int(m.group(1)), Facility(num=m.group(1), name=""))
            tail = m.group(2)
            if tail.startswith("BusinessName[1]/BusinessNameLine1Txt"):
                fac.name = text
            elif tail.endswith("CityNm[1]"):
                fac.city = text
            elif tail.endswith("StateAbbreviationCd[1]"):
                fac.state = text
            elif tail.endswith("ZIPCd[1]"):
                fac.zip = text[:5]
            continue
        m = re.search(r"HospitalFcltyPoliciesPrctcGrp\[(\d+)\]/(.+)$", path)
        if m:
            grp = groups.setdefault(int(m.group(1)), Group(index=int(m.group(1)), name=""))
            tail = m.group(2)
            if "HospitalFacilityName" in tail or tail.startswith("FacilityReportingGroupTxt"):
                grp.name = text
            elif "FPGFamilyIncmLmtFreeCarePct" in tail:
                grp.free = _pct(text)
            elif "FPGFamilyIncmLmtDscntCarePct" in tail:
                grp.discounted = _pct(text)
            continue
        tail = path.rsplit("IRS990ScheduleH[1]/", 1)[-1]
        if tail.startswith("FreeCareOtherPct"):
            sh.part_i_free = sh.part_i_free or _pct(text)
        elif tail.startswith("DiscountedCareOtherPct") or tail.startswith("DscntCareOtherPct"):
            sh.part_i_discounted = sh.part_i_discounted or _pct(text)
    for tag in _INPUT_RE.findall(page):
        attrs = dict(_ATTR_RE.findall(tag))
        if " checked" not in f" {tag}" and "checked" not in attrs:
            continue
        alt, ident = attrs.get("alt", ""), attrs.get("id", "")
        if "HospitalFcltyPoliciesPrctcGrp" in ident or "IRS990ScheduleH" not in ident:
            continue
        m = _PCT_RE.search(alt)
        if not m:
            continue
        value = int(float(m.group(1)))
        if re.search(r"free", alt, re.I):
            sh.part_i_free = sh.part_i_free or value
        elif re.search(r"discount", alt, re.I):
            sh.part_i_discounted = sh.part_i_discounted or value
    sh.facilities = [facilities[k] for k in sorted(facilities)]
    sh.groups = [groups[k] for k in sorted(groups)]
    return sh


def is_hospital_filer(name: str) -> bool:
    return not NOT_A_HOSPITAL.search(name or "")


def candidate_order(orgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop funds, trusts, guilds...; try "Foundation" names last. Some hospital operators are named Foundation
    (Ochsner Clinic Foundation); fundraising foundations are caught later because they file no Schedule H."""
    keep = [o for o in orgs if is_hospital_filer(o.get("name", ""))]
    return sorted(keep, key=lambda o: bool(re.search(r"\bFOUNDATION\b", o.get("name", ""), re.I)))


def names_agree(legal_name: str, known_names: list[str]) -> bool:
    """The legal name and some name we know share their distinctive words (either one covers the other)."""
    if not distinctive(legal_name):
        return False
    return any(covers_distinctive(legal_name, n) or covers_distinctive(n, legal_name) for n in known_names if n)


def listed_in_part_v(sh: ScheduleH, names: list[str], places: list[tuple[str, str]]) -> list[str]:
    """Part V facilities that are one of ours: by name (distinctive words), or by city + state."""
    found = []
    wanted_places = {(c.upper(), s.upper()) for c, s in places if c and s}
    for fac in sh.facilities:
        by_name = any(covers_distinctive(fac.name, n) and covers_distinctive(n, fac.name) for n in names if n)
        by_place = (fac.city.upper(), fac.state.upper()) in wanted_places
        if by_name or by_place:
            found.append(fac.name)
    return found


def listed_by_name(sh: ScheduleH, facility_name: str, state: str) -> Optional[str]:
    """The Part V facility that is this facility by name (same distinctive words) in the same state; city never counts."""
    for fac in sh.facilities:
        # Both ways round: the same distinctive words. "Fort Memorial Hospital" must not match "Fort Atkinson Surgery
        # Center" on "fort" alone.
        if fac.state.upper() == state.upper() and (covers_distinctive(fac.name, facility_name)
                                                   and covers_distinctive(facility_name, fac.name)):
            return fac.name
    return None


def limits_for(sh: ScheduleH, facility_names: list[str]) -> dict[str, Any]:
    """Free/discounted FPG limits for these facilities: their own Part V group, else one value all groups share,
    else Part I. Returns the values and where they came from."""
    own = [g for g in sh.groups if g.name and any(covers_distinctive(g.name, n) or covers_distinctive(n, g.name)
                                                     for n in facility_names)]
    for source, groups in (("part_v_facility", own), ("part_v_all_groups", sh.groups)):
        free = {g.free for g in groups if g.free is not None}
        disc = {g.discounted for g in groups if g.discounted is not None}
        if len(free) > 1 or len(disc) > 1:
            continue  # the groups disagree: not one value for this facility
        if free or disc:
            return {"free": next(iter(free), None), "discounted": next(iter(disc), None), "source": source}
    if sh.part_i_free or sh.part_i_discounted:
        return {"free": sh.part_i_free, "discounted": sh.part_i_discounted, "source": "part_i"}
    return {"free": None, "discounted": None, "source": None}


# ---------------------------------------------------------------- network (cached, polite)

_last_call: dict[str, float] = {}


def _get(url: str, *, binary: bool = False) -> Optional[bytes]:
    """GET with an on-disk cache (cache/schedule_h/http) and at most one request per second per host."""
    key = hashlib.sha256(url.encode()).hexdigest()[:32]
    path = CACHE / "http" / key
    if path.exists():
        data = path.read_bytes()
        return None if data == b"__404__" else data
    host = urllib.parse.urlparse(url).netloc
    wait = MIN_INTERVAL_S - (time.monotonic() - _last_call.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
    except HTTPError as exc:
        if exc.code == 404:
            path.write_bytes(b"__404__")
            return None
        raise
    path.write_bytes(data)
    return data


def latest_990s() -> dict[str, dict[str, str]]:
    """EIN -> newest Form 990 in the IRS e-file indexes (YEARS). Built once into cache/schedule_h/latest_990.json."""
    out_path = CACHE / "latest_990.json"
    if out_path.exists():
        return json.loads(out_path.read_text())
    best: dict[str, dict[str, str]] = {}
    for year in YEARS:
        url = IRS_INDEX.format(year=year)
        print(f"downloading IRS index {year} ...", file=sys.stderr, flush=True)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=600) as resp:
            reader = csv.DictReader(io.TextIOWrapper(resp, encoding="utf-8-sig", newline=""))
            for row in reader:
                if row.get("RETURN_TYPE") != "990" or not row.get("OBJECT_ID"):
                    continue
                ein = str(row.get("EIN") or "").zfill(9)
                key = (row.get("TAX_PERIOD") or "", row.get("SUB_DATE") or "")
                cur = best.get(ein)
                if cur is None or key > (cur["tax_period"], cur["sub_date"]):
                    best[ein] = {"tax_period": key[0], "sub_date": key[1], "object_id": row["OBJECT_ID"],
                                 "batch": row.get("XML_BATCH_ID") or "", "index_year": str(year), "index_url": url}
    CACHE.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(best))
    return best


def search_orgs(name: str, state: str) -> list[dict[str, Any]]:
    url = SEARCH.format(q=urllib.parse.quote(name), state=state)
    data = _get(url)
    if not data:
        return []
    return [{**o, "_search_url": url} for o in (json.loads(data).get("organizations") or [])]


def rendered_schedule_h(object_id: str) -> Optional[str]:
    data = _get(RENDERED.format(object_id=object_id))
    if not data or b"IRS990ScheduleH" not in data:
        return None
    return data.decode("utf-8", errors="replace")


# ---------------------------------------------------------------- matching one target

@dataclass
class Target:
    key: str  # policy slug or CMS CCN
    kind: str  # "policy" | "facility"
    names: list[str]
    states: list[str]
    places: list[tuple[str, str]]  # (city, state) of the facilities
    facility_names: list[str]
    policy_free: Optional[int] = None
    policy_discounted: Optional[int] = None


def resolve(t: Target, filings: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Find the target's Schedule H filer by the rules in the module docstring. Returns a record with evidence,
    or {"status": ...} saying how far it got."""
    seen: dict[str, dict[str, Any]] = {}
    for state in t.states:
        for name in t.names[:6]:
            for org in search_orgs(name, state):
                ein = str(org.get("ein") or "").zfill(9)
                if re.fullmatch(r"\d{9}", ein) and ein not in seen:
                    seen[ein] = org
    candidates = [o for o in candidate_order(list(seen.values()))
                  if str(o.get("state", "")).upper() in t.states and names_agree(o.get("name", ""), t.names)]
    if not candidates:
        return {"status": "no_ein_candidate", "searched": len(seen)}
    furthest = "no_filing"
    for org in candidates[:MAX_CANDIDATES]:
        ein = str(org["ein"]).zfill(9)
        filing = filings.get(ein)
        if not filing:
            continue
        furthest = "no_schedule_h" if furthest == "no_filing" else furthest
        page = rendered_schedule_h(filing["object_id"])
        if page is None:
            continue
        sh = parse_rendered(page)
        listed = listed_in_part_v(sh, t.facility_names or t.names, t.places)
        if not listed:
            furthest = "schedule_h_not_listing_facility"
            continue
        limits = limits_for(sh, t.facility_names or t.names)
        return {
            "status": "matched",
            "ein": ein,
            "matched_name": org.get("name"),
            "matched_city": org.get("city"),
            "matched_state": org.get("state"),
            "filer_name": sh.filer,
            "tax_period": filing["tax_period"],
            "object_id": filing["object_id"],
            "filing_url": IRS_ZIP.format(year=filing["index_year"], batch=filing["batch"]) if filing["batch"] else None,
            "xml_path": f"{filing['object_id']}_public.xml",
            "rendered_schedule_h_url": RENDERED.format(object_id=filing["object_id"]),
            "irs_index_url": filing["index_url"],
            "search_url": org.get("_search_url"),
            "value_source": "propublica_rendered_schedule_h",
            "free_care_fpl_percent": limits["free"],
            "discounted_care_fpl_percent": limits["discounted"],
            "limits_source": limits["source"],
            "part_i": {"free": sh.part_i_free, "discounted": sh.part_i_discounted},
            "match_evidence": {
                "not_a_foundation_or_fund": True,
                "names_share_distinctive_words": True,
                "same_state": True,
                "latest_990_has_schedule_h": True,
                "part_v_lists": listed[:10],
                "part_v_facilities": len(sh.facilities),
            },
        }
    return {"status": furthest, "candidates": [c.get("name") for c in candidates[:MAX_CANDIDATES]]}


# ---------------------------------------------------------------- targets

def policy_targets() -> list[Target]:
    hospitals = json.loads(POLICY_INDEX.read_text())["hospitals"]
    links = json.loads(LINKS.read_text())["links"] if LINKS.exists() else {}
    out = []
    for h in hospitals:
        linked = [v for v in links.values() if v["slug"] == h["slug"]]
        rules = json.loads((POLICY_INDEX.parent / h["file"]).read_text())
        free = (rules.get("free_care") or {}).get("fpl_max_percent")
        disc = (rules.get("discount") or {}).get("fpl_max_percent")
        states = sorted({s for s in [h.get("state"), *h.get("states", []), *[v["state"] for v in linked]] if s})
        names = [h["hospital_name"], *h.get("aliases", []), *[v["cms_name"] for v in linked]]
        out.append(Target(key=h["slug"], kind="policy", names=list(dict.fromkeys(names)), states=states,
                          places=[(v["city"], v["state"]) for v in linked] + ([(h["city"], h["state"])] if h.get("city") and h.get("state") else []),
                          facility_names=[v["cms_name"] for v in linked],
                          policy_free=round(free) if isinstance(free, (int, float)) else None,
                          policy_discounted=round(disc) if isinstance(disc, (int, float)) else None))
    return out


def facility_targets(states: list[str]) -> list[Target]:
    links = json.loads(LINKS.read_text())["links"] if LINKS.exists() else {}
    out = []
    with CMS_CSV.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["state"] in states and r["ownership"].startswith("Voluntary non-profit") and r["ccn"] not in links:
                out.append(Target(key=r["ccn"], kind="facility", names=[r["name"]], states=[r["state"]],
                                  places=[(r["city"], r["state"])], facility_names=[r["name"]]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--states", default="", help="also run CMS non-profit hospitals in these states (comma list)")
    ap.add_argument("--limit", type=int, default=0, help="at most this many facility targets (0 = all)")
    args = ap.parse_args()
    states = [s.strip().upper() for s in args.states.split(",") if s.strip()]
    filings = latest_990s()
    previous = json.loads(OUT.read_text()) if OUT.exists() else {}
    targets = policy_targets() + facility_targets(states)[: args.limit or None]
    records, facilities, outcomes = [], [], []
    for i, t in enumerate(targets, 1):
        try:
            res = resolve(t, filings)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            res = {"status": "network_error", "error": f"{type(exc).__name__}: {exc}"}
        outcomes.append({"key": t.key, "kind": t.kind, "state": t.states[0] if t.states else None, **{
            k: res.get(k) for k in ("status", "ein", "free_care_fpl_percent", "discounted_care_fpl_percent", "limits_source")}})
        print(f"[{i}/{len(targets)}] {t.kind:8} {t.key[:40]:40} {res['status']}", file=sys.stderr, flush=True)
        if res["status"] != "matched":
            continue
        if t.kind == "policy":
            comparable = [(res["free_care_fpl_percent"], t.policy_free), (res["discounted_care_fpl_percent"], t.policy_discounted)]
            comparable = [(a, b) for a, b in comparable if a is not None and b is not None]
            status = ("agree" if all(a == b for a, b in comparable) else "conflict") if comparable else "no_comparable_value"
            records.append({"hospital_slug": t.key, "hospital_name": t.names[0], **res, "status": status,
                            "policy_free_care_fpl_percent": t.policy_free,
                            "policy_discounted_care_fpl_percent": t.policy_discounted,
                            "retrieved_date": date.today().isoformat()})
        else:
            facilities.append({"ccn": t.key, "hospital_name": t.names[0], "state": t.states[0], **res,
                               "estimate_ready": res["free_care_fpl_percent"] is not None,
                               "retrieved_date": date.today().isoformat()})
    facilities += system_pass([t for t, o in zip(targets, outcomes) if t.kind == "facility" and o["status"] != "matched"],
                              records + facilities, outcomes)
    payload = {
        "schema_version": 2,
        "generated_date": date.today().isoformat(),
        "method": "scripts/schedule_h_batch.py (see its docstring for the matching rule)",
        "sources": {**(previous.get("sources") or {}), "cms_hospitals": "data/cms_hospitals.meta.json"},
        # The badge shows these (cached policies). Only filings that list the facility and have a comparable value.
        "records": [r for r in records if r["status"] in ("agree", "conflict")],
        "policy_filings_without_comparable_value": [r for r in records if r["status"] == "no_comparable_value"],
        "facilities": facilities,
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    summary = summarize(outcomes, payload)
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps({"generated_at": date.today().isoformat(), "states": states, "summary": summary,
                                   "outcomes": outcomes}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


def system_pass(unmatched: list[Target], matched: list[dict[str, Any]], outcomes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Facilities with no filer of their own name: accept a system filer we already matched in the same state when its
    Schedule H Part V lists the facility by name. No new requests (pages are in the cache)."""
    pages = {}
    for rec in matched:
        page = rendered_schedule_h(rec["object_id"])
        if page:
            pages[rec["ein"]] = (rec, parse_rendered(page))
    found = []
    by_key = {o["key"]: o for o in outcomes}
    for t in unmatched:
        hits = [(rec, sh, name) for rec, sh in pages.values()
                if (name := listed_by_name(sh, t.names[0], t.states[0]))]
        if len({rec["ein"] for rec, _, _ in hits}) != 1:
            continue  # none, or two different filers list it: don't pick
        rec, sh, listed = hits[0]
        limits = limits_for(sh, [t.names[0]])
        base = {k: rec[k] for k in ("ein", "matched_name", "matched_city", "matched_state", "filer_name", "tax_period",
                                    "object_id", "filing_url", "xml_path", "rendered_schedule_h_url", "irs_index_url",
                                    "value_source", "part_i")}
        found.append({"ccn": t.key, "hospital_name": t.names[0], "state": t.states[0], **base, "status": "matched",
                      "free_care_fpl_percent": limits["free"], "discounted_care_fpl_percent": limits["discounted"],
                      "limits_source": limits["source"],
                      "match_evidence": {"system_filer_part_v_lists_facility_by_name": listed,
                                         "same_state": True, "latest_990_has_schedule_h": True},
                      "estimate_ready": limits["free"] is not None, "retrieved_date": date.today().isoformat()})
        by_key[t.key].update(status="matched_via_system_filer", ein=rec["ein"],
                             free_care_fpl_percent=limits["free"], discounted_care_fpl_percent=limits["discounted"],
                             limits_source=limits["source"])
    return found


def summarize(outcomes: list[dict[str, Any]], payload: dict[str, Any]) -> dict[str, Any]:
    def count(kind: str) -> dict[str, int]:
        rows = [o for o in outcomes if o["kind"] == kind]
        by = {s: sum(1 for o in rows if o["status"] == s) for s in {o["status"] for o in rows}}
        reached_filing = sum(by.get(s, 0) for s in ("no_schedule_h", "schedule_h_not_listing_facility", "matched"))
        matched = ("matched", "matched_via_system_filer")
        return {"attempted": len(rows), "ein_candidate_found": len(rows) - by.get("no_ein_candidate", 0)
                - by.get("network_error", 0), "filing_found": reached_filing,
                "matched_own_filer": by.get("matched", 0),
                "matched_via_system_filer": by.get("matched_via_system_filer", 0),
                "limits_parsed": sum(1 for o in rows if o["status"] in matched and o.get("free_care_fpl_percent")),
                "by_status": by}
    recs = payload["records"]
    return {"policies": {**count("policy"), "agree": sum(r["status"] == "agree" for r in recs),
                         "conflict": sum(r["status"] == "conflict" for r in recs)},
            "facilities": {**count("facility"), "estimate_ready": sum(f["estimate_ready"] for f in payload["facilities"])}}


if __name__ == "__main__":
    raise SystemExit(main())
