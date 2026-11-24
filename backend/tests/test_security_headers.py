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


PATIENT_TEXT = "fictional household income 48213"  # stands in for patient data; must never be echoed


@pytest.fixture()
def boom_route():
    """A route on the real app that crashes with patient data in the exception text."""
    def boom() -> None:
        raise RuntimeError(f"crashed while reading {PATIENT_TEXT}")

    app_module.app.add_api_route("/api/__test_boom", boom, methods=["GET"])
    yield
    app_module.app.router.routes[:] = [r for r in app_module.app.router.routes
                                       if getattr(r, "path", "") != "/api/__test_boom"]


def test_unhandled_500_has_security_headers_and_no_exception_text(boom_route, caplog: pytest.LogCaptureFixture):
    c = TestClient(app_module.app, raise_server_exceptions=False)
    with caplog.at_level("DEBUG"):
        resp = c.get("/api/__test_boom")
    assert resp.status_code == 500
    _assert_headers(resp)
    body = resp.json()
    assert body["code"] == "server_error" and body["success"] is False
    assert PATIENT_TEXT not in resp.text
    assert PATIENT_TEXT not in caplog.text  # the log says what failed (type + path), not the exception's text
    assert "RuntimeError" in caplog.text


def test_unhandled_500_has_hsts_in_production(boom_route, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    resp = TestClient(app_module.app, raise_server_exceptions=False).get("/api/__test_boom")
    assert resp.status_code == 500 and resp.headers["strict-transport-security"] == headers.HSTS


def test_api_docs_page_gets_its_own_narrow_csp():
    """The docs are public on purpose (engineering's MCP docs): covered by a CSP that allows only jsDelivr."""
    resp = client.get("/api/docs")
    assert resp.status_code == 200
    csp = resp.headers["content-security-policy"]
    assert csp == headers.DOCS_CSP and "frame-ancestors 'none'" in csp and "*" not in csp
    assert resp.headers["x-content-type-options"] == "nosniff"


def test_openapi_json_gets_the_api_csp():
    resp = client.get("/api/openapi.json")
    assert resp.status_code == 200 and resp.headers["content-security-policy"] == headers.API_CSP


def test_old_docs_paths_are_gone():
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path


def test_existing_header_is_not_overwritten():
    out = headers.merge([(b"x-frame-options", b"SAMEORIGIN")], production=False)
    assert out.count((b"x-frame-options", b"SAMEORIGIN")) == 1
    assert not any(k == b"x-frame-options" and v == b"DENY" for k, v in out)
