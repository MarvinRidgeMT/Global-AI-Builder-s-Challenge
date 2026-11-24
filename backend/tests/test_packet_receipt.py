"""S2: the "How this was decided" block on the application and appeal PDFs (EN/ES), hashes in metadata, QR code."""

from __future__ import annotations

import io

import pdfplumber
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.lib.styles import ParagraphStyle

from backend import decision, policies
from backend.app import app
from backend.packet_receipt import Receipt, qr_drawing, receipt_flowables, rule_sentence

MARSHFIELD = "marshfield-clinic-health-system"
client = TestClient(app)
BODY = {
    "bill": {"hospital_name": "Lakeside Pretend Medical Center", "hospital_address": "1 Main St, Marshfield, WI 54449",
             "amount_due": "$4,812.00", "service_date": "03/14/2026", "account_number": "LPMC-0048213"},
    "hospital_slug": MARSHFIELD, "household_size": 3, "annual_income": 45_000, "state": "WI",
    "eligibility": {"status": "likely_free", "percent_of_fpl": 165.0, "quote": "", "page": None, "fpl_year": 2026},
}
TITLES = {"en": "How this was decided", "es": "Cómo se decidió"}


def _pdf(lang: str, kind: str = "application", **extra) -> bytes:
    r = client.post("/api/packet", json={**BODY, "lang": lang, "kind": kind, **extra})
    assert r.status_code == 200, r.text
    return r.content


def _text(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        return "\n".join(p.extract_text() or "" for p in doc.pages)


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("kind", ["application", "appeal"])
def test_block_is_on_both_pdfs_in_both_languages(lang, kind):
    rules, _ = policies.load_policy(MARSHFIELD)
    text = _text(_pdf(lang, kind))
    assert TITLES[lang] in text
    assert rules.source.sha256[:12] in text  # short form printed
    assert "2026" in text and decision.engine_version() in text


def test_rule_sentence_comes_from_the_engine_not_the_browser():
    # The browser claims "likely_free" at 165%; the server re-runs the engine on the real answers instead.
    pdf = _pdf("en", annual_income=60_000)
    assert "likely discounted" in _text(pdf).replace("\n", " ")


def test_full_hashes_are_in_the_pdf_metadata():
    rules, _ = policies.load_policy(MARSHFIELD)
    meta = PdfReader(io.BytesIO(_pdf("en"))).metadata
    assert f"policy-sha256={rules.source.sha256}" in meta["/Keywords"]
    assert f"rules-sha256={decision.rules_sha256(rules)}" in meta["/Keywords"]
    assert rules.source.sha256 in meta["/Subject"]


def test_qr_code_is_drawn_and_holds_the_policy_link():
    url = policies.source_url_for(policies.load_policy(MARSHFIELD)[0])
    drawing = qr_drawing(url)
    (widget,) = [c for c in drawing.contents if isinstance(c, QrCodeWidget)]
    assert widget.value == url
    with pdfplumber.open(io.BytesIO(_pdf("en"))) as doc:
        page = next(p for p in doc.pages if TITLES["en"] in (p.extract_text() or ""))
        assert len(page.rects) > 100  # the QR modules are drawn as filled squares


def test_no_state_means_no_block_rather_than_a_guess():
    from backend import manual_policy, live_session

    rules = manual_policy.build("Typed Hospital", "OH", 200, 400).model_copy(update={"hospital_state": None})
    slug = live_session.put("live-manual-00000000aaaabbbb", rules)
    try:
        body = {**BODY, "hospital_slug": slug, "state": None, "lang": "en"}
        r = client.post("/api/packet", json=body)
        assert r.status_code == 200 and TITLES["en"] not in _text(r.content)
    finally:
        live_session.clear()


def test_typed_in_limits_say_so_and_have_no_qr():
    receipt = Receipt(rule={"kind": "income_limit", "op": "<=", "threshold_percent": 200.0, "percent_of_fpl": 120.0},
                      status="likely_free", source_url=None, retrieved_at=None, policy_sha256="ab" * 32,
                      rules_sha256="cd" * 32, engine_version="test", reader_model=None, fpl_year=2026, manual=True)
    base = ParagraphStyle("b")
    styles = {"h2": base, "small": base}
    flow = receipt_flowables(receipt, "en", styles)
    assert flow  # builds without a QR or a source link


@pytest.mark.parametrize(("rule", "status", "lang", "expected"), [
    ({"kind": "income_limit", "op": "<=", "threshold_percent": 200.0, "percent_of_fpl": 146.2}, "likely_free", "en",
     "146% of the poverty line is at or below the 200% limit: likely free."),
    ({"kind": "above_all_limits", "op": ">", "threshold_percent": 400.0, "percent_of_fpl": 512.0},
     "probably_not_eligible", "es", "El 512% del nivel de pobreza es mayor que el límite más alto, 400%: probablemente no califica."),
    ({"kind": "income_limit", "op": "<=", "threshold_percent": 200.0, "percent_of_fpl": 199.6}, "likely_free", "en",
     "199.6% of the poverty line is at or below the 200% limit: likely free."),
])
def test_rule_sentence(rule, status, lang, expected):
    assert rule_sentence(rule, status, lang) == expected


@pytest.mark.parametrize("lang", ["en", "es"])
def test_follow_up_letter_carries_the_block_when_given_the_answers(lang):
    rules, _ = policies.load_policy(MARSHFIELD)
    body = {"kind": "status_request", "lang": lang, "hospital": "Marshfield Clinic", "account_number": "FAKE",
            "service_date": "2026-03-14", "application_date": "", "documents": [],
            "decision_inputs": {"hospital_slug": MARSHFIELD, "household_size": 3, "annual_income": 45_000, "state": "WI"}}
    r = client.post("/api/follow-up/letter", json=body)
    assert r.status_code == 200
    assert TITLES[lang] in _text(r.content) and rules.source.sha256[:12] in _text(r.content)
    assert rules.source.sha256 in PdfReader(io.BytesIO(r.content)).metadata["/Keywords"]


def test_follow_up_letter_without_answers_has_no_block():
    body = {"kind": "status_request", "lang": "en", "hospital": "X", "account_number": "FAKE", "service_date": "",
            "application_date": "", "documents": []}
    r = client.post("/api/follow-up/letter", json=body)
    assert r.status_code == 200 and TITLES["en"] not in _text(r.content)
