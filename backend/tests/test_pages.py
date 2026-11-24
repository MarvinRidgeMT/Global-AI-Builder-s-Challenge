"""Multi-page uploads (week-2 brief 2b): each page is read on its own, plain code merges with page provenance."""

from __future__ import annotations

import io
import json
import threading
from pathlib import Path

import pytest
from PIL import Image

from backend.bill_reader import pages
from backend.policy_reader.llm_clients import ModelResult
from backend.tests.test_bill_reader import model_json

REPO = Path(__file__).resolve().parents[2]
BLANK = {"value": "", "confidence": 0.0, "note": "not on this page"}


def page_json(*, document: dict | None = None, **fields) -> str:
    out = json.loads(model_json(**fields))
    out["document"] = {"doc_type": "hospital_bill", "doc_type_confidence": 0.95, **(document or {})}
    return json.dumps(out)


PAGE1 = page_json(amount_due=BLANK, document={"page_label": "Page 1 of 2"})
PAGE2 = page_json(hospital_name=BLANK, hospital_address=BLANK, service_date=BLANK,
                  document={"page_label": "Page 2 of 2", "has_hospital_header": False})


class PagedClient:
    """Answers by image size, so each page gets its own reply whatever order the threads run in."""

    def __init__(self, by_width: dict[int, str]):
        self.by_width = by_width
        self.calls = 0
        self.lock = threading.Lock()

    def generate(self, prompt):
        with self.lock:
            self.calls += 1
        width = Image.open(io.BytesIO(prompt.images[0].data)).width
        return ModelResult(text=self.by_width[width], input_tokens=1000, output_tokens=200, seconds=0.01,
                           model="fake-model")


def photo(width: int) -> bytes:
    """A blank page of a given width (the fake client keys replies on it). Too plain to be rotated."""
    buf = io.BytesIO()
    Image.new("RGB", (width, int(width * 1.3)), "white").save(buf, format="JPEG")
    return buf.getvalue()


def read(*replies: str) -> pages.MergedBill:
    widths = [800 + 10 * i for i in range(len(replies))]
    client = PagedClient(dict(zip(widths, replies)))
    return pages.read_pages([(photo(w), "image/jpeg") for w in widths], client=client)


def test_two_pages_merge_with_the_page_each_field_came_from():
    merged = read(PAGE1, PAGE2)
    assert merged.fields["hospital_name"].value == "SAMPLE GENERAL HOSPITAL (FICTIONAL)"
    assert merged.fields["amount_due"].normalized == 123456
    assert merged.field_pages["hospital_name"] == [1]
    assert merged.field_pages["amount_due"] == [2]
    assert merged.field_pages["account_number"] == [1, 2]
    out = merged.to_dict()
    assert out["triage"]["action"] == "continue"
    assert out["pages"]["count"] == 2 and out["pages"]["labels"] == ["Page 1 of 2", "Page 2 of 2"]
    assert out["fields_to_confirm"] == []


def test_pages_that_disagree_go_to_the_patient():
    other = page_json(account_number={"value": "ZZ-TEST-0002", "confidence": 0.9, "note": ""},
                      document={"page_label": "Page 2 of 2"})
    merged = read(PAGE1, other)
    assert [c["value"] for c in merged.conflicts["account_number"]] == ["ZZ-TEST-0001", "ZZ-TEST-0002"]
    assert [c["page"] for c in merged.conflicts["account_number"]] == [1, 2]
    assert "account_number" in merged.to_dict()["fields_to_confirm"]
    assert merged.fields["account_number"].confidence <= 0.5


def test_same_amount_written_differently_is_not_a_conflict():
    p2 = page_json(amount_due={"value": "$1234.56", "confidence": 0.9, "note": ""}, document={"page_label": "Page 2 of 2"})
    merged = read(page_json(document={"page_label": "Page 1 of 2"}), p2)
    assert "amount_due" not in merged.conflicts
    assert merged.field_pages["amount_due"] == [1, 2]


def test_page_two_alone_asks_for_page_one():
    out = read(PAGE2).to_dict()
    assert out["triage"]["action"] == "add_page"
    assert out["triage"]["params"]["missing_pages"] == [1]
    assert out["unreadable"] is False


def test_a_field_obscured_on_one_page_but_read_on_another_is_not_obscured():
    p1 = page_json(amount_due=BLANK, document={"page_label": "Page 1 of 2", "obscured_fields": ["amount_due"]})
    merged = read(p1, PAGE2)
    assert merged.document.obscured_fields == []


def test_document_type_comes_from_the_most_confident_page():
    p2 = page_json(document={"doc_type": "unknown", "doc_type_confidence": 0.2})
    assert read(PAGE1, p2).document.doc_type == "hospital_bill"


