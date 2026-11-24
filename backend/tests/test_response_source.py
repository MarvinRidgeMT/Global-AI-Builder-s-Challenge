"""Rubric R1 (honest demo): every response built from AI output says whether that output is live or saved.

`source` is "live" (the AI read it just now, or no AI was involved) or "cache" (a saved reading was reused), and
`cached` names what was reused: "sample_bill" (demo mode) or "saved_policy" (a curated hospital, read once and
checked). The front end's badge reads these fields; it never guesses from an env var.
"""

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend import app as app_module
from backend import demo_mode


client = TestClient(app_module.app)
POLICY = Path(__file__).resolve().parents[2] / "data" / "policies" / "usa-health-al.pdf"
HOUSEHOLD = {"household_size": 2, "annual_income": 20000, "state": "AL"}


def test_cached_sample_bill_says_cache(monkeypatch, tmp_path):
    data = b"%PDF-1.4 sample bill"
    (tmp_path / f"{hashlib.sha256(data).hexdigest()}.json").write_text(json.dumps({"fields": {}, "fields_to_confirm": []}))
    monkeypatch.setattr(demo_mode, "BILL_CACHE_DIR", tmp_path)
    monkeypatch.setenv("BILL_CACHE_ONLY", "1")
    body = client.post("/api/bill/read", files={"file": ("b.pdf", data, "application/pdf")}).json()
    assert body["source"] == "cache" and body["cached"] == ["sample_bill"]


def test_live_bill_read_says_live(monkeypatch):
    monkeypatch.delenv("BILL_CACHE_ONLY", raising=False)

    class Fake:
        def to_dict(self):
            return {"fields": {}, "fields_to_confirm": []}

    monkeypatch.setattr(app_module.bill_reader, "read_bill", lambda data, ctype, client=None: Fake())
    body = client.post("/api/bill/read", files={"file": ("b.pdf", b"%PDF-1.4 x", "application/pdf")}).json()
    assert body["source"] == "live" and body["cached"] == []


def test_curated_policy_says_saved_policy(monkeypatch):
    monkeypatch.setattr(app_module, "read_policy", lambda *a, **k: (_ for _ in ()).throw(AssertionError("model called")))
    body = client.post("/api/policy/read", files={"file": ("p.pdf", POLICY.read_bytes(), "application/pdf")}).json()
    assert body["source"] == "cache" and body["cached"] == ["saved_policy"]


def test_typed_in_limits_are_live():
    body = client.post("/api/policy/manual", json={"hospital_name": "Test Hospital", "state": "VT",
                                                    "free_max_percent": 250}).json()
    assert body["source"] == "live" and body["cached"] == []
    slug = body["data"]["slug"]
    elig = client.post("/api/eligibility", json={"hospital_slug": slug, **HOUSEHOLD}).json()
    assert elig["source"] == "live"


def test_eligibility_on_a_curated_hospital_says_saved_policy():
    body = client.post("/api/eligibility", json={"hospital_slug": "usa-health", **HOUSEHOLD}).json()
    assert body["source"] == "cache" and body["cached"] == ["saved_policy"]


def test_errors_and_plain_endpoints_have_no_source():
    assert "source" not in client.get("/api/health").json()


def test_packet_header_says_where_the_policy_came_from():
    elig = client.post("/api/eligibility", json={"hospital_slug": "usa-health", **HOUSEHOLD}).json()["data"]
    resp = client.post("/api/packet", json={
        "hospital_slug": "usa-health", **{k: HOUSEHOLD[k] for k in ("household_size", "annual_income")},
        "bill": {"hospital_name": "USA Health", "account_number": "A-1", "amount_due": "$100.00", "service_date": "2026-10-01"},
        "eligibility": {"status": elig["status"], "percent_of_fpl": elig["percent_of_fpl"], "quote": "q", "page": 1},
        "lang": "en"})
    assert resp.status_code == 200, resp.text
    assert resp.headers["x-billback-source"] == "cache"
