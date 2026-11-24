"""S3: every API response carries the security headers; HSTS only in production."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend.security import headers

client = TestClient(app_module.app)

EXPECTED = {
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "permissions-policy": "camera=(self), microphone=(), geolocation=()",
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
    "x-frame-options": "DENY",
}


def _assert_headers(resp) -> None:
    for name, value in EXPECTED.items():
        assert resp.headers.get(name) == value, name


def test_health_has_every_security_header():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    _assert_headers(resp)


def test_error_responses_have_them_too():
    _assert_headers(client.get("/api/hospitals/search", params={"q": "x" * 200}))  # AppError 422
    _assert_headers(client.get("/api/nope"))  # 404 from the router
    _assert_headers(client.post("/api/eligibility", json={}))  # validation error


def test_too_large_413_from_body_limit_has_them():
    # BodyLimitMiddleware answers before the app runs; the headers middleware wraps it.
    resp = client.post("/api/bill/read", headers={"content-length": str(10**9), "content-type": "application/pdf"},
                       content=b"x")
    assert resp.status_code == 413
    _assert_headers(resp)


def test_pdf_download_is_nosniff_and_keeps_its_own_headers():
    resp = client.post("/api/packet", json={
        "bill": {"hospital_name": "USA Health", "amount_due": "$100.00"},
        "hospital_slug": app_module.policies.list_hospitals()[0]["slug"],
        "household_size": 2, "annual_income": 15000,
        "eligibility": {"status": "likely_free", "percent_of_fpl": 70},
    })
    assert resp.status_code == 200 and resp.headers["content-type"] == "application/pdf"
    assert resp.headers["cache-control"] == "no-store"
    _assert_headers(resp)


def test_no_hsts_outside_production(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.delenv("BILLBACK_ENV", raising=False)
    assert "strict-transport-security" not in client.get("/api/health").headers


@pytest.mark.parametrize("var,value", [("VERCEL_ENV", "production"), ("BILLBACK_ENV", "production")])
def test_hsts_in_production(monkeypatch: pytest.MonkeyPatch, var: str, value: str):
    monkeypatch.setenv(var, value)
    assert client.get("/api/health").headers["strict-transport-security"] == headers.HSTS


def test_preview_deployments_get_no_hsts(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VERCEL_ENV", "preview")
    assert "strict-transport-security" not in client.get("/api/health").headers


def test_existing_header_is_not_overwritten():
    out = headers.merge([(b"x-frame-options", b"SAMEORIGIN")], production=False)
    assert out.count((b"x-frame-options", b"SAMEORIGIN")) == 1
    assert not any(k == b"x-frame-options" and v == b"DENY" for k, v in out)
