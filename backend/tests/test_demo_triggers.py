"""Rubric R3: ?simulate=ai_down shows the real outage path on camera, and only when DEMO_TRIGGERS=1."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend import app as app_module
from backend import demo_triggers, llm_retry

client = TestClient(app_module.app)
BILL = Path(__file__).resolve().parents[2] / "eval" / "data" / "bills" / "bill_12_very_blurry.jpg"
POLICY = Path(__file__).resolve().parents[2] / "data" / "policies" / "usa-health-al.pdf"


def _bill(query: str = ""):
    return client.post(f"/api/bill/read{query}", files={"file": ("b.jpg", BILL.read_bytes(), "image/jpeg")})


def test_ai_down_runs_every_retry_then_says_ai_unavailable(monkeypatch):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    resp = _bill("?simulate=ai_down")
    body = resp.json()
    assert resp.status_code == 503 and body["code"] == "ai_unavailable"
    assert body["simulated"] is True and body["tries"] == llm_retry.MAX_TRIES  # the real retry loop ran


def test_ai_down_wins_over_the_demo_bill_cache(monkeypatch):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    monkeypatch.setenv("BILL_CACHE_ONLY", "1")
    assert _bill("?simulate=ai_down").json()["code"] == "ai_unavailable"


def test_trigger_is_ignored_when_off(monkeypatch):
    monkeypatch.delenv("DEMO_TRIGGERS", raising=False)
    called = []

    class Fake:
        def to_dict(self):
            return {"fields": {}, "fields_to_confirm": []}

    monkeypatch.setattr(app_module.bill_reader, "read_bill", lambda data, ctype, client=None: called.append(client) or Fake())
    assert _bill("?simulate=ai_down").status_code == 200
    assert called == [None]  # the real client, not the outage


def test_policy_read_ai_down_skips_the_saved_reading(monkeypatch):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    resp = client.post("/api/policy/read?simulate=ai_down", files={"file": ("p.pdf", POLICY.read_bytes(), "application/pdf")})
    assert resp.status_code == 503 and resp.json()["code"] == "ai_unavailable" and resp.json()["tries"] >= 1


def test_unknown_simulation_is_ignored(monkeypatch):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    assert demo_triggers.client_for("everything_down") is None
    assert demo_triggers.client_for(None) is None
