"""OCR as a second opinion on the numbers the AI read (money, dates, account numbers). Plain code, no AI."""

import pytest

from backend.bill_reader import second_opinion as so


def fields(**values):
    return {name: {"value": value} for name, value in values.items()}


def test_same_amount_written_differently_counts_as_two_readers_agreeing():
    out = so.compare({"amount_due": 481200}, {"amount_due": 0.98}, {"amount_due": "$4,812.00"})
    assert out["amount_due"] == {"ai": 481200, "ocr": "$4,812.00", "agree": True, "send_to_patient": False,
                                 "reason": "two_readers_agree"}


def test_ai_amount_in_dollars_string_agrees_too():
    assert so.compare({"amount_due": "4812.00"}, {"amount_due": 0.9}, {"amount_due": "$4,812.00"})["amount_due"]["agree"]


def test_confident_ai_value_that_ocr_reads_differently_goes_to_the_patient():
    out = so.compare({"amount_due": 481200}, {"amount_due": 0.97}, {"amount_due": "$4,812.09"})
    assert out["amount_due"]["agree"] is False
    assert out["amount_due"]["send_to_patient"] is True
    assert out["amount_due"]["reason"] == "readers_disagree"


def test_low_confidence_disagreement_was_already_going_to_the_patient():
    out = so.compare({"service_date": "2026-08-14"}, {"service_date": 0.6}, {"service_date": "08/17/2026"})
    assert out["service_date"]["agree"] is False
    assert out["service_date"]["send_to_patient"] is False  # not *newly* sent: under 0.8 the patient confirms anyway


@pytest.mark.parametrize("ai,ocr", [("2026-08-14", "08/14/2026"), ("2026-08-14", "Aug 14, 2026")])
def test_dates_agree_across_formats(ai, ocr):
    assert so.compare({"service_date": ai}, {"service_date": 0.95}, {"service_date": ocr})["service_date"]["agree"]


@pytest.mark.parametrize("ai,ocr,agree", [("UH-4471902", "UH 4471902", True), ("FH 7720-1145", "fh7720-1145", True),
                                          ("UH-4471902", "UH-4471908", False)])
def test_account_numbers_compare_letters_and_digits_only(ai, ocr, agree):
    out = so.compare({"account_number": ai}, {"account_number": 0.95}, {"account_number": ocr})
    assert out["account_number"]["agree"] is agree


def test_ocr_finding_nothing_is_no_opinion_not_a_disagreement():
    out = so.compare({"amount_due": 481200}, {"amount_due": 0.97}, {"amount_due": None})
    assert out["amount_due"] == {"ai": 481200, "ocr": None, "agree": None, "send_to_patient": False,
                                 "reason": "ocr_found_nothing"}


def test_ai_blank_and_ocr_value_is_shown_as_a_suggestion_but_not_used():
    out = so.compare({"amount_due": None}, {"amount_due": 0.2}, {"amount_due": "$12.00"})
    assert out["amount_due"]["agree"] is None and out["amount_due"]["reason"] == "ai_found_nothing"
    assert out["amount_due"]["send_to_patient"] is False  # a blank always goes to the patient already


def test_names_and_addresses_are_not_cross_checked():
    out = so.compare({"hospital_name": "USA Health", "amount_due": 100}, {"hospital_name": 0.9, "amount_due": 0.9},
                     {"hospital_name": "USA HEALTH", "amount_due": "$1.00"})
    assert set(out) == {"amount_due"}


def test_apply_is_a_no_op_when_the_flag_is_off(monkeypatch):
    monkeypatch.delenv("OCR_SECOND_OPINION", raising=False)
    payload = {"fields": {"amount_due": {"value": 100, "confidence": 0.9}}, "fields_to_confirm": []}
    assert so.apply(payload, b"anything") is payload


