"""Live-mode policies, kept in this server process's memory only: never written to disk, gone on restart.

Keyed by slug "live-<sha16>" (read from a link or upload) or "live-manual-<hash16>" (limits typed in by the patient).
Entries expire after TTL_SECONDS and the store holds at most MAX_ENTRIES (oldest dropped first).
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Optional

from backend.policy_reader.schema import PolicyRules

TTL_SECONDS = 2 * 60 * 60
MAX_ENTRIES = 200
PREFIX = "live-"
SLUG_HEX = 16  # 64 bits of the document's sha256: crafting a colliding document is impractical

_lock = threading.Lock()
_store: "OrderedDict[str, tuple[float, PolicyRules, dict[str, Any]]]" = OrderedDict()
_clock: Callable[[], float] = time.monotonic


def is_live_slug(slug: str) -> bool:
    return isinstance(slug, str) and slug.startswith(PREFIX)


def _expire(now: float) -> None:
    for slug in [s for s, (at, _, _m) in _store.items() if now - at > TTL_SECONDS]:
        del _store[slug]


def put(slug: str, rules: PolicyRules, meta: Optional[dict[str, Any]] = None) -> str:
    """meta: facts about how the rules were made (e.g. {"reader_model": ...}) for the decision record."""
    if not is_live_slug(slug):
        raise ValueError(f"live slugs start with {PREFIX!r}")
    with _lock:
        now = _clock()
        _expire(now)
        _store[slug] = (now, rules, dict(meta or {}))
        _store.move_to_end(slug)
        while len(_store) > MAX_ENTRIES:
            _store.popitem(last=False)
    return slug


def get(slug: str) -> Optional[PolicyRules]:
    with _lock:
        _expire(_clock())
        hit = _store.get(slug)
        return hit[1] if hit else None


def get_meta(slug: str) -> dict[str, Any]:
    with _lock:
        _expire(_clock())
        hit = _store.get(slug)
        return dict(hit[2]) if hit else {}


def clear() -> None:
    with _lock:
        _store.clear()
        _pdfs.clear()


# The live policy's own PDF, so the review screen can box the reader's quotes on the real page (rubric R2).
# Same rules as the policies above: memory only, same TTL, same cap, gone on restart.
_pdfs: "OrderedDict[str, tuple[float, bytes]]" = OrderedDict()
MAX_PDF_BYTES_TOTAL = 150 * 1024 * 1024  # all kept PDFs together; a policy can be 25 MB, so the count cap alone isn't enough


def _expire_pdfs(now: float) -> None:
    for slug in [s for s, (at, _) in _pdfs.items() if now - at > TTL_SECONDS]:
        del _pdfs[slug]


def put_pdf(slug: str, data: bytes) -> None:
    if not is_live_slug(slug):
        raise ValueError(f"live slugs start with {PREFIX!r}")
    with _lock:
        now = _clock()
        _expire_pdfs(now)
        _pdfs.pop(slug, None)
        if len(data) > MAX_PDF_BYTES_TOTAL:
            return  # too big to keep; the review screen falls back to the quote text
        _pdfs[slug] = (now, data)
        while len(_pdfs) > MAX_ENTRIES or sum(len(b) for _, b in _pdfs.values()) > MAX_PDF_BYTES_TOTAL:
            _pdfs.popitem(last=False)


def get_pdf(slug: str) -> Optional[bytes]:
    with _lock:
        _expire_pdfs(_clock())
        hit = _pdfs.get(slug)
        return hit[1] if hit else None


def size() -> int:
    with _lock:
        return len(_store)
