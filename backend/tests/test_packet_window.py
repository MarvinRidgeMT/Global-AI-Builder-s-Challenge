"""The packet's deadline line: the policy's own application window when it was read with confidence, else (or also,
when the policy gives fewer days) the federal minimum: 240 days after the first post-discharge bill,
26 CFR 1.501(r)-1(b)(3)."""

import io

import pdfplumber
import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import packet
from backend.policy_reader.schema import ApplicationWindow, Evidence

client = TestClient(app_module.app)
BILL = {"hospital_name": "Example Hospital", "amount_due": "$100.00", "service_date": "2026-08-14"}


def _text(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        return " ".join(" ".join((page.extract_text() or "").split()) for page in doc.pages)


def _build(window, lang="en") -> str:
    return _text(packet.build_packet(bill=BILL, hospital_name="Example Hospital", household_size=2, annual_income=20000,
                                     percent_of_fpl=92.4, fpl_year=2026, quote="", page=None, source_url=None,
                                     how_to_apply=None, lang=lang, application_window=window))


def _window(days, counted_from, confidence=0.9, status="stated", verified=True):
    return ApplicationWindow(days=days, counted_from=counted_from,
                             evidence=Evidence(quote="apply within the period", page=3, confidence=confidence,
                                               status=status, verified=verified))


def test_no_window_read_gives_the_federal_240_day_line():
    text = _build(None)
    assert "at least 240 days" in text and "26 CFR 1.501(r)-1(b)(3)" in text


def test_confident_policy_window_is_used_and_federal_line_dropped_when_policy_is_longer():
    text = _build(_window(365, "first_post_discharge_billing_statement"))
    assert "365 days" in text and "Example Hospital" in text
    assert "26 CFR" not in text


def test_policy_shorter_than_240_also_shows_the_federal_minimum():
    text = _build(_window(90, "other"))
    assert "90 days" in text and "at least 240 days" in text


@pytest.mark.parametrize("kw", [dict(confidence=0.6), dict(status="unclear"), dict(verified=False)])
def test_unsure_policy_window_falls_back_to_the_federal_line(kw):
    text = _build(_window(365, "date_of_service", **kw))
    assert "365 days" not in text and "at least 240 days" in text


def test_spanish_line():
    assert "al menos 240 días" in _build(None, lang="es")
    assert "365 días" in _build(_window(365, "date_of_service"), lang="es")


def test_endpoint_uses_the_cached_policy_window():
    body = {"bill": {"hospital_name": "Fort HealthCare", "amount_due": "$389.10", "service_date": "Feb 2, 2026"},
            "hospital_slug": "fort-healthcare-inc", "household_size": 3, "annual_income": 30000,
            "eligibility": {"status": "likely_free", "percent_of_fpl": 110.2, "quote": "q", "page": 1, "fpl_year": 2026}}
    resp = client.post("/api/packet", json=body)
    assert resp.status_code == 200
    assert "240 days" in _text(resp.content)
