"""Bill reader, week 2: the `document` block, triage in the response, orientation, Spanish dates."""

import json
from pathlib import Path

import pytest
from PIL import Image
import io

from backend.bill_reader import reader, validate
from backend.bill_reader.orientation import detect_rotation
from backend.tests.test_bill_reader import BILLS, FakeClient, model_json

REPO = Path(__file__).resolve().parents[2]
MESSY = REPO / "eval" / "data" / "messy"


def with_document(base: str, **document) -> str:
    out = json.loads(base)
    out["document"] = {"doc_type": "hospital_bill", "doc_type_confidence": 0.95, **document}
    return json.dumps(out)


def pdf_bill(payload: str):
    return reader.read_bill((BILLS / "bill_a_text.pdf").read_bytes(), "application/pdf", client=FakeClient(payload))


@pytest.mark.parametrize("text,iso", [("14 de agosto de 2026", "2026-08-14"), ("3 de marzo, 2026", "2026-03-03"),
                                      ("14 ago 2026", "2026-08-14"), ("1 de septiembre de 2026", "2026-09-01"),
                                      ("1 de setiembre de 2026", "2026-09-01"), ("14 de agosto", None)])
def test_spanish_service_dates(text, iso):
    assert validate.parse_service_date(text) == iso


def test_output_without_document_block_triages_as_an_ordinary_bill():
    res = pdf_bill(model_json())
    out = res.to_dict()
    assert out["triage"]["action"] == "continue"
    assert out["document"]["doc_type"] == "unknown"
    assert out["fields_to_confirm"] == []


def test_document_amounts_are_normalized_to_cents():
    payload = with_document(model_json(), amounts={"amount_due": {"value": "$1,234.56", "confidence": 0.9, "quote": "x"},
                                                   "account_balance": {"value": "$2,000.00", "confidence": 0.9, "quote": "y"}})
    res = pdf_bill(payload)
    assert res.document.amounts.amount_due.normalized == 123456
    assert res.document.amounts.account_balance.normalized == 200000
    out = res.to_dict()
    assert out["triage"]["action"] == "confirm_amount"
    assert "amount_due" in out["fields_to_confirm"]  # triage adds it even at 0.95


def test_page_two_is_not_called_unreadable():
    blank = {"value": "", "confidence": 0.0, "note": "not on this page"}
    payload = with_document(model_json(hospital_name=blank, hospital_address=blank, service_date=blank),
                            page_label="Page 2 of 2", has_hospital_header=False)
    out = pdf_bill(payload).to_dict()
    assert out["triage"]["action"] == "add_page"
    assert out["unreadable"] is False


def test_patient_names_in_document_block_are_dropped():
    payload = with_document(model_json(), accounts=[{"account_number": "A-1001", "service_date": "", "amount": "$1.00",
                                                     "quote": "", "patient": "Testy McTestface"}],
                            patient_name="Testy McTestface")
    dumped = json.dumps(pdf_bill(payload).to_dict())
    assert "Testy" not in dumped


def test_upside_down_photo_is_turned_before_the_model_sees_it():
    client = FakeClient(model_json())
    res = reader.read_bill((MESSY / "messy_05_upside_down.jpg").read_bytes(), "image/jpeg", client=client)
    assert res.rotation.degrees == 180
    sent = Image.open(io.BytesIO(client.prompts[0].images[0].data))
    assert detect_rotation(sent).degrees == 0
    out = res.to_dict()
    assert out["rotation"]["degrees"] == 180 and "rotated" in out["triage"]["notes"]


def test_upright_photo_is_not_turned():
    client = FakeClient(model_json())
    res = reader.read_bill((REPO / "sample_bills" / "bill_01_clean.jpg").read_bytes(), "image/jpeg", client=client)
    assert res.rotation.degrees == 0 and res.rotation.checked
