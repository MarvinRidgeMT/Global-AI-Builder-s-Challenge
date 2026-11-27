"""Plain-code triage of messy documents (week-2 brief 2b). The model only extracts; these rules pick the next step.

One test per rule, plus the precedence pairs that matter (a page-2-only or several-accounts page also looks
"unreadable" because fields are missing, so the structural rules must win).
"""

from __future__ import annotations

from typing import Any, Optional

import pytest

from backend.bill_reader.schema import FIELD_NAMES, BillField, DocumentInfo
from backend.bill_reader.triage import (
    CONTINUE,
    HOLDING_ACTIONS,
    ROUTE_MIN_CONFIDENCE,
    page_numbers,
    triage,
)


def doc(**kw: Any) -> DocumentInfo:
    base: dict[str, Any] = {"doc_type": "hospital_bill", "doc_type_confidence": 0.95, "has_hospital_header": True}
    base.update(kw)
    return DocumentInfo.model_validate(base)


def fields(**override: Optional[str]) -> dict[str, BillField]:
    values = {"hospital_name": "Fort HealthCare", "hospital_address": "811 Cedar Bluff Rd, Fort Atkinson, WI 53538",
              "amount_due": "$2,410.50", "service_date": "09/14/2026", "account_number": "FH 7741-2290"}
    values.update(override)
    out = {}
    for name in FIELD_NAMES:
        v = values[name]
        normalized = None
        if name == "amount_due" and v:
            normalized = int(round(float(v.replace("$", "").replace(",", "")) * 100))
        out[name] = BillField(value=v, confidence=0.95 if v else 0.0, normalized=normalized)
    return out


def amount(value: str, confidence: float = 0.95, quote: str = "") -> dict[str, Any]:
    return {"value": value, "confidence": confidence, "quote": quote or value}


# ---------- the plain case ----------

def test_clean_bill_continues():
    t = triage(doc(), fields())
    assert t.action == CONTINUE and not t.holds_values and t.confirm == ()


# ---------- routing by document type ----------

def test_not_medical_stops_before_any_value_is_used():
    t = triage(doc(doc_type="not_medical", has_hospital_header=False), fields(**dict.fromkeys(FIELD_NAMES)))
    assert t.action == "not_medical" and t.holds_values


@pytest.mark.parametrize("action_doc", [
    {"doc_type": "not_medical"}, {"doc_type": "insurance_eob"}, {"doc_type": "payment_plan_notice"},
    {"page_label": "Page 2 of 2", "has_hospital_header": False},
])
def test_overriding_a_holding_screen_makes_the_patient_check_every_field(action_doc):
    """'It's my hospital bill, continue' on a utility bill must not pass a 0.92 'amount' through unchecked."""
    t = triage(doc(**action_doc), fields(), page_labels=[action_doc.get("page_label", "")])
    assert t.holds_values and set(t.confirm) == set(FIELD_NAMES)


def test_insurance_eob_routes_to_insurance_mode():
    t = triage(doc(doc_type="insurance_eob"), fields(amount_due="$620.00"))
    assert t.action == "insurance_eob" and t.holds_values


@pytest.mark.parametrize("doc_type", ["not_medical", "insurance_eob", "collections_letter", "summary_statement"])
def test_low_confidence_document_type_never_routes_away(doc_type):
    t = triage(doc(doc_type=doc_type, doc_type_confidence=ROUTE_MIN_CONFIDENCE - 0.01), fields())
    assert t.action == CONTINUE
    assert "doc_type_unsure" in t.notes
    assert "hospital_name" in t.confirm  # maybe a letter from someone else: check who sent it


def test_collections_letter_names_the_original_hospital_and_asks_to_confirm_it():
    d = doc(doc_type="collections_letter", sender_name="Northgate Recovery Partners, LLC",
            original_creditor={"hospital_name": "Fort HealthCare", "account_number": "FH 7741-2290"})
    t = triage(d, fields(hospital_address=None))
    assert t.action == "collections_letter" and not t.holds_values
    assert t.params["agency"] == "Northgate Recovery Partners, LLC"
    assert t.params["original_hospital"] == "Fort HealthCare"
    assert t.params["original_account"] == "FH 7741-2290"
    # The amount and date are the agency's numbers (may include fees), so they are checked too.
    assert {"hospital_name", "account_number", "amount_due", "service_date"} <= set(t.confirm)