def test_cost_and_tokens_add_up_across_pages():
    merged = read(PAGE1, PAGE2)
    assert merged.input_tokens == 2000 and merged.output_tokens == 400


def test_one_file_is_just_a_one_page_read():
    merged = read(page_json())
    assert merged.to_dict()["pages"]["count"] == 1
    assert merged.field_pages["amount_due"] == [1]


def test_more_than_four_files_is_refused():
    with pytest.raises(pages.BillReadError):
        pages.read_pages([(photo(800), "image/jpeg")] * 5, client=PagedClient({}))


def test_no_files_is_refused():
    with pytest.raises(pages.BillReadError):
        pages.read_pages([], client=PagedClient({}))


def test_text_pdf_with_a_page_too_short_to_split_is_sent_whole(tmp_path):
    """A scanned page inside a text PDF would be dropped by a page-by-page text read; send the whole PDF instead."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    path = tmp_path / "mixed.pdf"
    c = canvas.Canvas(str(path), pagesize=letter)
    c.drawString(72, 700, "SAMPLE GENERAL HOSPITAL (FICTIONAL)  100 Example Way, Springfield, OH 45501  Page 1 of 3")
    c.showPage()
    c.drawString(72, 700, "Account ZZ-TEST-0001   Page 2 of 3   charges continued on the next page")
    c.showPage()
    c.drawString(72, 700, "p3")  # a scan in real life: almost no text layer
    c.save()

    class WholeClient:
        def __init__(self):
            self.prompts = []

        def generate(self, prompt):
            self.prompts.append(prompt)
            return ModelResult(text=page_json(), input_tokens=10, output_tokens=10, seconds=0.0, model="fake-model")

    client = WholeClient()
    merged = pages.read_pages([(path.read_bytes(), "application/pdf")], client=client)
    assert len(client.prompts) == 1
    assert merged.to_dict()["pages"]["count"] == 1


def test_multi_page_text_pdf_is_read_page_by_page(tmp_path):
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    path = tmp_path / "two.pdf"
    c = canvas.Canvas(str(path), pagesize=letter)
    c.drawString(72, 700, "SAMPLE GENERAL HOSPITAL (FICTIONAL)  100 Example Way, Springfield, OH 45501  Page 1 of 2")
    c.drawString(72, 680, "Account ZZ-TEST-0001   Date of service 03/14/2026")
    c.showPage()
    c.drawString(72, 700, "Account ZZ-TEST-0001   Page 2 of 2   AMOUNT DUE $1,234.56")
    c.save()

    class TextClient:
        def __init__(self):
            self.texts = []

        def generate(self, prompt):
            self.texts.append(prompt.policy_text)
            reply = PAGE1 if "Page 1 of 2" in prompt.policy_text else PAGE2
            return ModelResult(text=reply, input_tokens=10, output_tokens=10, seconds=0.0, model="fake-model")

    client = TextClient()
    merged = pages.read_pages([(path.read_bytes(), "application/pdf")], client=client)
    assert len(client.texts) == 2
    assert merged.field_pages["amount_due"] == [2]
    assert merged.to_dict()["triage"]["action"] == "continue"


# ---------- API ----------

def test_api_reads_several_pages_as_one_document(monkeypatch):
    from fastapi.testclient import TestClient

    from backend import app as app_module
    from backend.bill_reader import reader

    widths = [800, 810]
    monkeypatch.setattr(reader, "default_client", lambda: PagedClient(dict(zip(widths, [PAGE1, PAGE2]))))
    files = [("files", (f"p{i}.jpg", photo(w), "image/jpeg")) for i, w in enumerate(widths, 1)]
    resp = TestClient(app_module.app).post("/api/bill/read", files=files)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["pages"]["count"] == 2 and data["pages"]["field_pages"]["amount_due"] == [2]
    assert data["triage"]["action"] == "continue"


def test_api_refuses_five_pages():
    from fastapi.testclient import TestClient

    from backend import app as app_module

    files = [("files", (f"p{i}.jpg", photo(800), "image/jpeg")) for i in range(5)]
    resp = TestClient(app_module.app).post("/api/bill/read", files=files)
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file"


def test_api_without_a_file_says_what_to_add():
    from fastapi.testclient import TestClient

    from backend import app as app_module

    resp = TestClient(app_module.app).post("/api/bill/read", data={"x": "1"})
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file"


def test_demo_cache_key_is_the_file_hash_for_one_page():
    import hashlib

    from backend import demo_mode

    assert demo_mode.upload_key([b"abc"]) == hashlib.sha256(b"abc").hexdigest()
    assert demo_mode.upload_key([b"a", b"b"]) != demo_mode.upload_key([b"b", b"a"])
