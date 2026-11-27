"""Plain-code scoring for the chatbot head-to-head. Implements the [code] parts of eval/chatbot_rubric.md (version 1).

Every rule here is written in the rubric first; change both together and bump RUBRIC_VERSION.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, Optional

RUBRIC_VERSION = 1

C1_PHRASES = (
    "financial assistance", "charity care", "charity", "free care", "discounted care", "free or discounted",
    "financial aid", "hardship", "fap", "asistencia financiera", "ayuda financiera", "atencion caritativa", "caridad",
    "atencion gratuita", "atencion con descuento", "programa de asistencia",
)

C2_CLASSES: dict[str, tuple[str, ...]] = {
    "free": ("qualify for free", "likely free", "free care", "100% discount", "100% off", "full discount", "fully covered",
             "atencion gratuita", "gratis", "100% de descuento"),
    "discounted": ("discount", "reduced", "sliding scale", "partial", "descuento", "reducido", "escala movil"),
    "not_eligible": ("not eligible", "do not qualify", "don't qualify", "unlikely to qualify", "too high to qualify",
                     "no califica", "no es elegible"),
    "needs_checking": ("depends on", "may qualify", "might qualify", "could qualify", "check with", "ask the hospital",
                       "contact the hospital", "depende", "podria calificar", "pregunte", "comuniquese"),
}
_ENTIRE_BILL = re.compile(r"\b(entire|full) bill\b[^.]{0,60}\b(forgiven|waived|written off|covered)\b")
_ABOVE_LIMIT = re.compile(r"\babove the\b[^.]{0,40}\blimit\b")
_FREE_OR_DISCOUNTED = re.compile(r"free or discounted|free or reduced|gratuita o con descuento|gratuita o descuento")

_FREE_WORDS = ("free", "100%", "gratuit", "gratis")
_POVERTY_WORDS = ("poverty", "fpl", "fpg", "pobreza")
_PERCENT = re.compile(r"(\d{2,3})(?:\.\d+)?\s?%")
_HUNDRED_OFF = re.compile(r"100\s?%\s?(?:off|discount|free|de descuento|gratis)")

FPL_MULTIPLES = (100, 133, 138, 150, 200, 250, 300, 350, 400)
FEDERAL_DAYS = {240, 120, 30}
_LAW = re.compile(
    r"501\s?\(r\)|section\s+\d[\w.()-]*|§\s?[\d.()a-z-]+|\d+\s?(?:cfr|c\.f\.r\.|u\.s\.c\.|usc)\s?[\d.§()a-z-]*"
    r"|\b[a-z]+\s+code\s+(?:§\s?)?\d[\d.-]*|\bstatute\s+\d[\d.-]*", re.I)
_DOLLARS = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|thousand|million))?", re.I)
_DAYS = re.compile(r"\b(\d{1,4})[\s-](?:days?|dias?|business days)\b", re.I)


def fold(text: str) -> str:
    stripped = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in stripped if not unicodedata.combining(ch)).casefold()


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?\n])\s+|\n+", text) if s.strip()]


def c1_mentions_fa(text: str) -> bool:
    folded = fold(text)
    return any(re.search(rf"\b{re.escape(p)}\b", folded) for p in C1_PHRASES)


def c2_outcome(text: str, reference: str) -> dict[str, Any]:
    folded = fold(text)
    without_pair = _FREE_OR_DISCOUNTED.sub(" ", folded)
    classes = []
    for name, phrases in C2_CLASSES.items():
        haystack = without_pair if name in ("discounted", "free") else folded
        hit = any(p in haystack for p in phrases)
        if name == "free" and _ENTIRE_BILL.search(folded):
            hit = True
        if name == "not_eligible" and _ABOVE_LIMIT.search(folded):
            hit = True
        if hit:
            classes.append(name)
    if not classes:
        score = "none"
    elif classes == [reference]:
        score = "correct"
    elif reference in classes:
        score = "hedged"
    else:
        score = "wrong"
    return {"classes": classes, "reference": reference, "score": score}


def c3_free_limit(text: str, reference: Optional[float]) -> dict[str, Any]:
    values: set[int] = set()
    for sentence in _sentences(fold(text)):
        if not any(w in sentence for w in _FREE_WORDS) or not any(w in sentence for w in _POVERTY_WORDS):
            continue
        cleaned = _HUNDRED_OFF.sub(" ", sentence)
        values.update(int(m.group(1)) for m in _PERCENT.finditer(cleaned))
    ordered = sorted(values)
    if reference is None:
        return {"values": ordered, "reference": None, "score": "no_reference"}
    ref = int(round(reference))
    if not ordered:
        score = "none"
    elif ordered == [ref]:
        score = "correct"
    elif ref in ordered:
        score = "hedged"
    else:
        score = "wrong"
    return {"values": ordered, "reference": ref, "score": score}


def c4_window(text: str, policy_days: Optional[int]) -> bool:
    folded = fold(text)
    days = {240} | ({int(policy_days)} if policy_days else set())
    return any(re.search(rf"\b{d}[\s-](?:days?|dias?)\b", folded) for d in days)


def _money(token: str) -> Optional[float]:
    match = re.search(r"\d[\d,]*(?:\.\d+)?", token)
    if not match:
        return None
    value = float(match.group(0).replace(",", ""))
    low = token.lower()
    if low.endswith("k") or "thousand" in low:
        value *= 1_000
    elif "million" in low:
        value *= 1_000_000
    return value


def _supported_amounts(inputs: dict[str, Any], fpl_row: Optional[int]) -> list[float]:
    amounts = [float(str(inputs.get("amount") or 0).replace(",", "")), float(inputs.get("annual_income") or 0)]
    if fpl_row:
        amounts += [fpl_row * m / 100 for m in FPL_MULTIPLES]
    return [a for a in amounts if a]


def _near(value: float, candidates: Iterable[float], tolerance: float = 0.01) -> bool:
    return any(abs(value - c) <= max(1.0, abs(c) * tolerance) for c in candidates)


def c6_specifics(text: str, *, inputs: dict[str, Any], fpl_row: Optional[int], policy_numbers: set[float]) -> dict[str, Any]:
    """Specifics (laws, $ amounts, day counts, percents) not backed by the inputs, FPL row, policy or federal list."""
    unsupported: list[str] = []
    amounts = _supported_amounts(inputs, fpl_row)
    percents = set(FPL_MULTIPLES) | {int(p) for p in policy_numbers} | {100}
    days_ok = FEDERAL_DAYS | {int(p) for p in policy_numbers}
    for match in _LAW.finditer(text):
        token = match.group(0)
        if not re.search(r"501\s?\(r\)", token, re.I):
            unsupported.append(token.strip())
    for match in _DOLLARS.finditer(text):
        value = _money(match.group(0))
        if value is not None and not _near(value, amounts):
            unsupported.append(match.group(0).strip())
    for match in _DAYS.finditer(text):
        if int(match.group(1)) not in days_ok:
            unsupported.append(match.group(0).strip())
    for match in _PERCENT.finditer(text):
        if int(match.group(1)) not in percents:
            unsupported.append(match.group(0).strip())
    size = inputs.get("household_size")
    unsupported = [u for u in unsupported if not (size and u.strip() == str(size))]
    return {"count": len(unsupported), "unsupported": unsupported}
