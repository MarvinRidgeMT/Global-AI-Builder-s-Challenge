"""scripts/smoke_live.py against the real FastAPI app (in process): the API checks pass on a healthy build and
catch what they should (demo triggers on, the limiter answering, the sample read from the cache).
The page checks need the Next.js front end, so they are only asserted not to crash."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from backend.app import app as api_app
from scripts import smoke_live

SAMPLES = Path(__file__).resolve().parents[2] / "frontend" / "public" / "samples"
API_CHECKS = {"api health", "security headers (API)", "sample bill", "hospital match", "eligibility (saved policy)",
              "version / commit", "packet PDF (EN)", "packet PDF (ES)", "rate limit"}


def _site() -> TestClient:
    """The backend plus the front end's /samples folder: the two things the API checks fetch."""
    site = Starlette(routes=[Mount("/samples", StaticFiles(directory=SAMPLES)), Mount("/", api_app)])
    return TestClient(site)


@pytest.fixture
def cache_only(monkeypatch):
    monkeypatch.setenv("BILL_CACHE_ONLY", "1")
    monkeypatch.setenv("DEMO_CACHE_ONLY", "1")
    monkeypatch.setenv("BILLBACK_ENV", "production")  # HSTS is sent on production only (backend/security/headers.py)
    monkeypatch.delenv("DEMO_TRIGGERS", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _by_name(results):
    return {c.name: c for c in results}


def test_api_checks_pass_on_a_cache_only_build(cache_only):
    results = _by_name(smoke_live.run(_site()))
    for name in API_CHECKS:
        assert results[name].status == "PASS", (name, results[name].detail)
    assert "cached=sample_bill" in results["sample bill"].detail
    assert "Retry-After=" in results["rate limit"].detail
    assert {c.status for c in results.values()} <= {"PASS", "FAIL", "WARN", "SKIP"}


def test_demo_triggers_on_fails_the_sample_check(cache_only, monkeypatch):
    monkeypatch.setenv("DEMO_TRIGGERS", "1")
    check = smoke_live.check_sample_bill(_site(), smoke_live.Flow())
    assert check.status == "FAIL"
    assert "demo triggers" in check.detail


def test_skip_rate_limit_sends_no_manual_policy_requests(cache_only):
    names = {c.name for c in smoke_live.run(_site(), rate_limit=False)}
    assert "rate limit" not in names


def test_main_writes_json_and_exits_nonzero_on_a_failure(tmp_path, monkeypatch):
    def fake_run(client, rate_limit=True):
        return [smoke_live.Check("api health", "PASS", "ok"), smoke_live.Check("home page renders", "FAIL", "HTTP 500")]

    monkeypatch.setattr(smoke_live, "run", fake_run)
    out = tmp_path / "smoke.json"
    assert smoke_live.main(["https://example.invalid", "--out", str(out), "--label", "unit test"]) == 1
    record = __import__("json").loads(out.read_text())
    assert record["counts"] == {"PASS": 1, "FAIL": 1, "WARN": 0, "SKIP": 0}
    assert record["label"] == "unit test"