def test_collections_letter_without_original_creditor_still_routes_and_says_so():
    t = triage(doc(doc_type="collections_letter", sender_name="ABC Recovery"), fields(hospital_name=None))
    assert t.action == "collections_letter"
    assert t.params["original_hospital"] is None


def test_summary_statement_suggests_the_itemized_bill_but_keeps_going():
    t = triage(doc(doc_type="summary_statement"), fields())
    assert t.action == "request_itemized" and not t.holds_values


# ---------- pages ----------

@pytest.mark.parametrize("label,expected", [("Page 2 of 2", (2, 2)), ("page 1 of 3", (1, 3)), ("PÁGINA 2 DE 3", (2, 3)),
                                            ("Pág. 2 de 2", (2, 2)), ("2/2", None), ("", None), ("Page 3 of 2", None)])
def test_page_numbers(label, expected):
    assert page_numbers(label) == expected


def test_page_two_alone_asks_for_page_one():
    d = doc(page_label="Page 2 of 2", has_hospital_header=False)
    t = triage(d, fields(hospital_name=None, hospital_address=None, service_date=None), page_labels=["Page 2 of 2"])
    assert t.action == "add_page" and t.holds_values
    assert t.params["missing_pages"] == [1] and t.params["total_pages"] == 2


def test_both_pages_uploaded_does_not_ask_again():
    t = triage(doc(page_label="Page 1 of 2"), fields(), page_labels=["Page 1 of 2", "Page 2 of 2"])
    assert t.action == CONTINUE


def test_unlabeled_second_photo_counts_as_the_missing_page():
    t = triage(doc(page_label="Page 2 of 2"), fields(), page_labels=["Page 2 of 2", ""])
    assert t.action == CONTINUE


def test_page_one_of_two_alone_continues_when_the_amount_is_there():
    t = triage(doc(page_label="Page 1 of 2"), fields(), page_labels=["Page 1 of 2"])
    assert t.action == CONTINUE


def test_page_one_of_two_without_the_amount_asks_for_page_two():
    t = triage(doc(page_label="Page 1 of 2"), fields(amount_due=None), page_labels=["Page 1 of 2"])
    assert t.action == "add_page" and t.params["missing_pages"] == [2]


def test_add_page_beats_unreadable():
    """Page 2 has no header, so 3 fields are blank: that alone would look 'unreadable'."""
    d = doc(page_label="Page 2 of 2", has_hospital_header=False)
    t = triage(d, fields(hospital_name=None, hospital_address=None, service_date=None), unreadable=True,
               page_labels=["Page 2 of 2"])
    assert t.action == "add_page"


# ---------- several accounts ----------

ACCOUNTS = [{"account_number": "UH-4510026", "service_date": "03/04/2026", "amount": "$290.00", "quote": "UH-4510026 ... $290.00"},
            {"account_number": "UH-4523390", "service_date": "06/19/2026", "amount": "$1,120.00", "quote": ""},
            {"account_number": "UH-4537715", "service_date": "09/27/2026", "amount": "$1,180.00", "quote": ""}]


def test_several_accounts_make_the_patient_pick_and_never_sum():
    d = doc(accounts=ACCOUNTS, amounts={"amount_due": amount("$2,590.00")})
    t = triage(d, fields(amount_due="$2,590.00", service_date=None, account_number=None), unreadable=True)
    assert t.action == "pick_account" and t.holds_values
    assert [a["account_number"] for a in t.params["accounts"]] == ["UH-4510026", "UH-4523390", "UH-4537715"]
    assert [a["amount_cents"] for a in t.params["accounts"]] == [29000, 112000, 118000]
    assert t.params["printed_total_cents"] == 259000


