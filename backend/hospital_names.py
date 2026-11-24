"""Shared hospital-name rules: which words in a hospital's name actually identify it.

"Memorial", "Hospital", "Health", "University" are on hundreds of hospitals; "Fort", "USA", "Marshfield" are not.
A name may only match another when the other contains its distinctive words. Found Nov 24 by eval/match_rate.py:
"St Luke's Miners Memorial Hospital" (PA) matched Fort HealthCare's alias "Fort Memorial Hospital" on the generic words.
"""

from __future__ import annotations

import re

from rapidfuzz import fuzz

GENERIC = frozenset({
    "university", "medical", "center", "centre", "hospital", "hospitals", "regional", "community", "memorial", "general",
    "health", "healthcare", "saint", "st", "of", "and", "the", "childrens", "children", "women", "womens", "campus",
    "north", "south", "east", "west", "county", "city", "behavioral", "rehabilitation", "specialty", "surgical",
    "system", "systems", "services", "service", "clinic", "clinics", "valley", "inc", "llc", "corporation", "corp",
    "network", "care", "a", "at", "in", "for", "national", "research", "med", "ctr", "hosp", "&",
})
WORD_MIN = 85  # a distinctive word counts as present at this fuzz.ratio (typos, OCR)


def words(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9& ]+", " ", (text or "").lower().replace("'", "")).split()


def distinctive(name: str) -> list[str]:
    return [w for w in words(name) if w not in GENERIC and not w.isdigit()]


def covers_distinctive(bill_name: str, candidate: str) -> bool:
    """True when every distinctive word of `candidate` appears (fuzzily) in `bill_name`.
    A candidate made only of generic words ("University Medical Center") never qualifies on its own."""
    needed = distinctive(candidate)
    have = words(bill_name)
    return bool(needed) and all(any(fuzz.ratio(n, h) >= WORD_MIN for h in have) for n in needed)
