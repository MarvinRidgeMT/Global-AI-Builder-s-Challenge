"""Every hospital registered with Medicare (CMS Hospital General Information), for search and bill matching.

data/cms_hospitals.csv comes from scripts/update_cms_hospitals.py (source, release date and row count in
data/cms_hospitals.meta.json). data/cms_policy_links.json says which facilities a cached policy covers, and why
(scripts/link_cms_to_policies.py). Public reference data only.

Each facility gets one honest status:
  policy  a cached policy we read covers it (slug set)
  estimate  no policy read, but the hospital reported its limits to the IRS (Schedule H; backend/irs_estimates.py)
  none    no policy read yet: the "not listed" path (CMS phone, what to ask for, live mode, Dollar For)
A read policy always wins over an estimate.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from rapidfuzz import fuzz

from backend.hospital_names import covers_distinctive

REPO = Path(__file__).resolve().parents[1]
CMS_CSV = REPO / "data" / "cms_hospitals.csv"
LINKS_JSON = REPO / "data" / "cms_policy_links.json"

SEARCH_LIMIT = 8
WORD_MATCH_MIN = 80  # a query word matches a name word at this fuzz.ratio, or as a prefix of 3+ letters
MATCH_MIN = 88  # bill name vs facility name (normalized, token_set_ratio + bonuses), out of 100
MATCH_LEAD = 4  # the winner must beat the runner-up by this much, or the bill is ambiguous
CITY_BONUS = 6
ZIP_BONUS = 4

_STATE_ZIP_RE = re.compile(r"\b([A-Z]{2})\s+(\d{5})(?:-\d{4})?\b")
_ABBREV = {"med": "medical", "ctr": "center", "cntr": "center", "hosp": "hospital", "st": "saint", "mem": "memorial",
           "reg": "regional", "regl": "regional", "univ": "university", "comm": "community", "hlth": "health",
           "&": "and", "mt": "mount", "ft": "fort"}
_DROP = {"inc", "llc", "the", "corp", "corporation", "co", "a", "of"}
_KEEP_UPPER = {"HCA", "LLC", "UC", "UCLA", "USC", "LSU", "UNC", "UCSF", "VA", "SSM", "CHI", "MMC", "USA", "UPMC",
               "OSF", "HSHS", "AMG", "II", "III", "LP", "PC", "MD", "CMS"}
_CAPITALIZE = {"ST", "MT", "FT", "DR"}  # no vowels, but words, not acronyms


def display_name(cms_name: str) -> str:
    """CMS names are all caps. Title-case them, keeping acronyms and words with no vowels (e.g. 'LLC') upper."""
    out = []
    for word in cms_name.split(" "):
        bare = re.sub(r"[^A-Z]", "", word)
        if bare in _KEEP_UPPER or (bare and bare not in _CAPITALIZE and not re.search(r"[AEIOUY]", bare)):
            out.append(word)
        else:
            out.append(re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda m: m.group(0).capitalize(), word.lower()))
    return " ".join(out)


def _norm_words(text: str) -> list[str]:
    words = re.sub(r"[^a-z0-9& ]+", " ", (text or "").lower().replace("'", "")).split()
    return [_ABBREV.get(w, w) for w in words if w not in _DROP]


@dataclass(frozen=True)
class CmsHospital:
    ccn: str
    name: str
    address: str
    city: str
    state: str
    zip: str
    phone: str
    hospital_type: str
    ownership: str
    slug: Optional[str]
    link_evidence: Optional[str]
    words: tuple[str, ...]  # normalized name words, for search and matching

    @property
    def estimate(self) -> Optional[dict[str, Any]]:
        """What the hospital reported to the IRS, only when no policy has been read for it and IRS_ESTIMATES is on."""
        from backend import irs_estimate_policy, irs_estimates

        if self.slug or not irs_estimate_policy.enabled():
            return None

        try:
            return irs_estimates.estimate_for_cms(self.ccn)
        except (OSError, ValueError, KeyError):  # data files missing or unreadable: no estimate, never a crash
            return None

    @property
    def status(self) -> str:
        if self.slug:
            return "policy"
        return "estimate" if self.estimate else "none"

    @property
    def nonprofit(self) -> bool:
        return self.ownership.startswith("Voluntary non-profit")

    def to_dict(self, score: float = 0.0) -> dict[str, Any]:
        from backend import irs_estimate_policy

        est = self.estimate
        status = "policy" if self.slug else ("estimate" if est else "none")
        return {"ccn": self.ccn, "name": display_name(self.name), "cms_name": self.name,
                "city": display_name(self.city), "state": self.state, "zip": self.zip, "phone": self.phone,
                "hospital_type": self.hospital_type, "ownership": self.ownership, "nonprofit": self.nonprofit,
                "slug": self.slug, "status": status, "link_evidence": self.link_evidence,
                "estimate": irs_estimate_policy.summary(est) if est else None,
                "score": round(score, 1), "source": "cms"}

@lru_cache(maxsize=1)
def load() -> tuple[CmsHospital, ...]:
    links = json.loads(LINKS_JSON.read_text())["links"] if LINKS_JSON.exists() else {}
    out = []
    with CMS_CSV.open(newline="") as fh:
        for r in csv.DictReader(fh):
            link = links.get(r["ccn"]) or {}
            out.append(CmsHospital(
                ccn=r["ccn"], name=r["name"], address=r["address"], city=r["city"], state=r["state"], zip=r["zip"],
                phone=r["phone"], hospital_type=r["hospital_type"], ownership=r["ownership"],
                slug=link.get("slug"), link_evidence=link.get("evidence"), words=tuple(_norm_words(r["name"]))))
    return tuple(out)


@lru_cache(maxsize=1)
def _by_ccn() -> dict[str, CmsHospital]:
    return {h.ccn: h for h in load()}


def by_ccn(ccn: str) -> Optional[CmsHospital]:
    return _by_ccn().get(ccn)


def _word_hit(q: str, hay: list[str]) -> bool:
    return any(w.startswith(q) if len(q) >= 3 else w == q for w in hay) or any(
        fuzz.ratio(q, w) >= WORD_MATCH_MIN for w in hay)


def search(query: Optional[str], limit: int = SEARCH_LIMIT) -> list[dict[str, Any]]:
    """Every word of the query must match the facility's name, city, state or ZIP; ranked by name similarity.
    A 5-digit query is a ZIP code. A bare state code returns nothing here (too many to list)."""
    q = (query or "").strip()[:100]
    if len(q) < 3:
        return []
    if re.fullmatch(r"\d{5}", q):
        return [h.to_dict(100.0) for h in load() if h.zip == q][:limit]
    words = _norm_words(q)
    if not words:
        return []
    joined = " ".join(words)
    results = []
    for h in load():
        hay = [*h.words, *_norm_words(h.city), h.state.lower(), h.zip]
        if not all(_word_hit(w, hay) for w in words):
            continue
        score = max(fuzz.token_sort_ratio(joined, " ".join(h.words)), fuzz.partial_ratio(joined, " ".join(h.words)))
        results.append((score, h))
    results.sort(key=lambda sh: (-sh[0], sh[1].name))
    return [h.to_dict(score) for score, h in results[:limit]]


def _bill_place(address: Optional[str]) -> tuple[Optional[str], Optional[str], str]:
    """(state, zip, normalized address text) from the address printed on a bill."""
    text = (address or "").upper()
    found = _STATE_ZIP_RE.findall(text)
    state, zip5 = found[-1] if found else (None, None)
    return state, zip5, " ".join(_norm_words(text))


def match(name: Optional[str], address: Optional[str], *, phone: Optional[str] = None,
          state: Optional[str] = None) -> Optional[dict[str, Any]]:
    """The one CMS facility a bill's hospital name (+ address) points to, or None when it isn't clear.

    Plain code: the bill's state (from its address) is a hard filter; score = token_set_ratio on normalized names,
    plus a bonus when the facility's city or ZIP appears in the address; accept at MATCH_MIN only with a MATCH_LEAD
    lead over the next facility. The patient still confirms the facility on screen.
    """
    words = _norm_words(name or "")
    if not words:
        return None
    addr_state, zip5, addr = _bill_place(address)
    state = addr_state or ((state or "").strip().upper()[:2] or None)
    digits = re.sub(r"\D", "", phone or "")[-10:]
    joined = " ".join(words)
    scored = []
    for h in load():
        if state and h.state != state:
            continue
        if not covers_distinctive(name or "", h.name):
            continue
        score = float(fuzz.token_set_ratio(joined, " ".join(h.words)))
        if score < MATCH_MIN - CITY_BONUS - ZIP_BONUS:
            continue
        city = " ".join(_norm_words(h.city))
        if city and f" {city} " in f" {addr} ":
            score += CITY_BONUS
        if zip5 and h.zip == zip5:
            score += ZIP_BONUS
        if digits and re.sub(r"\D", "", h.phone)[-10:] == digits:
            score += ZIP_BONUS
        scored.append((score, h))  # uncapped: a city/ZIP bonus must still separate same-name facilities
    if not scored:
        return None
    scored.sort(key=lambda sh: -sh[0])
    best_score, best = scored[0]
    runner_up = scored[1][0] if len(scored) > 1 else 0.0
    if best_score < MATCH_MIN or best_score - runner_up < MATCH_LEAD:
        return None
    return best.to_dict(min(best_score, 100.0))


def counts() -> dict[str, int]:
    rows = load()
    return {"hospitals": len(rows), "with_policy": sum(1 for h in rows if h.slug),
            "nonprofit": sum(1 for h in rows if h.nonprofit)}
