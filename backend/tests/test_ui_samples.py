"""The site's own sample bills ("Try a sample bill") are answered from their saved reading in every mode, with the
R1 disclosure (`source: cache`, `cached: ["sample_bill"]`), and never reach the model or the AI budget.
Every other upload, including the eval set in sample_bills/ that happens to have saved readings too, is read as before."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import demo_mode, rate_limit, spend
from backend.bill_reader import reader as bill_reader

REPO = Path(__file__).resolve().parents[2]
UI_SAMPLES = REPO / "frontend" / "public" / "samples"
client = TestClient(app_module.app)


@pytest.fixture(autouse=True)
def _live_mode(monkeypatch: pytest.MonkeyPatch):
    """Production-like: a key, no cache-only flags, AI not paused, triggers off."""
    for var in ("BILL_CACHE_ONLY", "DEMO_CACHE_ONLY", "AI_KILL_SWITCH", "DAILY_AI_BUDGET_USD", "DEMO_TRIGGERS"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-real-key")
    spend.reset()
    rate_limit.reset()
    yield
    spend.reset()


@pytest.fixture()
def reader_calls(monkeypatch: pytest.MonkeyPatch) -> list[bytes]:
    calls: list[bytes] = []

    def fake_read(data: bytes, *_a, **_k):
        calls.append(data)
        raise bill_reader.BillReadError("stopped by the test after reaching the reader")

    monkeypatch.setattr(bill_reader, "read_bill", fake_read)
    return calls


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_manifest_lists_exactly_the_ui_samples_that_have_a_saved_reading():
    manifest = json.loads(demo_mode.UI_SAMPLES_MANIFEST.read_text())
    on_disk = {p.name: _sha(p) for p in sorted(UI_SAMPLES.iterdir())
               if p.is_file() and demo_mode.cached_bill(_sha(p)) is not None}
    assert manifest["samples"] == on_disk, "rerun: python -m backend.demo_mode --write-ui-samples"
    assert {"sample-bill.jpg", "sample-bill-2.jpg"} <= set(on_disk)
    batch_dir = UI_SAMPLES / "batch"
    batch = {p.name: _sha(p) for p in sorted(batch_dir.iterdir()) if p.is_file() and demo_mode.cached_bill(_sha(p)) is not None}
    assert manifest["batch_samples"] == batch, "rerun: python -m backend.demo_mode --write-ui-samples"
    assert len(batch) == len([p for p in batch_dir.iterdir() if p.is_file()]), "every batch sample needs a saved reading"


BATCH_NAMES = sorted(p.name for p in (UI_SAMPLES / "batch").iterdir() if p.is_file())


@pytest.mark.parametrize("name", BATCH_NAMES)
def test_batch_sample_marked_by_the_site_is_served_from_its_saved_reading(name, reader_calls):
    data = (UI_SAMPLES / "batch" / name).read_bytes()
    kind = "application/pdf" if name.endswith(".pdf") else "image/jpeg"
    resp = client.post("/api/bill/read", params={"sample": "1"}, files={"file": (name, data, kind)})
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["cached"] == ["sample_bill"] and body["data"]["cached"] is True
    assert reader_calls == []


def test_batch_sample_without_the_site_mark_still_reaches_the_reader(reader_calls):
    """The same bytes as sample_bills/ (used by the evals): without ?sample=1 they go to the real reader."""
    data = (UI_SAMPLES / "batch" / "bill_01_clean.jpg").read_bytes()
    resp = client.post("/api/bill/read", files={"file": ("bill_01_clean.jpg", data, "image/jpeg")})
    assert resp.status_code == 400 and len(reader_calls) == 1


def test_sample_flag_does_not_unlock_other_uploads(reader_calls):
    resp = client.post("/api/bill/read", params={"sample": "1"},
                       files={"file": ("x.jpg", b"\xff\xd8\xff" + b"not a sample" * 50, "image/jpeg")})
    assert resp.json().get("source") != "cache"


@pytest.mark.parametrize("name", ["sample-bill.jpg", "sample-bill-2.jpg"])
def test_ui_sample_is_served_from_its_saved_reading_without_the_model(name, reader_calls):
    data = (UI_SAMPLES / name).read_bytes()
    resp = client.post("/api/bill/read", files={"file": (name, data, "image/jpeg")})
    body = resp.json()
    assert resp.status_code == 200, body
    assert body["source"] == "cache" and body["cached"] == ["sample_bill"]
    assert body["data"]["cached"] is True
    assert body["data"]["fields"] == demo_mode.cached_bill(hashlib.sha256(data).hexdigest())["fields"]
    assert reader_calls == []
    assert spend.status()["spent_usd"] == 0


def test_eval_bills_with_saved_readings_still_reach_the_reader(reader_calls):
    path = REPO / "sample_bills" / "bill_01_clean.jpg"  # eval/privacy_logs.py and run_households --live use these
    assert demo_mode.cached_bill(_sha(path)) is not None
    resp = client.post("/api/bill/read", files={"file": (path.name, path.read_bytes(), "image/jpeg")})
    assert resp.status_code == 400 and len(reader_calls) == 1


def test_a_simulated_outage_still_takes_the_real_retry_path(monkeypatch, reader_calls):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    data = (UI_SAMPLES / "sample-bill.jpg").read_bytes()
    resp = client.post("/api/bill/read", params={"simulate": "ai_down"},
                       files={"file": ("sample-bill.jpg", data, "image/jpeg")})
    assert resp.status_code != 200 or resp.json()["source"] != "cache"
    assert len(reader_calls) == 1
