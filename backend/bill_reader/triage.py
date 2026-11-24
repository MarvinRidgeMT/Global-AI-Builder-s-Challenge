"""Decide the next step for an uploaded document, in plain code. The model only extracted the facts (schema.DocumentInfo).

Rules run in this order; the first that applies wins:

  1. not_medical         the document isn't a medical bill               -> say so; nothing is used
  2. insurance_eob       an insurer's explanation of benefits            -> insurance mode; nothing is used as the bill
  3. add_page            "page 2 of 2" (or page 1 with no amount) alone  -> ask for the missing page
  4. pick_account        several accounts on one statement               -> the patient picks one; never summed
  5. collections_letter  a collection agency wrote, not the hospital     -> name the original hospital; confirm it
  6. ask_full_balance    a payment-plan notice / the monthly payment     -> ask for the full balance
  7. unreadable          too little came through (reader.BillResult)     -> retake or type it, pre-filled
  8. confirm_amount      amount due differs from the account balance     -> show both; the patient picks
  9. retake_area         the amount due is missing or washed out         -> retake that part or type it
 10. request_itemized    a summary statement                             -> suggest asking for the itemized bill
 11. continue            an ordinary bill                                -> confirm fields under 0.8 as before

Rules 3, 4 and 6 come before 7 on purpose: page 2 of a bill, or a statement listing several accounts, has blank
fields by nature, and "we couldn't read your photo" would be the wrong thing to say.

A document type only routes when the model is at least ROUTE_MIN_CONFIDENCE sure; below that the flow continues as
for a bill and the screen notes the doubt. Every routing screen also lets the patient say "this is my hospital bill"
and continue, so the model never decides on its own which kind of document wins.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from .schema import CONFIRM_THRESHOLD, FIELD_NAMES, BillField, DocumentInfo, QuotedAmount
from .validate import parse_cents

ROUTE_MIN_CONFIDENCE = 0.6
WASHED_OUT_CONFIDENCE = 0.5  # an obscured amount read below this is treated as not read

CONTINUE = "continue"
NOT_MEDICAL = "not_medical"
INSURANCE_EOB = "insurance_eob"
ADD_PAGE = "add_page"
PICK_ACCOUNT = "pick_account"
COLLECTIONS = "collections_letter"
ASK_FULL_BALANCE = "ask_full_balance"
UNREADABLE = "unreadable"
CONFIRM_AMOUNT = "confirm_amount"
RETAKE_AREA = "retake_area"
REQUEST_ITEMIZED = "request_itemized"

# Actions that stop the flow before any value is used: the patient must add, pick, type or re-route first.
HOLDING_ACTIONS = frozenset({NOT_MEDICAL, INSURANCE_EOB, ADD_PAGE, PICK_ACCOUNT, ASK_FULL_BALANCE, UNREADABLE})

_PAGE_RE = re.compile(r"\b(?:page|p[áa]gina|p[áa]g\.?)\s*(\d{1,2})\s*(?:of|de)\s*(\d{1,2})\b", re.IGNORECASE)


@dataclass(frozen=True)
class Triage:
    action: str
    holds_values: bool
    doc_type: str
    params: dict[str, Any] = field(default_factory=dict)
    notes: tuple[str, ...] = ()
    confirm: tuple[str, ...] = ()  # fields the patient must confirm on top of the usual < 0.8 ones
    reasons: tuple[str, ...] = ()  # why this action, for logs and the eval

    def to_dict(self) -> dict[str, Any]:
        return {"action": self.action, "holds_values": self.holds_values, "doc_type": self.doc_type,
                "params": dict(self.params), "notes": list(self.notes), "confirm": list(self.confirm),
                "reasons": list(self.reasons)}


def page_numbers(label: str) -> Optional[tuple[int, int]]:
    """'Page 2 of 2' / 'Página 2 de 3' -> (2, 2) / (2, 3). None when there is no usable label."""
    m = _PAGE_RE.search(label or "")
    if not m:
        return None
    n, total = int(m.group(1)), int(m.group(2))
    return (n, total) if 1 <= n <= total else None


def _cents(a: QuotedAmount) -> Optional[int]:
    return a.normalized if a.normalized is not None else (parse_cents(a.value) if a.value else None)


def _account_key(number: Optional[str]) -> str:
    return re.sub(r"[^a-z0-9]", "", (number or "").lower())


def _sure(doc: DocumentInfo, doc_type: str) -> bool:
    return doc.doc_type == doc_type and doc.doc_type_confidence >= ROUTE_MIN_CONFIDENCE


def _missing_pages(doc: DocumentInfo, fields: dict[str, BillField], labels: Sequence[str]) -> Optional[dict[str, Any]]:
    labels = list(labels) or [doc.page_label]
    parsed = [page_numbers(lab) for lab in labels]
    known = [p for p in parsed if p]
    if not known:
        return None
    total = max(t for _, t in known)
    if len(labels) >= total:  # as many photos as pages (unlabeled ones count): nothing to ask for
        return None
    seen = {n for n, _ in known}
    if 1 not in seen:
        missing = [n for n in range(1, total + 1) if n not in seen]
    elif fields["amount_due"].value is None:
        missing = [n for n in range(2, total + 1) if n not in seen]
    else:
        return None
    return {"missing_pages": missing, "total_pages": total} if missing else None


def _distinct_accounts(doc: DocumentInfo) -> list[dict[str, Any]]:
    out, keys = [], set()
    for acct in doc.accounts:
        key = _account_key(acct.account_number)
        if not key or key in keys:
            continue
        keys.add(key)
        out.append({"account_number": acct.account_number, "service_date": acct.service_date, "amount": acct.amount,
                    "amount_cents": parse_cents(acct.amount) if acct.amount else None, "quote": acct.quote})
    return out


def _payment_plan(doc: DocumentInfo, fields: dict[str, BillField]) -> Optional[dict[str, Any]]:
    monthly = _cents(doc.amounts.monthly_payment)
    due = fields["amount_due"].normalized if isinstance(fields["amount_due"].normalized, int) else None
    if _sure(doc, "payment_plan_notice") or (monthly is not None and (due is None or due == monthly)):
        return {"monthly_payment_cents": monthly, "balance_cents": _cents(doc.amounts.account_balance)}
    return None


def _two_amounts(doc: DocumentInfo, fields: dict[str, BillField]) -> Optional[dict[str, Any]]:
    due = _cents(doc.amounts.amount_due)
    if due is None and isinstance(fields["amount_due"].normalized, int):
        due = fields["amount_due"].normalized
    balance = _cents(doc.amounts.account_balance)
    if due is None or balance is None or due == balance:
        return None
    return {"amount_due_cents": due, "account_balance_cents": balance,
            "insurance_pending_cents": _cents(doc.amounts.insurance_pending)}


def _amount_not_read(doc: DocumentInfo, fields: dict[str, BillField]) -> bool:
    f = fields["amount_due"]
    if f.value is None:
        return True
    return "amount_due" in doc.obscured_fields and f.confidence < WASHED_OUT_CONFIDENCE


def _notes(doc: DocumentInfo, rotation: int, unsure_type: bool) -> tuple[str, ...]:
    notes = []
    if rotation:
        notes.append("rotated")
    if doc.doc_type == "itemized_statement" and doc.amounts.amount_due.quote:
        notes.append("itemized_line")
    if doc.language not in ("en", ""):
        notes.append("other_language")
    if unsure_type:
        notes.append("doc_type_unsure")
    return tuple(notes)


def triage(doc: DocumentInfo, fields: dict[str, BillField], *, unreadable: bool = False, rotation: int = 0,
           page_labels: Sequence[str] = ()) -> Triage:
    routing_types = ("not_medical", "insurance_eob", "collections_letter", "summary_statement", "payment_plan_notice")
    unsure_type = doc.doc_type in routing_types and doc.doc_type_confidence < ROUTE_MIN_CONFIDENCE
    notes = _notes(doc, rotation, unsure_type)
    base_params: dict[str, Any] = {"amount_quote": doc.amounts.amount_due.quote} if "itemized_line" in notes else {}

    def result(action: str, reason: str, params: Optional[dict[str, Any]] = None, confirm: Sequence[str] = ()) -> Triage:
        # A holding screen can be overridden ("it's my hospital bill, continue"): then every value is checked.
        extra = [*confirm, *(FIELD_NAMES if action in HOLDING_ACTIONS else ()), *(("hospital_name",) if unsure_type else ())]
        return Triage(action=action, holds_values=action in HOLDING_ACTIONS, doc_type=doc.doc_type,
                      params={**base_params, **(params or {})}, notes=notes,
                      confirm=tuple(dict.fromkeys(extra)), reasons=(reason,))

    if _sure(doc, "not_medical"):
        return result(NOT_MEDICAL, f"doc_type not_medical ({doc.doc_type_confidence:.2f})",
                      {"sender": doc.sender_name or None})
    if _sure(doc, "insurance_eob"):
        return result(INSURANCE_EOB, f"doc_type insurance_eob ({doc.doc_type_confidence:.2f})",
                      {"insurer": doc.sender_name or None})
    pages = _missing_pages(doc, fields, page_labels)
    if pages:
        return result(ADD_PAGE, f"page labels {list(page_labels) or [doc.page_label]}", pages)
    accounts = _distinct_accounts(doc)
    if len(accounts) >= 2:
        return result(PICK_ACCOUNT, f"{len(accounts)} accounts listed",
                      {"accounts": accounts, "printed_total_cents": _cents(doc.amounts.amount_due)})
    if _sure(doc, "collections_letter"):
        creditor = doc.original_creditor
        return result(COLLECTIONS, f"doc_type collections_letter ({doc.doc_type_confidence:.2f})",
                      {"agency": doc.sender_name or None, "original_hospital": creditor.hospital_name,
                       "original_account": creditor.account_number},
                      # The agency's amount and date may include fees or differ from the hospital's: check them all.
                      confirm=("hospital_name", "account_number", "amount_due", "service_date"))
    plan = _payment_plan(doc, fields)
    if plan:
        return result(ASK_FULL_BALANCE, "payment-plan notice or monthly payment read as the amount due", plan)
    if unreadable:
        return result(UNREADABLE, "too many fields missing or unsure")
    amounts = _two_amounts(doc, fields)
    if amounts:
        return result(CONFIRM_AMOUNT, "amount due differs from account balance", amounts, confirm=("amount_due",))
    if _amount_not_read(doc, fields):
        return result(RETAKE_AREA, "amount due missing or washed out", {"field": "amount_due"}, confirm=("amount_due",))
    if _sure(doc, "summary_statement"):
        return result(REQUEST_ITEMIZED, f"doc_type summary_statement ({doc.doc_type_confidence:.2f})")
    return result(CONTINUE, "ordinary bill")


def fields_to_confirm(fields: dict[str, BillField], t: Triage) -> list[str]:
    """The usual < 0.8 list plus whatever triage adds, in the bill's field order."""
    names = list(fields)
    usual = {n for n in names if fields[n].value is None or fields[n].confidence < CONFIRM_THRESHOLD}
    return [n for n in names if n in usual or n in t.confirm]
