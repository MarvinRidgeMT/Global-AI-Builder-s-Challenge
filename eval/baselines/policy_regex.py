"""Non-AI baseline for the policy reader: keyword + regex rules that find the free-care and discount income limits.

Method B in eval/bench_policy_reader.py. It reads the PDF's text layer (pdfplumber, no OCR, no model) and returns the
two numbers the eligibility answer hangs on, as a percent of the federal poverty line:

- free_care: the limit in sentences that talk about free / full / 100% / complete assistance
- discount_max: the highest limit in sentences that talk about a discount, sliding scale or reduced charges

Written to be a fair opponent, not a straw man: it handles "at or below 200% of the FPL", "200% FPL", "201%–400%",
"</= 250%", "400% of the FPL or less", tables flattened into text, and it ignores percents that are discount amounts
("100% discount", "65% self-pay discount") rather than income limits. It gets the same text the AI reader gets
(backend/policy_reader/extract_text.py: text layer, tables as rows, OCR for scanned pages).

Tuning, disclosed: the first version found 10/38 fields in agreement with the AI reader. Reading its misses next to the
PDF text showed two bugs in the baseline, not hard policies: it split sentences at every PDF line break (PDF lines wrap
mid-sentence), and it missed "100% CCP discount" (a program name between the percent and the word). Then it was given the
AI reader's own text extraction (tables, OCR). 10 → 21 → 24/38. It was not tuned further, so it isn't fitted to these
19 policies any more than that.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

MIN_PCT, MAX_PCT = 100.0, 600.0  # same sanity range as the AI reader's code check (backend/policy_reader/validate.py)

POVERTY = re.compile(r"poverty|\bFPL\b|\bFPG\b|federal poverty|guidelines?\b|\[FPL table\]", re.I)
PCT = re.compile(r"(?<![\d.$])(\d{2,3}(?:\.\d+)?)\s?%")
# A percent followed by "of (the) FPL / poverty / guidelines" (or directly by FPL/FPG) is an income limit.
LIMIT_AFTER = re.compile(r"^\s*(?:of\s+(?:the\s+)?(?:[A-Z][\w.]*\s+){0,4}(?:federal\s+)?(?:poverty|FPL|FPG|guidelines?|"
                         r"Community Services Administration)|FPL|FPG|of\s+FPL)", re.I)
# A percent followed by these words is an amount of discount, not an income limit.
AMOUNT_AFTER = re.compile(r"^\s*(?:self-pay\s+)?(?:discount|charity|financial assistance|adjustment|write|off\b|reduction|"
                          r"of\s+(?:gross\s+|total\s+|the\s+)?(?:charges|balance|bill|amount)|free|coverage)", re.I)
COMPARATOR_BEFORE = re.compile(r"(at or below|at or up to|up to|less than or equal to|equal to or less than|not more than|"
                               r"not exceeding|below|under|≤|<=|</=|<|between|from|exceeds?|greater than|above|over|>|"
                               r"at least|and|to|-|–)\s*$", re.I)
FREE_WORDS = re.compile(r"\bfree\b|\bfull\b|100\s?%\s*(?:[A-Z]{2,5}\s+)?(?:discount|charity|financial assistance|adjustment|write|off)|"
                        r"\|\s*100\s?%\s*\||"  # a table cell that says 100% (assistance)
                        r"complete forgiveness|no charge|no cost|write[- ]off|zero (?:balance|cost)|fully covered", re.I)
DISCOUNT_WORDS = re.compile(r"discount|sliding|reduced|partial|percent off|% off|reduction", re.I)
SPLIT = re.compile(r"(?<=[.;•])\s+(?=[A-Z(•\d])|\s+•\s+")


@dataclass(frozen=True)
class Limit:
    value: Optional[float]
    sentence: str = ""


@dataclass(frozen=True)
class BaselineRules:
    free_care: Limit
    discount_max: Limit
    candidates: tuple[float, ...] = field(default_factory=tuple)


def pdf_text(path: Path) -> str:
    """The same text the AI reader gets: pdfplumber text + tables as rows, OCR for scanned pages."""
    from backend.policy_reader.extract_text import extract_pages

    return "\n".join(p.text for p in extract_pages(path.read_bytes()).pages)


def _prose_sentences(lines: list[str]) -> list[str]:
    flat = re.sub(r"\s+", " ", " ".join(lines))  # PDF lines wrap mid-sentence
    return [s.strip() for s in SPLIT.split(flat) if s and s.strip()]


def _sentences(text: str) -> list[str]:
    """Prose split into sentences; each table row is its own unit, tagged FPL when its table's header row is."""
    units, prose, table_has_poverty = [], [], False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            units += _prose_sentences(prose)
            prose = []
            if not table_has_poverty and POVERTY.search(stripped):
                table_has_poverty = True
            units.append(stripped + (" [FPL table]" if table_has_poverty and not POVERTY.search(stripped) else ""))
        else:
            if not stripped:
                table_has_poverty = False
            prose.append(stripped)
    return units + _prose_sentences(prose)


def income_limits(sentence: str) -> list[float]:
    """Percents in the sentence that are income limits (as % of the poverty line), in order."""
    if not POVERTY.search(sentence):
        return []
    out = []
    for m in PCT.finditer(sentence):
        value = float(m.group(1))
        after, before = sentence[m.end():m.end() + 60], sentence[max(0, m.start() - 40):m.start()]
        if AMOUNT_AFTER.match(after) and not LIMIT_AFTER.match(after):
            continue
        if not (LIMIT_AFTER.match(after) or COMPARATOR_BEFORE.search(before)):
            continue
        if MIN_PCT <= value <= MAX_PCT:
            out.append(value)
    return out


def _free_limit(sentences: list[str]) -> Limit:
    found: list[tuple[float, str]] = []
    for s in sentences:
        if FREE_WORDS.search(s):
            found += [(v, s) for v in income_limits(s)]
    if not found:
        return Limit(None)
    counts = Counter(v for v, _ in found)
    best = max(counts.values())
    value = next(v for v, _ in found if counts[v] == best)  # most often stated; ties go to the first one
    return Limit(value, next(s for v, s in found if v == value))


def _discount_limit(sentences: list[str], free: Optional[float]) -> Limit:
    found: list[tuple[float, str]] = []
    for s in sentences:
        if DISCOUNT_WORDS.search(s):
            found += [(v, s) for v in income_limits(s)]
    if not found:
        return Limit(None)
    value, sentence = max(found, key=lambda vs: vs[0])  # top of the discount range (may equal the free limit)
    return Limit(value, sentence)


def extract(text: str) -> BaselineRules:
    sentences = _sentences(text)
    free = _free_limit(sentences)
    discount = _discount_limit(sentences, free.value)
    candidates = tuple(sorted({v for s in sentences for v in income_limits(s)}))
    return BaselineRules(free_care=free, discount_max=discount, candidates=candidates)


def extract_pdf(path: Path) -> BaselineRules:
    return extract(pdf_text(path))
