"""S4: daily AI budget + kill switch. When either trips, AI reads pause (ai_paused) and the app falls back to saved
sample results and manual entry. No model is called in these tests."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import demo_mode, rate_limit, spend
from backend.bill_reader import reader as bill_reader
from backend.tests.pdf_factory import make_pdf

client = TestClient(app_module.app)
# The file behind the UI's "Try a sample bill" button (frontend/components/flow/UploadStep.tsx SAMPLE_URL).
UI_SAMPLE = Path(__file__).resolve().parents[2] / "frontend" / "public" / "samples" / "sample-bill.jpg"


def _sample_upload_bytes() -> bytes:
    data = UI_SAMPLE.read_bytes()
    assert demo_mode.cached_bill(hashlib.sha256(data).hexdigest()) is not None, "the UI sample has a saved reading"
    return data


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch):
    spend.reset()
    rate_limit.reset()
    for var in ("AI_KILL_SWITCH", "DAILY_AI_BUDGET_USD", "BILL_CACHE_ONLY", "DEMO_CACHE_ONLY"):
        monkeypatch.delenv(var, raising=False)
    yield
    spend.reset()


@pytest.fixture()
def no_model(monkeypatch: pytest.MonkeyPatch):
    """Fail loudly if anything reaches a model while AI is paused."""
    def boom(*_a, **_k):
        raise AssertionError("a model was called while AI is paused")

    monkeypatch.setattr(bill_reader, "read_bill", boom)
    monkeypatch.setattr(app_module, "read_policy", boom)
    monkeypatch.setattr(app_module, "read_policy_text", boom)
    monkeypatch.setattr(app_module.eob_reader, "read_eob", boom)


# ---- the ledger ----

def test_reserve_then_settle_counts_the_real_cost(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "1.00")
    res = spend.reserve("bill_read")
    assert spend.status()["spent_usd"] == pytest.approx(spend.RESERVE_USD["bill_read"])
    spend.settle(res, "claude-sonnet-5-5", 1_000_000, 0)  # $2.00 at $2 / 1M input
    assert spend.status()["spent_usd"] == pytest.approx(2.00)


def test_failed_call_keeps_its_reservation(monkeypatch: pytest.MonkeyPatch):
    """A read that errors out still cost something: the estimate stays on the ledger."""
    spend.reserve("policy_read")
    assert spend.status()["spent_usd"] == pytest.approx(spend.RESERVE_USD["policy_read"])


def test_unknown_model_price_keeps_the_estimate():
    res = spend.reserve("bill_read")
    spend.settle(res, "some-unpriced-model", 10, 10)
    assert spend.status()["spent_usd"] == pytest.approx(spend.RESERVE_USD["bill_read"])


def test_budget_trips_once_spent(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0.05")
    spend.settle(spend.reserve("bill_read"), "claude-sonnet-5-5", 25_000, 0)  # $0.05
    assert spend.paused_reason() == "budget"
    with pytest.raises(spend.AiPaused):
        spend.reserve("bill_read")


def test_a_call_that_would_go_over_the_budget_is_refused(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0.05")
    spend.reserve("bill_read")  # $0.02 reserved
    with pytest.raises(spend.AiPaused):
        spend.reserve("policy_read")  # + $0.06 > $0.05


def test_budget_resets_each_utc_day(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0.04")  # exactly one bill read's worst-case hold
    day = {"d": "2026-11-24"}
    monkeypatch.setattr(spend, "_today", lambda: day["d"])
    spend.settle(spend.reserve("bill_read"), "claude-sonnet-5-5", 20_000, 0)  # $0.04
    assert spend.paused_reason() == "budget"
    day["d"] = "2026-11-25"
    assert spend.paused_reason() is None


def test_kill_switch_pauses_regardless_of_budget(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    assert spend.paused_reason() == "kill_switch"
    with pytest.raises(spend.AiPaused):
        spend.reserve("bill_read")


@pytest.mark.parametrize("value,expected", [("", spend.DEFAULT_DAILY_BUDGET_USD), ("2.5", 2.5),
                                            ("oops", spend.DEFAULT_DAILY_BUDGET_USD), ("-1", 0.0), ("0", 0.0)])
def test_budget_env_parsing(monkeypatch: pytest.MonkeyPatch, value: str, expected: float):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", value)
    assert spend.budget_usd() == expected


def test_zero_budget_pauses_ai(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0")
    assert spend.paused_reason() == "budget"


# ---- the API while paused ----

@pytest.mark.parametrize("reason_env", [{"AI_KILL_SWITCH": "1"}, {"DAILY_AI_BUDGET_USD": "0"}])
def test_unknown_bill_gets_ai_paused_and_no_model_call(monkeypatch: pytest.MonkeyPatch, no_model, reason_env):
    for k, v in reason_env.items():
        monkeypatch.setenv(k, v)
    resp = client.post("/api/bill/read", files={"file": ("b.pdf", make_pdf(["Bill"]), "application/pdf")})
    assert resp.status_code == 503
    assert resp.json()["code"] == "ai_paused"


def test_sample_bill_still_works_while_paused(monkeypatch: pytest.MonkeyPatch, no_model):
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    data = _sample_upload_bytes()
    resp = client.post("/api/bill/read", files={"file": ("sample.jpg", data, "image/jpeg")})
    assert resp.status_code == 200 and resp.json()["source"] == "cache"
    body = resp.json()["data"]
    assert body["cached"] is True and body["ai_paused"] is True


def test_policy_read_paused_but_curated_policies_still_served(monkeypatch: pytest.MonkeyPatch, no_model):
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    resp = client.post("/api/policy/read", files={"file": ("p.pdf", make_pdf(["Financial assistance"] * 3),
                                                            "application/pdf")})
    assert resp.status_code == 503 and resp.json()["code"] == "ai_paused"
    curated_pdf = next(iter(sorted(__import__("pathlib").Path("data/policies").glob("*.pdf")))).read_bytes()
    ok = client.post("/api/policy/read", files={"file": ("p.pdf", curated_pdf, "application/pdf")})
    assert ok.status_code == 200 and ok.json()["data"]["source"] == "curated"


def test_manual_entry_and_eligibility_work_while_paused(monkeypatch: pytest.MonkeyPatch, no_model):
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    resp = client.post("/api/policy/manual", json={"hospital_name": "X Hospital", "state": "OH",
                                                    "free_max_percent": 200})
    assert resp.status_code == 200


def test_eob_read_paused(monkeypatch: pytest.MonkeyPatch, no_model):
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    resp = client.post("/api/eob/read", files={"file": ("e.pdf", make_pdf(["EOB"]), "application/pdf")})
    assert resp.status_code == 503 and resp.json()["code"] == "ai_paused"


def test_config_tells_the_ui(monkeypatch: pytest.MonkeyPatch):
    assert client.get("/api/config").json()["data"]["ai_paused"] is False
    monkeypatch.setenv("AI_KILL_SWITCH", "1")
    assert client.get("/api/config").json()["data"]["ai_paused"] is True


def test_successful_read_is_recorded(monkeypatch: pytest.MonkeyPatch):
    class Fake:
        input_tokens, output_tokens, model = 10_000, 1_000, "claude-sonnet-5-5"

        def to_dict(self):
            return {"fields": {}, "fields_to_confirm": []}

    monkeypatch.setattr(bill_reader, "read_bill", lambda *_a, **_k: Fake())
    resp = client.post("/api/bill/read", files={"file": ("b.pdf", make_pdf(["Bill"]), "application/pdf")})
    assert resp.status_code == 200
    assert spend.status()["spent_usd"] == pytest.approx(10_000 / 1e6 * 2 + 1_000 / 1e6 * 10)


# ---- review fixes: junk uploads must not spend; the reserve covers the worst case ----

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


@pytest.mark.parametrize("name,data,ctype,code", [
    ("empty.jpg", b"", "image/jpeg", "bad_file"),
    ("notes.txt", b"hello, this is not a bill at all", "image/jpeg", "bad_file"),  # type claimed, bytes say no
    ("fake.pdf", b"<html>not a pdf</html>", "application/pdf", "bad_file"),
    ("big.jpg", JPEG + b"\x00" * (bill_reader.MAX_BILL_BYTES + 1), "image/jpeg", "too_large"),
])
def test_junk_bill_uploads_are_refused_before_anything_is_reserved(no_model, name, data, ctype, code):
    resp = client.post("/api/bill/read", files={"file": (name, data, ctype)})
    assert resp.json()["code"] == code
    assert spend.status()["spent_usd"] == 0.0


@pytest.mark.parametrize("data,ctype", [(b"", "application/pdf"), (b"plain text", "application/pdf")])
def test_junk_insurance_uploads_are_refused_before_anything_is_reserved(no_model, data, ctype):
    resp = client.post("/api/eob/read", files={"file": ("e.pdf", data, ctype)})
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file"
    assert spend.status()["spent_usd"] == 0.0


def test_many_junk_uploads_never_pause_ai(no_model, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(rate_limit.LIMITS, "bill_read", (1000, 1.0))
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0.10")
    for _ in range(200):
        client.post("/api/bill/read", files={"file": ("x.jpg", b"", "image/jpeg")})
    assert spend.paused_reason() is None and spend.status()["spent_usd"] == 0.0


def test_reader_refusing_the_file_releases_the_reservation(monkeypatch: pytest.MonkeyPatch):
    """The file passed the cheap checks but the reader refused it before calling the model."""
    def refuse(*_a, **_k):
        raise bill_reader.BillReadError("could not open that PDF")

    monkeypatch.setattr(bill_reader, "read_bill", refuse)
    resp = client.post("/api/bill/read", files={"file": ("b.pdf", make_pdf(["Bill"]), "application/pdf")})
    assert resp.json()["code"] == "bad_file"
    assert spend.status()["spent_usd"] == 0.0


def test_insurance_reader_refusing_the_file_releases_the_reservation(monkeypatch: pytest.MonkeyPatch):
    def refuse(*_a, **_k):
        raise app_module.eob_reader.EobReadError("upload a photo or PDF of the insurance statement")

    monkeypatch.setattr(app_module.eob_reader, "read_eob", refuse)
    resp = client.post("/api/eob/read", files={"file": ("e.pdf", make_pdf(["EOB"]), "application/pdf")})
    assert resp.status_code == 400
    assert spend.status()["spent_usd"] == 0.0


def test_policy_document_error_releases_the_reservation(monkeypatch: pytest.MonkeyPatch):
    from backend.policy_reader.extract_text import DocumentError

    def refuse(*_a, **_k):
        raise DocumentError("that PDF is password-protected", "pdf_encrypted")

    monkeypatch.setattr(app_module, "read_policy", refuse)
    resp = client.post("/api/policy/read", files={"file": ("p.pdf", make_pdf(["Financial assistance"] * 3),
                                                            "application/pdf")})
    assert resp.json()["code"] == "pdf_encrypted"
    assert spend.status()["spent_usd"] == 0.0


def test_model_failure_keeps_the_worst_case_reservation(monkeypatch: pytest.MonkeyPatch):
    """The model was called (maybe twice) and failed: we don't know the tokens, so the worst case stays."""
    def invalid(*_a, **_k):
        raise app_module.PolicyReaderError("model output invalid after retry")

    monkeypatch.setattr(bill_reader, "read_bill", invalid)
    client.post("/api/bill/read", files={"file": ("b.pdf", make_pdf(["Bill"]), "application/pdf")})
    assert spend.status()["spent_usd"] == pytest.approx(spend.RESERVE_USD["bill_read"])