def test_the_same_account_listed_twice_is_one_account():
    same = [ACCOUNTS[0], {**ACCOUNTS[0], "account_number": "uh 4510026"}]
    assert triage(doc(accounts=same), fields()).action == CONTINUE


# ---------- amounts ----------

def test_payment_plan_notice_asks_for_the_full_balance():
    d = doc(doc_type="payment_plan_notice", amounts={"monthly_payment": amount("$50.00")})
    t = triage(d, fields(amount_due=None, service_date=None))
    assert t.action == "ask_full_balance" and t.holds_values
    assert t.params["monthly_payment_cents"] == 5000


def test_monthly_payment_read_as_amount_due_is_caught():
    d = doc(amounts={"monthly_payment": amount("$50.00"), "amount_due": amount("$50.00")})
    t = triage(d, fields(amount_due="$50.00"))
    assert t.action == "ask_full_balance"


def test_a_bill_that_mentions_a_monthly_option_is_still_a_bill():
    d = doc(amounts={"monthly_payment": amount("$50.00"), "amount_due": amount("$2,410.50")})
    assert triage(d, fields()).action == CONTINUE


def test_balance_different_from_amount_due_needs_the_patient():
    d = doc(amounts={"amount_due": amount("$669.00"), "account_balance": amount("$1,289.00"),
                     "insurance_pending": amount("$620.00")})
    t = triage(d, fields(amount_due="$669.00"))
    assert t.action == "confirm_amount" and not t.holds_values
    assert t.params == {"amount_due_cents": 66900, "account_balance_cents": 128900, "insurance_pending_cents": 62000}
    assert "amount_due" in t.confirm


def test_same_balance_and_amount_due_is_fine():
    d = doc(amounts={"amount_due": amount("$2,410.50"), "account_balance": amount("$2,410.50")})
    assert triage(d, fields()).action == CONTINUE


def test_missing_amount_asks_for_a_retake_of_that_area():
    t = triage(doc(obscured_fields=["amount_due"]), fields(amount_due=None))
    assert t.action == "retake_area" and t.params == {"field": "amount_due"}
    assert "amount_due" in t.confirm


def test_washed_out_amount_asks_for_a_retake():
    f = fields()
    f["amount_due"] = f["amount_due"].model_copy(update={"confidence": 0.3})
    t = triage(doc(obscured_fields=["amount_due"]), f)
    assert t.action == "retake_area"


def test_amount_read_with_confidence_despite_glare_continues():
    t = triage(doc(obscured_fields=["amount_due"]), fields())
    assert t.action == CONTINUE


def test_unreadable_photo_goes_to_retake_or_type():
    t = triage(doc(), fields(amount_due=None, service_date=None, account_number=None), unreadable=True)
    assert t.action == "unreadable" and t.holds_values


# ---------- notes shown on the "what we found" step ----------

def test_rotation_is_noted():
    assert "rotated" in triage(doc(), fields(), rotation=180).notes


def test_itemized_statement_says_which_line_it_used():
    d = doc(doc_type="itemized_statement", amounts={"amount_due": amount("$3,505.15", quote="PATIENT BALANCE $3,505.15")})
    t = triage(d, fields(amount_due="$3,505.15"))
    assert t.action == CONTINUE and "itemized_line" in t.notes
    assert t.params["amount_quote"] == "PATIENT BALANCE $3,505.15"


def test_other_language_is_noted():
    assert "other_language" in triage(doc(language="es"), fields()).notes


def test_holding_actions_are_exactly_the_ones_that_stop_the_flow():
    assert HOLDING_ACTIONS == {"not_medical", "insurance_eob", "add_page", "pick_account", "ask_full_balance", "unreadable"}


def test_to_dict_is_json_friendly():
    import json

    out = triage(doc(doc_type="summary_statement"), fields(), rotation=90).to_dict()
    assert json.loads(json.dumps(out))["action"] == "request_itemized"
    assert set(out) == {"action", "holds_values", "doc_type", "params", "notes", "confirm", "reasons"}
