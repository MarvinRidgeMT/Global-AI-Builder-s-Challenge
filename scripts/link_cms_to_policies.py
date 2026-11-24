"""Link CMS hospitals (data/cms_hospitals.csv) to the cached policies they are covered by -> data/cms_policy_links.json.

Plain code, two rules, and every link records which one fired:

  named_in_policy  the facility's name (normalized: MED CTR -> medical center, ST -> saint, punctuation dropped) appears
                   word for word in that policy's PDF text, the facility is in one of the policy's states, and the name
                   has at least one distinctive word (so "University Medical Center" in Las Vegas can't match inside
                   "Banner University Medical Center").
  system_brand     the facility's CMS name starts with the system's brand (BRANDS below, written by hand) and it is in
                   one of the policy's states.

No fuzzy matching: on Nov 24 a fuzzy rule linked "Salem Regional Medical Center" to Adena and "Rogers Memorial" to
Fort HealthCare. Joint ventures whose coverage we couldn't check (e.g. Ochsner LSU Health) are left out of BRANDS.

    .venv/bin/python scripts/link_cms_to_policies.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import io

import httpx
import pdfplumber

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from backend import policies  # noqa: E402

CMS_CSV = REPO / "data" / "cms_hospitals.csv"
OUT = REPO / "data" / "cms_policy_links.json"
POLICY_DIR = REPO / "data" / "policies"

BRANDS: dict[str, str] = {
    "adena-health-system": r"^ADENA\b",
    "banner-health": r"^BANNER\b",
    "baptist-memorial-health-care-corporation": r"^BAPTIST MEMORIAL\b",
    "baycare-health-system": r"^BAYCARE\b",
    "boys-town-national-research-hospital": r"^BOYS TOWN\b",
    "children-s-hospital-colorado": r"^CHILDREN'S HOSPITAL COLORADO\b",
    "duke-university-health-system": r"^DUKE\b",
    "emory-healthcare": r"^EMORY\b",
    "fort-healthcare-inc": r"^FORT MEMORIAL HOSPITAL$",
    "los-angeles-county-department-of-health-services": r"^LAC/",
    "marshfield-clinic-health-system": r"^MARSHFIELD MEDICAL CENTER\b",
    "mercy-mercy-revenue-cycle": r"^MERCY HOSPITAL\b",
    "novant-health-north-carolina-hospitals-provider-based-clinic": r"^NOVANT HEALTH\b",
    "ochsner-health": r"^OCHSNER\b(?! LSU)",
    "uchealth": r"^UCHEALTH\b",
    "usa-health": r"^USA HEALTH\b",
    "washington-hospital-healthcare-system": r"^WASHINGTON HOSPITAL$",
}

_ABBREV = {"med": "medical", "ctr": "center", "cntr": "center", "hosp": "hospital", "st": "saint", "mem": "memorial",
           "reg": "regional", "regl": "regional", "univ": "university", "comm": "community", "hlth": "health",
           "hlthcare": "healthcare", "&": "and"}
_SUFFIX = {"inc", "llc", "the", "corp", "corporation", "co"}
GENERIC = {"university", "medical", "center", "hospital", "hospitals", "regional", "community", "memorial", "general",
           "health", "healthcare", "saint", "of", "and", "the", "childrens", "women", "womens", "campus", "north",
           "south", "east", "west", "county", "city", "behavioral", "rehabilitation", "specialty", "surgical", "heart",
           "system", "services", "clinic", "valley", "baptist", "mercy", "methodist", "presbyterian", "doctors"}


def norm(text: str) -> str:
    words = re.sub(r"[^a-z0-9& ]+", " ", text.lower().replace("'", "")).split()
    return " ".join(_ABBREV.get(w, w) for w in words)


def core(name: str) -> str:
    words = norm(name).split()
    while words and words[-1] in _SUFFIX:
        words.pop()
    return " ".join(words)


def distinctive(core_name: str) -> bool:
    return any(w not in GENERIC and not w.isdigit() for w in core_name.split())


def _pdf_bytes(source_url: str | None) -> bytes | None:
    """The policy PDF from data/policies/ (by its source URL in sources.csv), else downloaded into memory."""
    sources = {r["url"]: r["file"] for r in csv.DictReader((POLICY_DIR / "sources.csv").open())}
    file = sources.get(source_url or "")
    if file and (POLICY_DIR / file).exists():
        return (POLICY_DIR / file).read_bytes()
    if not source_url:
        return None
    try:
        resp = httpx.get(source_url, timeout=60, follow_redirects=True, headers={"User-Agent": "BillBack data refresh"})
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"  could not download {source_url}: {exc}")
        return None
    return resp.content if resp.content.startswith(b"%PDF") else None


def policy_text(source_url: str | None) -> str:
    data = _pdf_bytes(source_url)
    if not data:
        return ""
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return f" {norm(' '.join(p.extract_text() or '' for p in pdf.pages))} "


def main() -> int:
    rows = list(csv.DictReader(CMS_CSV.open()))
    links: dict[str, dict[str, str]] = {}
    summary = []
    for h in policies.load_index():
        states = {s for s in [h.get("state"), *h.get("states", [])] if s}
        text = policy_text(h.get("source_url"))
        brand = BRANDS.get(h["slug"])
        found = 0
        for r in rows:
            if states and r["state"] not in states:
                continue
            c = core(r["name"])
            evidence = None
            if text and distinctive(c) and f" {c} " in text:
                evidence = "named_in_policy"
            elif brand and re.search(brand, r["name"]):
                evidence = "system_brand"
            if evidence and r["ccn"] not in links:
                links[r["ccn"]] = {"slug": h["slug"], "evidence": evidence, "cms_name": r["name"], "city": r["city"],
                                   "state": r["state"]}
                found += 1
        summary.append((h["slug"], found, bool(text)))
    OUT.write_text(json.dumps({
        "rule": __doc__.split("Plain code,")[1].split("    .venv")[0].strip(),
        "links": dict(sorted(links.items())),
    }, indent=2) + "\n")
    for slug, n, has_text in summary:
        print(f"{n:3} {slug}{'' if has_text else '  (no policy PDF text)'}")
    print(f"wrote {len(links)} links for {sum(1 for _, n, _ in summary if n)} of {len(summary)} policies")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