def test_release_is_exact_and_never_negative():
    res = spend.reserve("policy_read")
    spend.release(res)
    spend.release(res)  # twice: still zero, never below
    assert spend.status()["spent_usd"] == 0.0


def test_reserve_covers_every_model_call_a_read_can_make():
    for kind, per_call in spend.PER_CALL_UPPER_USD.items():
        assert spend.RESERVE_USD[kind] == pytest.approx(per_call * spend.MAX_MODEL_CALLS_PER_READ), kind
    assert spend.MAX_MODEL_CALLS_PER_READ == 2  # first answer + one schema-correction retry (all three readers)


def test_simulated_outage_reserves_nothing(monkeypatch: pytest.MonkeyPatch):
    """?simulate=ai_down (DEMO_TRIGGERS=1) runs a fake client: no real model call, so no spend."""
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    client.post("/api/bill/read?simulate=ai_down",
                files={"file": ("b.pdf", make_pdf(["Bill"]), "application/pdf")})
    assert spend.status()["spent_usd"] == 0.0


# ---- review fix: the insurance reader respects demo mode and the retry budget ----

def test_insurance_read_is_refused_in_bill_cache_only_demo_mode(no_model, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BILL_CACHE_ONLY", "1")
    resp = client.post("/api/eob/read", files={"file": ("e.pdf", make_pdf(["EOB"]), "application/pdf")})
    assert resp.status_code == 409 and resp.json()["code"] == "demo_only"


def test_insurance_reader_retries_then_reports_ai_unavailable(monkeypatch: pytest.MonkeyPatch):
    from backend import llm_retry
    from backend.policy_reader.llm_clients import TransientModelError

    class Down:
        calls = 0

        def generate(self, prompt, timeout=None):  # noqa: ANN001 - test double
            Down.calls += 1
            raise TransientModelError("overloaded")

    monkeypatch.setattr(llm_retry, "BASE_DELAY_S", 0.0)
    monkeypatch.setattr(app_module.eob_reader, "default_client", lambda: Down())
    resp = client.post("/api/eob/read", files={"file": ("e.pdf", make_pdf(["EOB statement " * 20]),
                                                         "application/pdf")})
    assert resp.status_code == 503 and resp.json()["code"] == "ai_unavailable"
    assert Down.calls == llm_retry.MAX_TRIES


def test_ledger_has_no_patient_data():
    spend.settle(spend.reserve("bill_read"), "claude-sonnet-5-5", 100, 100)
    assert set(spend.status()) == {"day", "spent_usd", "budget_usd", "paused", "reason"}
