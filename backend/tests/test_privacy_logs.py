"""S5: no patient value (bill fields, a name, income) appears in any log record, even at DEBUG.

The flow and the search live in eval/privacy_logs.py, which also writes eval/results/privacy_logs.json.
"""

from __future__ import annotations

import logging

import pytest

from eval import privacy_logs


@pytest.fixture(scope="module")
def result() -> dict:
    return privacy_logs.check()


def test_whole_flow_at_debug_logs_no_patient_value(result):
    assert result["leaks"] == [], result["leaks"]
    assert result["passed"] is True


def test_the_flow_really_ran_and_logs_were_captured(result):
    """A check that captured nothing would pass for the wrong reason."""
    statuses = {s["step"]: s["http_status"] for s in result["steps"]}
    assert statuses["bill photo read"] == 200
    assert statuses["bill text-PDF read (pdfplumber/pdfminer at DEBUG)"] == 200
    assert statuses["bill read: model busy once, then answers (retry path)"] == 200
    assert statuses["bill read: invalid output twice (schema-retry + error path)"] == 502
    assert statuses["bill read: refused file"] == 400
    assert statuses["insurance statement text-PDF read"] == 200
    assert statuses["insurance statement: invalid output twice"] == 502
    assert statuses["eligibility"] == 200 and statuses["eligibility: invalid input"] == 422
    assert statuses["application packet (EN)"] == 200 and statuses["appeal letter"] == 200
    assert result["log_records"] > 0
    assert "backend.llm_retry" in result["loggers_seen"]  # the retry warning was captured


def test_the_search_finds_a_planted_value():
    with privacy_logs.capture_all_logs() as logs:
        logging.getLogger("backend.test").debug("account %s", privacy_logs.PATIENT["account_number"])
    assert [leak["field"] for leak in privacy_logs.find_leaks(logs.lines)] == ["account_number"]


def test_root_level_is_restored_after_capture():
    root = logging.getLogger()
    before = root.level
    with privacy_logs.capture_all_logs():
        assert root.level == logging.DEBUG
    assert root.level == before


def _read_text_bill_pdf() -> None:
    """The bill reader's own text-PDF path."""
    from backend.bill_reader import reader as bill_reader

    bill_reader._pdf_text(privacy_logs._text_bill_pdf())


def test_pdf_parsers_would_leak_bill_text_at_debug_without_the_log_policy():
    """Why log_policy exists: pdfminer logs the tokens it parses, and a bill's tokens are patient data."""
    from backend.security import log_policy

    try:
        for name in log_policy.DOCUMENT_PARSER_LOGGERS:
            logging.getLogger(name).setLevel(logging.NOTSET)
        with privacy_logs.capture_all_logs() as logs:
            _read_text_bill_pdf()
        assert {leak["field"] for leak in privacy_logs.find_leaks(logs.lines)} >= {"patient_name", "account_number"}
    finally:
        log_policy.apply()
    with privacy_logs.capture_all_logs() as logs:
        _read_text_bill_pdf()
    assert privacy_logs.find_leaks(logs.lines) == []


def test_no_patient_value_is_ever_put_in_a_url():
    """Access logs record paths: every route that takes patient values takes them in the POST body."""
    from backend.app import app

    query_params = {
        route.path: [p.name for p in route.dependant.query_params]
        for route in app.routes if hasattr(route, "dependant")
    }
    patient_words = ("income", "amount", "account", "address", "name", "date")
    for path, params in query_params.items():
        assert not [p for p in params if any(w in p for w in patient_words)], (path, params)
