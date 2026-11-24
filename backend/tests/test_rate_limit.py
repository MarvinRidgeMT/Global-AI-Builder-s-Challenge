"""S4: per-IP token bucket on the AI endpoints, with Retry-After and a reusable FastAPI dependency."""

from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import errors, rate_limit
from backend.tests.pdf_factory import make_pdf

client = TestClient(app_module.app)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch):
    rate_limit.reset()
    clock = {"now": 1000.0}
    monkeypatch.setattr(rate_limit, "_now", lambda: clock["now"])
    yield clock
    rate_limit.reset()


def _bucket(name: str, monkeypatch: pytest.MonkeyPatch, capacity: int, per_seconds: float) -> None:
    monkeypatch.setitem(rate_limit.LIMITS, name, (capacity, per_seconds))


def test_bucket_allows_a_burst_then_refuses_with_a_wait():
    limit = rate_limit.Bucket(capacity=3, per_seconds=60.0)
    state = rate_limit.full(limit, now=0.0)
    for _ in range(3):
        allowed, state, wait = rate_limit.take(limit, state, now=0.0)
        assert allowed and wait == 0
    allowed, state, wait = rate_limit.take(limit, state, now=0.0)
    assert not allowed and wait == pytest.approx(20.0)  # one token every 20 s


def test_bucket_refills_over_time_and_never_above_capacity():
    limit = rate_limit.Bucket(capacity=2, per_seconds=10.0)
    state = rate_limit.full(limit, now=0.0)
    _, state, _ = rate_limit.take(limit, state, now=0.0)
    _, state, _ = rate_limit.take(limit, state, now=0.0)
    assert not rate_limit.take(limit, state, now=1.0)[0]
    assert rate_limit.take(limit, state, now=5.0)[0]  # 5 s = one token back
    assert rate_limit.tokens_at(limit, state, now=10_000.0) == 2  # capped


