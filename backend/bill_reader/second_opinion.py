"""OCR as an independent second opinion on the numbers the AI read from a bill (plain code, no AI).

For money, dates and account numbers, a separate reader (Tesseract + rules, eval/baselines/tesseract_extract.py)
reads the same image. Exact agreement after normalizing the format -> "two readers agree". A value the AI was
confident about (>= 0.8) that OCR reads differently -> that field goes to the patient to confirm. Low-confidence or
blank AI fields already go to the patient, so OCR never changes them and its value is never used in their place.

Off unless OCR_SECOND_OPINION=1 AND the `tesseract` binary is installed. Vercel has no Tesseract, so on the deployed
app this is off; it is an evaluation (eval/ocr_second_opinion.py) and an optional self-hosted feature. If OCR is
missing or crashes, the bill read still succeeds and says why the second opinion didn't run.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
from datetime import date, datetime
from typing import Any, Callable, Optional, Union

log = logging.getLogger(__name__)

CHECKED_FIELDS = ("amount_due", "service_date", "account_number")
CONFIDENT = 0.8  # same line as everywhere else: under it, the patient confirms anyway
FLAG = "OCR_SECOND_OPINION"

Value = Union[str, int, float, None]
_DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y")
_MONEY = re.compile(r"^\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?$")


def enabled() -> bool:
    return os.environ.get(FLAG, "").strip().lower() in {"1", "true", "yes"}


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


# ---------------------------------------------------------------- normalizing (exact, after format only)

def _cents(value: Value) -> Optional[int]:
    """The AI returns cents as an int (481200); OCR returns text ("$4,812.00")."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return round(value * 100)
    match = _MONEY.match(value.strip())
    if not match:
        return None
    whole, frac = match.group(1).replace(",", ""), (match.group(2) or "0").ljust(2, "0")
    return int(whole) * 100 + int(frac)


def _date(value: Value) -> Optional[date]:
    if not isinstance(value, str):
        return None
    text = value.strip().replace("Sept", "Sep")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _account(value: Value) -> Optional[str]:
    if value is None:
        return None
    key = re.sub(r"[^A-Za-z0-9]", "", str(value)).upper()
    return key or None


_NORMALIZE: dict[str, Callable[[Value], Any]] = {"amount_due": _cents, "service_date": _date, "account_number": _account}


# ---------------------------------------------------------------- the decision

def _one(name: str, ai: Value, confidence: float, ocr: Value) -> dict[str, Any]:
    norm = _NORMALIZE[name]
    a, o = norm(ai), norm(ocr)
    if a is None:
        return {"ai": ai, "ocr": ocr, "agree": None, "send_to_patient": False, "reason": "ai_found_nothing"}
    if o is None:
        return {"ai": ai, "ocr": ocr, "agree": None, "send_to_patient": False, "reason": "ocr_found_nothing"}
    if a == o:
        return {"ai": ai, "ocr": ocr, "agree": True, "send_to_patient": False, "reason": "two_readers_agree"}
    return {"ai": ai, "ocr": ocr, "agree": False, "send_to_patient": confidence >= CONFIDENT,
            "reason": "readers_disagree"}


def compare(ai_values: dict[str, Value], ai_confidence: dict[str, float],
            ocr_values: dict[str, Value]) -> dict[str, dict[str, Any]]:
    """Per checked field: {ai, ocr, agree (None = one reader found nothing), send_to_patient (newly), reason}."""
    return {name: _one(name, ai_values.get(name), float(ai_confidence.get(name) or 0.0), ocr_values.get(name))
            for name in CHECKED_FIELDS if name in ai_values}


# ---------------------------------------------------------------- server hook (optional)

def _ocr_fields(data: bytes) -> dict[str, Value]:
    from eval.baselines import tesseract_extract  # imported only when the flag is on (never on Vercel)

    return dict(tesseract_extract.read_bill(data).fields)


def apply(payload: dict[str, Any], data: bytes) -> dict[str, Any]:
    """Return a NEW bill-read payload with `second_opinion` and any disagreeing confident fields added to
    `fields_to_confirm`. Returns the same object untouched when the flag is off."""
    if not enabled():
        return payload
    if not ocr_available():
        return {**payload, "second_opinion": {"ran": False, "reason": "tesseract_not_installed"}}
    try:
        ocr = _ocr_fields(data)
    except Exception:  # OCR is a bonus check; it must never break reading the bill
        log.exception("OCR second opinion failed; bill read continues without it")
        return {**payload, "second_opinion": {"ran": False, "reason": "ocr_failed"}}
    fields = payload.get("fields", {})
    values = {k: v.get("normalized") if v.get("normalized") is not None else v.get("value") for k, v in fields.items()}
    result = compare(values,
                     {k: v.get("confidence", 0.0) for k, v in fields.items()}, ocr)
    confirm = list(payload.get("fields_to_confirm", []))
    confirm += [name for name, r in result.items() if r["send_to_patient"] and name not in confirm]
    return {**payload, "fields_to_confirm": confirm,
            "second_opinion": {"ran": True, "method": "tesseract", "fields": result}}
