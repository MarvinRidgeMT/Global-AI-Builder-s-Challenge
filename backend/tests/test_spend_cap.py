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
    monkeypatch.setenv("DAILY_AI_BUDGET_USD", "0.02")
    day = {"d": "2026-11-24"}
    monkeypatch.setattr(spend, "_today", lambda: day["d"])
    spend.settle(spend.reserve("bill_read"), "claude-sonnet-5-5", 10_000, 0)  # $0.02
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


def test_ledger_has_no_patient_data():
    spend.settle(spend.reserve("bill_read"), "claude-sonnet-5-5", 100, 100)
    assert set(spend.status()) == {"day", "spent_usd", "budget_usd", "paused", "reason"}
