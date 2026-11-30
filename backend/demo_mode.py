"""Demo switches (env vars). Recording the video should never depend on a live API call.

DEMO_CACHE_ONLY=1  policies come only from cache/policies (no LLM call for policies); bills still read live.
BILL_CACHE_ONLY=1  bills come only from cache/bills/<sha256>.json (C's 10 fictional sample bills); no LLM at all.
LIVE_MODE=0        disable reading a policy from a URL (POST /api/policy/read with {"url": ...}).

Always on, in every mode: the site's own sample bills (frontend/public/samples, the "Try a sample bill" buttons) are
answered from their saved reading, disclosed as `cached: ["sample_bill"]` (R1), so a sample click never spends money.
The backend's Vercel bundle has no frontend/, so the hashes live in cache/bills/ui_samples.json
(`python -m backend.demo_mode --write-ui-samples` rewrites it; a test keeps it in sync).

cache/bills is written ONLY by eval/bill_extraction.py for the fictional sample bills. The API never
writes uploads to disk.
"""

from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from backend.policy_reader.cache import REPO_ROOT

BILL_CACHE_DIR = REPO_ROOT / "cache" / "bills"
UI_SAMPLES_DIR = REPO_ROOT / "frontend" / "public" / "samples"
UI_SAMPLES_MANIFEST = BILL_CACHE_DIR / "ui_samples.json"
# The batch button's eight bills are byte-for-byte copies of sample_bills/, which the evals send to the real reader,
# so they are answered from the cache only when the site marks the request as its own sample (?sample=1).
UI_BATCH_DIR = UI_SAMPLES_DIR / "batch"


def _flag(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


def demo_cache_only() -> bool:
    return _flag("DEMO_CACHE_ONLY")


def bill_cache_only() -> bool:
    return _flag("BILL_CACHE_ONLY")


def live_mode() -> bool:
    return _flag("LIVE_MODE", "1")


def upload_key(datas: list[bytes]) -> str:
    """Cache key for an upload: sha256 of the file, or for several pages sha256 of their sha256s joined by '|'."""
    shas = [hashlib.sha256(d).hexdigest() for d in datas]
    return shas[0] if len(shas) == 1 else hashlib.sha256("|".join(shas).encode()).hexdigest()


def cached_bill(sha256: str) -> Optional[dict[str, Any]]:
    path = BILL_CACHE_DIR / f"{sha256}.json"
    return json.loads(path.read_text()) if path.exists() else None


@lru_cache(maxsize=1)
def _ui_sample_hashes() -> frozenset[str]:
    if not UI_SAMPLES_MANIFEST.exists():
        return frozenset()
    return frozenset(json.loads(UI_SAMPLES_MANIFEST.read_text()).get("samples", {}).values())


@lru_cache(maxsize=1)
def _batch_sample_hashes() -> frozenset[str]:
    if not UI_SAMPLES_MANIFEST.exists():
        return frozenset()
    return frozenset(json.loads(UI_SAMPLES_MANIFEST.read_text()).get("batch_samples", {}).values())


def ui_sample_bill(sha256: str, site_sample: bool = False) -> Optional[dict[str, Any]]:
    """The saved reading of one of the site's own sample bills, or None for any other upload. The batch samples count
    only when the site marks the request as its own sample (site_sample): the same files from the evals still reach the
    reader."""
    if sha256 in _ui_sample_hashes() or (site_sample and sha256 in _batch_sample_hashes()):
        return cached_bill(sha256)
    return None


def write_ui_samples_manifest() -> dict[str, str]:
    """Every file in frontend/public/samples that has a saved reading in cache/bills, by name -> sha256."""
    def saved(folder: Path) -> dict[str, str]:
        found = {}
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            if path.is_file():
                sha = hashlib.sha256(path.read_bytes()).hexdigest()
                if cached_bill(sha) is not None:
                    found[path.name] = sha
        return found

    samples = saved(UI_SAMPLES_DIR)
    batch = saved(UI_BATCH_DIR)
    UI_SAMPLES_MANIFEST.write_text(json.dumps({
        "about": "The site's own sample bills (frontend/public/samples) with a saved reading in cache/bills. "
                 "backend/app.py answers these from the cache in every mode. "
                 "Rewrite with: python -m backend.demo_mode --write-ui-samples",
        "samples": samples,
        "batch_samples": batch}, indent=2) + "\n")
    _ui_sample_hashes.cache_clear()
    _batch_sample_hashes.cache_clear()
    return {**samples, **{f"batch/{k}": v for k, v in batch.items()}}


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--write-ui-samples"]:
        print(write_ui_samples_manifest())
    else:
        print("usage: python -m backend.demo_mode --write-ui-samples")
