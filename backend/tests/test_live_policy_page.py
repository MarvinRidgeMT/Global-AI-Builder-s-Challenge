"""Rubric R2 split-screen review: a policy read live can show its own page with the reader's quote boxed.

The PDF bytes stay in live_session memory only (same TTL and cap as the rules), never on disk.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import live_session, policy_page, rate_limit
from backend.policy_reader.cache import DEFAULT_CACHE_DIR
from backend.policy_reader.llm_clients import ModelResult
from backend.tests.pdf_factory import make_pdf

client = TestClient(app_module.app)
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "sample_rules.json").read_text())
FREE_QUOTE = FIXTURE["free_care"]["evidence"]["quote"]
PAGE = (
    "Unseen Valley Hospital Financial Assistance Policy. Charity care applies to uninsured and underinsured patients.\n"
    + "\n".join(FIXTURE[f]["evidence"]["quote"] for f in ("free_care", "discount", "asset_test", "residency",
                                                          "application_window") if FIXTURE[f]["evidence"]["quote"])
    + "\n"
) * 3


class FakeModel:
    def generate(self, prompt):
        data = {**FIXTURE, "hospital_name": "Unseen Valley Hospital", "hospital_state": "OH"}
        return ModelResult(text=json.dumps(data), input_tokens=1000, output_tokens=200, seconds=0.0, model="fake")


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    live_session.clear()
    rate_limit.reset()
    monkeypatch.setattr("backend.policy_reader.reader.default_client", lambda: FakeModel())
    monkeypatch.setenv("LIVE_MODE", "1")
    monkeypatch.setenv("DEMO_CACHE_ONLY", "0")
    yield
    live_session.clear()


def _cache_files() -> set[str]:
    return {p.name for p in Path(DEFAULT_CACHE_DIR).rglob("*") if p.is_file()}


def _read(pdf: bytes) -> dict:
    resp = client.post("/api/policy/read", files={"file": ("policy.pdf", pdf, "application/pdf")})
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


def test_live_policy_page_boxes_the_readers_quote_from_memory():
    before = _cache_files()
    data = _read(make_pdf([PAGE, PAGE]))
    page = data["grounded"]["free_care"]["page"] or 1
    res = client.get("/api/policy/page", params={"slug": data["slug"], "page": page, "quote": FREE_QUOTE})
    assert res.status_code == 200, res.text
    body = res.json()["data"]
    assert body["found"] is True and body["boxes"]
    assert body["image"].startswith("data:image/png;base64,")
    assert _cache_files() == before, "the live PDF must never be written to disk"


def test_live_pdf_expires_with_the_rules(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(live_session, "_clock", lambda: now[0])
    live_session.put_pdf("live-abc", b"%PDF-1.4 fake")
    assert live_session.get_pdf("live-abc") == b"%PDF-1.4 fake"
    now[0] += live_session.TTL_SECONDS + 1
    assert live_session.get_pdf("live-abc") is None


def test_live_pdf_store_has_a_size_cap(monkeypatch):
    monkeypatch.setattr(live_session, "MAX_ENTRIES", 2)
    for i in range(3):
        live_session.put_pdf(f"live-{i}", b"%PDF")
    assert live_session.get_pdf("live-0") is None and live_session.get_pdf("live-2") == b"%PDF"


def test_clear_drops_the_pdfs_too():
    live_session.put_pdf("live-x", b"%PDF")
    live_session.clear()
    assert live_session.get_pdf("live-x") is None


def test_expired_or_unknown_live_slug_is_404():
    assert client.get("/api/policy/page", params={"slug": "live-0000000000000000", "page": 1}).status_code == 404


def test_typed_in_limits_have_no_page():
    resp = client.post("/api/policy/manual", json={"hospital_name": "Typed Hospital", "state": "OH",
                                                    "free_max_percent": 200})
    slug = resp.json()["data"]["slug"]
    assert client.get("/api/policy/page", params={"slug": slug, "page": 1}).status_code == 404


def test_live_page_out_of_range_is_404():
    data = _read(make_pdf([PAGE]))
    assert client.get("/api/policy/page", params={"slug": data["slug"], "page": 9}).status_code == 404


def test_put_pdf_only_takes_live_slugs():
    with pytest.raises(ValueError):
        live_session.put_pdf("fort-healthcare-inc", b"%PDF")


def test_curated_pages_still_work():
    assert policy_page.locate("fort-healthcare-inc", 1, "")["found"] is False


def test_live_pdf_store_caps_total_bytes_not_just_count(monkeypatch):
    """200 slots x a 25 MB policy would be ~5 GB of memory; the store also caps total bytes, oldest dropped first."""
    live_session.clear()
    monkeypatch.setattr(live_session, "MAX_PDF_BYTES_TOTAL", 10)
    live_session.put_pdf("live-a", b"12345")
    live_session.put_pdf("live-b", b"12345")
    live_session.put_pdf("live-c", b"12345")  # 15 bytes > 10: the oldest goes
    assert live_session.get_pdf("live-a") is None
    assert live_session.get_pdf("live-b") == b"12345" and live_session.get_pdf("live-c") == b"12345"
    live_session.put_pdf("live-big", b"x" * 11)  # larger than the whole cap: not kept at all
    assert live_session.get_pdf("live-big") is None
    live_session.clear()
