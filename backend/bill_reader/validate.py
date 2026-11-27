"""Code checks on model-extracted bill fields. A failed check caps confidence at 0.5."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Optional

from backend.policy_reader.validate import normalize

from .schema import AMOUNT_KINDS, CONFIRM_THRESHOLD, FIELD_NAMES, BillField, BillModelOutput, DocumentInfo

FAILED_CHECK_CAP = 0.5
_ACCOUNT_RE = re.compile(r"^[A-Za-z0-9-]{4,30}$")
_AMOUNT_RE = re.compile(r"^\$?\s*(\d{1,3}(,\d{3})+|\d+)(\.\d{1,2})?$")
_DATE_FORMATS = ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%m-%d-%Y", "%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%b %d %Y")


def parse_cents(value: str) -> Optional[int]:
    text = value.strip().replace("USD", "").strip()
    if not _AMOUNT_RE.match(text):
        return None
    dollars = text.replace("$", "").replace(",", "").strip()
    whole, _, frac = dollars.partition(".")
    return int(whole) * 100 + int((frac + "00")[:2])


_ES_MONTHS = {"enero": 1, "ene": 1, "febrero": 2, "feb": 2, "marzo": 3, "mar": 3, "abril": 4, "abr": 4, "mayo": 5,
              "may": 5, "junio": 6, "jun": 6, "julio": 7, "jul": 7, "agosto": 8, "ago": 8, "septiembre": 9,
              "setiembre": 9, "sep": 9, "sept": 9, "set": 9, "octubre": 10, "oct": 10, "noviembre": 11, "nov": 11,
              "diciembre": 12, "dic": 12}
_ES_DATE_RE = re.compile(r"^(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\.?,?\s+(?:de\s+|del\s+)?(\d{4})$", re.IGNORECASE)


def _spanish_date(text: str) -> Optional[date]:
    """'14 de agosto de 2026', '3 de marzo, 2026', '14 ago 2026' -> date. Bills printed in Spanish (week 2)."""
    m = _ES_DATE_RE.match(text)
    month = _ES_MONTHS.get(m.group(2).lower()) if m else None
    if not m or not month:
        return None
    try:
        return date(int(m.group(3)), month, int(m.group(1)))
    except ValueError:
        return None


def parse_service_date(value: str, today: Optional[date] = None) -> Optional[str]:
    text = re.sub(r"\s+", " ", value.strip())
    spanish = _spanish_date(text)
    if spanish:
        return spanish.isoformat() if spanish <= (today or date.today()) else None
    for fmt in _DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        return parsed.isoformat() if parsed <= (today or date.today()) else None
    return None


def valid_account_number(value: str) -> bool:
    return bool(_ACCOUNT_RE.match(value.strip()))


def _in_text(field: str, f: BillField, text_n: str) -> bool:
    candidates = [f.value or ""]
    if field == "amount_due" and isinstance(f.normalized, int):
        candidates += [f"{f.normalized / 100:,.2f}", f"{f.normalized / 100:.2f}"]
    if field == "service_date" and isinstance(f.normalized, str):
        d = date.fromisoformat(f.normalized)
        candidates += [f.normalized, d.strftime("%m/%d/%Y"), f"{d.month}/{d.day}/{d.year}"]
    return any(normalize(c) and normalize(c) in text_n for c in candidates)


def _check(field: str, f: BillField) -> tuple[BillField, Optional[str]]:
    """Return (field with normalized value, failure reason or None)."""
    if f.value is None:
        return f, None
    if field == "amount_due":
        cents = parse_cents(f.value)
        return f.model_copy(update={"normalized": cents}), None if cents is not None else "amount is not a dollar amount"
    if field == "service_date":
        iso = parse_service_date(f.value)
        return f.model_copy(update={"normalized": iso}), None if iso else "date is unreadable or in the future"
    if field == "account_number" and not valid_account_number(f.value):
        return f, "account number should be 4-30 letters, digits or dashes"
    return f, None


def _cap(f: BillField, reason: str) -> BillField:
    note = f"{f.note}; {reason}".strip("; ")
    return f.model_copy(update={"confidence": min(f.confidence, FAILED_CHECK_CAP), "note": note})


def validate_fields(raw: BillModelOutput, pdf_text: Optional[str]) -> dict[str, BillField]:
    text_n = normalize(pdf_text) if pdf_text else None
    out: dict[str, BillField] = {}
    for name in FIELD_NAMES:
        field, problem = _check(name, getattr(raw, name))
        if problem:
            field = _cap(field, problem)
        if text_n is not None and field.value is not None and not _in_text(name, field, text_n):
            field = _cap(field, "value not found in the PDF text")
        out[name] = field
    return out


def fields_to_confirm(fields: dict[str, BillField]) -> list[str]:
    return [n for n in FIELD_NAMES if fields[n].value is None or fields[n].confidence < CONFIRM_THRESHOLD]


def normalize_document(doc: DocumentInfo) -> DocumentInfo:
    """Set cents on every amount the model quoted (None when it isn't a dollar amount)."""
    amounts = doc.amounts.model_copy(update={
        kind: getattr(doc.amounts, kind).model_copy(
            update={"normalized": parse_cents(getattr(doc.amounts, kind).value or "")})
        for kind in AMOUNT_KINDS
    })
    return doc.model_copy(update={"amounts": amounts})