def test_apply_adds_disagreements_to_fields_to_confirm_without_changing_the_input(monkeypatch):
    monkeypatch.setenv("OCR_SECOND_OPINION", "1")
    monkeypatch.setattr(so, "ocr_available", lambda: True)
    monkeypatch.setattr(so, "_ocr_fields", lambda data: {"amount_due": "$4,812.09", "service_date": "08/14/2026",
                                                         "account_number": None})
    payload = {"fields": {"amount_due": {"value": 481200, "confidence": 0.97},
                          "service_date": {"value": "2026-08-14", "confidence": 0.97},
                          "account_number": {"value": "UH-1", "confidence": 0.97}},
               "fields_to_confirm": ["hospital_name"]}
    out = so.apply(payload, b"img")
    assert out["fields_to_confirm"] == ["hospital_name", "amount_due"]
    assert out["second_opinion"]["fields"]["service_date"]["reason"] == "two_readers_agree"
    assert out["second_opinion"]["method"] == "tesseract"
    assert payload["fields_to_confirm"] == ["hospital_name"] and "second_opinion" not in payload


def test_apply_reports_when_tesseract_is_missing(monkeypatch):
    monkeypatch.setenv("OCR_SECOND_OPINION", "1")
    monkeypatch.setattr(so, "ocr_available", lambda: False)
    out = so.apply({"fields": {}, "fields_to_confirm": []}, b"img")
    assert out["second_opinion"] == {"ran": False, "reason": "tesseract_not_installed"}


def test_apply_never_fails_the_bill_read_when_ocr_crashes(monkeypatch):
    monkeypatch.setenv("OCR_SECOND_OPINION", "1")
    monkeypatch.setattr(so, "ocr_available", lambda: True)

    def boom(data):
        raise RuntimeError("tesseract segfault")
    monkeypatch.setattr(so, "_ocr_fields", boom)
    out = so.apply({"fields": {}, "fields_to_confirm": ["amount_due"]}, b"img")
    assert out["fields_to_confirm"] == ["amount_due"]
    assert out["second_opinion"] == {"ran": False, "reason": "ocr_failed"}


# ---------- the eval's scoring (eval/ocr_second_opinion.py) ----------

@pytest.mark.parametrize("check,ai_right,conf,outcome", [
    ({"agree": True, "reason": "two_readers_agree"}, True, 0.95, "confirmed"),
    ({"agree": True, "reason": "two_readers_agree"}, False, 0.95, "missed_both_wrong"),
    ({"agree": False, "reason": "readers_disagree"}, False, 0.95, "ai_error_caught_new"),
    ({"agree": False, "reason": "readers_disagree"}, False, 0.50, "ai_error_caught_already_sent"),
    ({"agree": False, "reason": "readers_disagree"}, True, 0.95, "false_alarm_new"),
    ({"agree": False, "reason": "readers_disagree"}, True, 0.50, "false_alarm_already_sent"),
    ({"agree": None, "reason": "ocr_found_nothing"}, True, 0.95, "no_opinion_ocr_blank"),
    ({"agree": None, "reason": "ai_found_nothing"}, False, 0.10, "no_opinion_ai_blank"),
])
def test_eval_classifies_every_outcome(check, ai_right, conf, outcome):
    from eval.ocr_second_opinion import classify

    assert classify(check, ai_right, conf) == outcome


def test_eval_scores_against_the_truth_not_against_the_ai():
    from eval.ocr_second_opinion import score_bill

    truth = {"amount_due": "4812.00", "service_date": "2026-08-14", "account_number": "UH-4471902"}
    ai = {"fields": {"amount_due": 481209, "service_date": "2026-08-14", "account_number": "UH-4471902"},
          "confidence": {"amount_due": 0.97, "service_date": 0.97, "account_number": 0.97}}
    ocr = {"amount_due": "$4,812.00", "service_date": "08/14/2026", "account_number": "UH 4471902"}
    rows = {r["field"]: r for r in score_bill("b", ai, ocr, truth)}
    assert rows["amount_due"]["outcome"] == "ai_error_caught_new" and rows["amount_due"]["ocr_right"]
    assert rows["service_date"]["outcome"] == rows["account_number"]["outcome"] == "confirmed"
