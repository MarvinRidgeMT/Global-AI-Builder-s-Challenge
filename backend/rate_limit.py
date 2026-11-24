"""Per-client token buckets for the endpoints that cost money or memory (the AI readers, live policies).

Each (limit name, client) gets a bucket of `capacity` tokens that refills evenly over `per_seconds`: a short burst
is fine, a steady stream is slowed to the refill rate. A refused request gets 429 `rate_limited` with a
`Retry-After` header (seconds until one token is back).

In memory, **per server instance**: on serverless (Vercel) every warm instance has its own buckets, so the real
ceiling is limit x instances. The daily spend cap (backend/spend.py) is the backstop that doesn't depend on that.

The client is `request.client.host` unless RATE_LIMIT_CLIENT_IP_HEADER names a header set by a proxy we trust:
- `x-vercel-forwarded-for` (or `x-real-ip`) on Vercel: Vercel sets it to the caller's address (one value).
- `x-forwarded-for` behind any other proxy: the **right-most** entry is used, the one our own proxy appended;
  a client can only add entries to the left, so spoofing the first entry buys nothing.
Every value is parsed with `ipaddress`; anything that isn't an IP falls back to the peer address. IPv6 is keyed
by its /64 (one household or phone network). The key is only a dictionary key: never logged or written anywhere.
At most MAX_TRACKED_CLIENTS buckets are kept; past that the least recently seen one is dropped (it just starts
full again), so memory is bounded and no request ever scans the whole table.

Reuse on any route:  @app.post("/api/x", dependencies=[Depends(rate_limited("x"))])  (add "x" to LIMITS).
FastAPI reads the request body (form/JSON) before it runs route dependencies, so the limit is checked after the
upload has arrived; BodyLimitMiddleware (backend/body_limit.py) already caps how much is read.
"""

from __future__ import annotations

import ipaddress
import math
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Callable, Optional

from fastapi import Request

from backend.errors import AppError

LIMITS: dict[str, tuple[int, float]] = {  # name -> (burst capacity, seconds to refill it completely)
    "bill_read": (10, 600.0),
    "eob_read": (10, 600.0),
    "policy_read": (10, 600.0),
    "policy_manual": (30, 600.0),
}
MAX_TRACKED_CLIENTS = 10_000  # memory bound: past this, the least recently seen bucket is dropped
MAX_IP_TEXT = 64  # longer header values aren't an address; don't even try to parse them
IPV6_PREFIX = 64


@dataclass(frozen=True)
class Bucket:
    capacity: int
    per_seconds: float

    @property
    def refill_per_second(self) -> float:
        return self.capacity / self.per_seconds if self.per_seconds > 0 else 0.0


@dataclass(frozen=True)
class BucketState:
    tokens: float
    updated: float


def full(limit: Bucket, now: float) -> BucketState:
    return BucketState(float(limit.capacity), now)


def tokens_at(limit: Bucket, state: BucketState, now: float) -> float:
    return min(float(limit.capacity), state.tokens + max(0.0, now - state.updated) * limit.refill_per_second)


def take(limit: Bucket, state: BucketState, now: float) -> tuple[bool, BucketState, float]:
    """(allowed, new state, seconds to wait when refused). Pure: the old state is never changed."""
    tokens = tokens_at(limit, state, now)
    if tokens >= 1.0:
        return True, BucketState(tokens - 1.0, now), 0.0
    rate = limit.refill_per_second
    wait = (1.0 - tokens) / rate if rate > 0 else limit.per_seconds or 60.0
    return False, BucketState(tokens, now), wait


_lock = threading.Lock()
_buckets: "OrderedDict[tuple[str, str], BucketState]" = OrderedDict()  # least recently seen first


def _now() -> float:
    return time.monotonic()


def client_key(raw: str) -> Optional[str]:
    """An address as a bucket key: IPv4 as is, IPv6 as its /64, IPv4-mapped IPv6 as IPv4. Not an IP -> None."""
    text = (raw or "").strip()
    if not text or len(text) > MAX_IP_TEXT:
        return None
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return str(ip.ipv4_mapped)
        return str(ipaddress.IPv6Network(f"{ip}/{IPV6_PREFIX}", strict=False))
    return str(ip)


def _forwarded(request: Request) -> Optional[str]:
    header = os.getenv("RATE_LIMIT_CLIENT_IP_HEADER", "").strip().lower()
    if not header:
        return None
    value = request.headers.get(header, "")
    entries = [part.strip() for part in value.split(",") if part.strip()]
    if not entries:
        return None
    # x-forwarded-for: right-most = added by the proxy in front of us. Single-value headers: the value itself.
    return client_key(entries[-1] if header == "x-forwarded-for" else entries[0])


def _client(request: Request) -> str:
    peer = client_key(request.client.host) if request.client else None
    return _forwarded(request) or peer or (request.client.host if request.client else "unknown")


def _limit(name: str) -> Bucket:
    capacity, per_seconds = LIMITS[name]
    return Bucket(capacity, per_seconds)


def check(request: Request, name: str) -> None:
    """Take one token from this client's bucket, or raise 429 rate_limited with Retry-After."""
    limit = _limit(name)
    key = (name, _client(request))
    now = _now()
    with _lock:
        allowed, state, wait = take(limit, _buckets.get(key) or full(limit, now), now)
        _buckets[key] = state
        _buckets.move_to_end(key)
        while len(_buckets) > MAX_TRACKED_CLIENTS:  # O(1) per eviction
            _buckets.popitem(last=False)
    if not allowed:
        seconds = max(1, math.ceil(wait))
        raise AppError("rate_limited", f"too many requests from here; please wait {seconds} seconds",
                       extra={"retry_after": seconds}, headers={"Retry-After": str(seconds)})


def rate_limited(name: str) -> Callable[[Request], None]:
    """A FastAPI dependency for any route. Unknown names fail when the route is defined, not per request."""
    _limit(name)

    def dependency(request: Request) -> None:
        check(request, name)

    dependency.__name__ = f"rate_limited_{name}"
    return dependency


def tracked() -> int:
    with _lock:
        return len(_buckets)


def is_tracked(name: str, client: str) -> bool:
    with _lock:
        return (name, client) in _buckets


def reset() -> None:
    with _lock:
        _buckets.clear()
