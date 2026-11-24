"""Per-client token buckets for the endpoints that cost money or memory (the AI readers, live policies).

Each (limit name, client) gets a bucket of `capacity` tokens that refills evenly over `per_seconds`: a short burst
is fine, a steady stream is slowed to the refill rate. A refused request gets 429 `rate_limited` with a
`Retry-After` header (seconds until one token is back).

In memory, **per server instance**: on serverless (Vercel) every warm instance has its own buckets, so the real
ceiling is limit x instances. The daily spend cap (backend/spend.py) is the backstop that doesn't depend on that.

The client is `request.client.host`. Behind a proxy that sets a trustworthy header (Vercel overwrites
`x-forwarded-for`), set RATE_LIMIT_CLIENT_IP_HEADER to that header's name; otherwise the header is ignored so a
client can't buy a fresh bucket by sending a fake one. The address is only a dictionary key: never logged, never
written anywhere, dropped when its bucket is full again.

Reuse on any route:  @app.post("/api/x", dependencies=[Depends(rate_limited("x"))])  (add "x" to LIMITS).
"""

from __future__ import annotations

import math
import os
import threading
import time
from dataclasses import dataclass
from typing import Callable

from fastapi import Request

from backend.errors import AppError

LIMITS: dict[str, tuple[int, float]] = {  # name -> (burst capacity, seconds to refill it completely)
    "bill_read": (10, 600.0),
    "eob_read": (10, 600.0),
    "policy_read": (10, 600.0),
    "policy_manual": (30, 600.0),
}
MAX_TRACKED_CLIENTS = 10_000  # memory bound: past this, full buckets are dropped first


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
_buckets: dict[tuple[str, str], BucketState] = {}


def _now() -> float:
    return time.monotonic()


def _client(request: Request) -> str:
    header = os.getenv("RATE_LIMIT_CLIENT_IP_HEADER", "").strip().lower()
    if header:
        forwarded = request.headers.get(header, "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


def _prune(now: float) -> None:
    """Drop buckets that have refilled (they'd start full anyway). Called with the lock held."""
    if len(_buckets) < MAX_TRACKED_CLIENTS:
        return
    for key in [k for k, s in _buckets.items() if tokens_at(_limit(k[0]), s, now) >= _limit(k[0]).capacity]:
        del _buckets[key]


def _limit(name: str) -> Bucket:
    capacity, per_seconds = LIMITS[name]
    return Bucket(capacity, per_seconds)


def check(request: Request, name: str) -> None:
    """Take one token from this client's bucket, or raise 429 rate_limited with Retry-After."""
    limit = _limit(name)
    key = (name, _client(request))
    now = _now()
    with _lock:
        _prune(now)
        allowed, state, wait = take(limit, _buckets.get(key) or full(limit, now), now)
        _buckets[key] = state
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


def reset() -> None:
    with _lock:
        _buckets.clear()