def test_429_has_retry_after_header_and_code(monkeypatch: pytest.MonkeyPatch):
    _bucket("policy_manual", monkeypatch, 1, 120.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    assert client.post("/api/policy/manual", json=body).status_code == 200
    resp = client.post("/api/policy/manual", json=body)
    assert resp.status_code == 429
    assert resp.json()["code"] == "rate_limited"
    assert resp.headers["retry-after"] == "120"
    assert resp.json()["retry_after"] == 120


def test_limits_are_per_client(monkeypatch: pytest.MonkeyPatch):
    _bucket("policy_manual", monkeypatch, 1, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    first = TestClient(app_module.app, client=("203.0.113.1", 5000))
    second = TestClient(app_module.app, client=("203.0.113.2", 5000))
    assert first.post("/api/policy/manual", json=body).status_code == 200
    assert first.post("/api/policy/manual", json=body).status_code == 429
    assert second.post("/api/policy/manual", json=body).status_code == 200


def test_limits_are_per_endpoint(monkeypatch: pytest.MonkeyPatch):
    _bucket("bill_read", monkeypatch, 1, 600.0)
    monkeypatch.setenv("BILL_CACHE_ONLY", "1")  # no model call: unknown files get demo_only (409)
    files = {"file": ("b.pdf", make_pdf(["x"]), "application/pdf")}
    assert client.post("/api/bill/read", files=files).status_code == 409
    assert client.post("/api/bill/read", files=files).status_code == 429
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    assert client.post("/api/policy/manual", json=body).status_code == 200


@pytest.mark.parametrize("path,name", [
    ("/api/bill/read", "bill_read"),
    ("/api/eob/read", "eob_read"),
    ("/api/policy/read", "policy_read"),
])
def test_every_ai_endpoint_is_limited(monkeypatch: pytest.MonkeyPatch, path: str, name: str):
    _bucket(name, monkeypatch, 0, 60.0)  # empty bucket: refused before any reading starts
    resp = client.post(path, files={"file": ("x.pdf", make_pdf(["x"]), "application/pdf")})
    assert resp.status_code == 429 and resp.json()["code"] == "rate_limited"
    assert int(resp.headers["retry-after"]) >= 1


def test_refill_lets_the_client_back_in(monkeypatch: pytest.MonkeyPatch, _fresh):
    _bucket("policy_manual", monkeypatch, 1, 60.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    assert client.post("/api/policy/manual", json=body).status_code == 200
    assert client.post("/api/policy/manual", json=body).status_code == 429
    _fresh["now"] += 60.0
    assert client.post("/api/policy/manual", json=body).status_code == 200


def test_dependency_is_reusable_on_a_new_app(monkeypatch: pytest.MonkeyPatch):
    """What the engineering session's MCP/API routes use."""
    _bucket("mcp_test", monkeypatch, 1, 30.0)
    other = FastAPI()
    errors.install(other)

    @other.get("/thing", dependencies=[Depends(rate_limit.rate_limited("mcp_test"))])
    def thing() -> dict:
        return {"ok": True}

    c = TestClient(other)
    assert c.get("/thing").status_code == 200
    resp = c.get("/thing")
    assert resp.status_code == 429 and resp.headers["retry-after"] == "30"


def test_unknown_limit_name_fails_at_import_time_not_per_request():
    with pytest.raises(KeyError):
        rate_limit.rate_limited("no_such_limit")


def test_forwarded_for_is_ignored_unless_configured(monkeypatch: pytest.MonkeyPatch):
    _bucket("policy_manual", monkeypatch, 1, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    assert client.post("/api/policy/manual", json=body, headers={"x-forwarded-for": "198.51.100.1"}).status_code == 200
    # A spoofed header doesn't buy a fresh bucket.
    assert client.post("/api/policy/manual", json=body, headers={"x-forwarded-for": "198.51.100.2"}).status_code == 429


def test_forwarded_for_uses_the_rightmost_entry(monkeypatch: pytest.MonkeyPatch):
    """With x-forwarded-for, the right-most entry is the one our own proxy appended; a client can only prepend."""
    monkeypatch.setenv("RATE_LIMIT_CLIENT_IP_HEADER", "x-forwarded-for")
    _bucket("policy_manual", monkeypatch, 1, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    assert client.post("/api/policy/manual", json=body,
                       headers={"x-forwarded-for": "1.1.1.1, 198.51.100.1"}).status_code == 200
    # Spoofing a different first entry doesn't help: same right-most address, same bucket.
    assert client.post("/api/policy/manual", json=body,
                       headers={"x-forwarded-for": "9.9.9.9, 198.51.100.1"}).status_code == 429
    assert client.post("/api/policy/manual", json=body,
                       headers={"x-forwarded-for": "1.1.1.1, 198.51.100.2"}).status_code == 200


def test_vercel_header_is_used_when_configured(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RATE_LIMIT_CLIENT_IP_HEADER", "x-vercel-forwarded-for")
    _bucket("policy_manual", monkeypatch, 1, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    h1 = {"x-vercel-forwarded-for": "198.51.100.1"}
    assert client.post("/api/policy/manual", json=body, headers=h1).status_code == 200
    assert client.post("/api/policy/manual", json=body, headers=h1).status_code == 429
    assert client.post("/api/policy/manual", json=body,
                       headers={"x-vercel-forwarded-for": "198.51.100.2"}).status_code == 200


@pytest.mark.parametrize("raw,expected", [
    ("198.51.100.7", "198.51.100.7"),
    (" 198.51.100.7 ", "198.51.100.7"),
    ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
    ("2001:db8:1:2:ffff:ffff:ffff:ffff", "2001:db8:1:2::/64"),  # same /64 -> same bucket
    ("::ffff:198.51.100.7", "198.51.100.7"),  # IPv4-mapped IPv6 is the IPv4 address
])
def test_client_key_normalizes_addresses(raw: str, expected: str):
    assert rate_limit.client_key(raw) == expected


@pytest.mark.parametrize("junk", ["", "not-an-ip", "x" * 5000, "1.2.3.4.5", "198.51.100.7:443", "<script>"])
def test_invalid_header_values_fall_back_to_the_peer(monkeypatch: pytest.MonkeyPatch, junk: str):
    assert rate_limit.client_key(junk) is None
    monkeypatch.setenv("RATE_LIMIT_CLIENT_IP_HEADER", "x-vercel-forwarded-for")
    _bucket("policy_manual", monkeypatch, 1, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    peer = TestClient(app_module.app, client=("203.0.113.9", 5000))
    assert peer.post("/api/policy/manual", json=body, headers={"x-vercel-forwarded-for": junk}).status_code == 200
    # Junk doesn't buy a fresh bucket: it falls back to the peer, whose bucket is now empty.
    assert peer.post("/api/policy/manual", json=body, headers={"x-vercel-forwarded-for": "junk2"}).status_code == 429


def test_tracked_clients_are_capped_oldest_first(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(rate_limit, "MAX_TRACKED_CLIENTS", 3)
    _bucket("policy_manual", monkeypatch, 5, 600.0)
    body = {"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200}
    for n in range(1, 6):
        TestClient(app_module.app, client=(f"203.0.113.{n}", 5000)).post("/api/policy/manual", json=body)
    assert rate_limit.tracked() == 3
    assert rate_limit.is_tracked("policy_manual", "203.0.113.5")
    assert not rate_limit.is_tracked("policy_manual", "203.0.113.1")  # least recently seen went first


def test_client_ip_is_never_logged(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    _bucket("policy_manual", monkeypatch, 0, 60.0)
    c = TestClient(app_module.app, client=("203.0.113.77", 5000))
    with caplog.at_level("DEBUG"):
        c.post("/api/policy/manual", json={"hospital_name": "X Hospital", "state": "OH", "free_max_percent": 200})
    assert "203.0.113.77" not in caplog.text
