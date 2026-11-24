#!/usr/bin/env python3
"""G2 step 2: read the target policies with BillBack's live-mode reader. One JSON per target in data/bulk_policies/.

Same code path as live mode: backend.policy_reader.fetch.fetch_policy (public hosts only: the SSRF guard, size and
time caps) -> read_policy(persist=False) / read_policy_text (document checks, quote check by code). Nothing about any
patient; PDFs are not saved, only their sha256 + URL.

Politeness: robots.txt honored for our User-Agent; >= 1 s between requests to the same host; non-200 = skipped; no
logins, CAPTCHAs or paywalls are attempted. Budget: BULK_BUDGET_USD (default 15) stops new reads cleanly.
The security session's hidden-instruction detector is not on main yet, so every record says "detector: not run".

    .venv/bin/python scripts/bulk/read_policies.py [--limit N] [--workers 6]
Re-running skips targets that already have a record (resume).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402

from backend.policy_reader import fetch as fetch_module  # noqa: E402
from backend.policy_reader.extract_text import DocumentError  # noqa: E402
from backend.policy_reader.llm_clients import PolicyReaderError  # noqa: E402
from backend.policy_reader.reader import read_policy, read_policy_text  # noqa: E402

OUT_DIR = ROOT / "data" / "bulk_policies"
TARGETS = OUT_DIR / "targets.csv"
BOT_UA = "BillBack research bot (hackathon project); contact: TODO(A)"
READER_VERSION = "live-mode reader @ " + os.popen(f"git -C {ROOT} rev-parse --short HEAD").read().strip()
DETECTOR = "not run: the security session's hidden-instruction detector is not on main (PR #13/#18)"
EST_COST_USD = 0.15  # reserved per read until real costs are known
APPLICATION_RE = re.compile(r"applica|(?<![a-z])forms?(?![a-z])|(?<![a-z])apply(?![a-z])", re.I)

_host_locks: dict[str, threading.Lock] = {}
_host_last: dict[str, float] = {}
_guard = threading.Lock()


def slug_for(row: dict[str, str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (row.get("org_name") or "policy").lower()).strip("-")[:50]
    return f"{base}-{row.get('ein', '')[-4:] or hashlib.sha1(row['url'].encode()).hexdigest()[:4]}"


def polite(host: str) -> None:
    """At most one request per second per host."""
    with _guard:
        lock = _host_locks.setdefault(host, threading.Lock())
    with lock:
        wait = 1.0 - (time.monotonic() - _host_last.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        _host_last[host] = time.monotonic()


def robots_allows(url: str) -> tuple[bool, str]:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        for _ in range(4):  # follow up to 3 redirects, each target checked by the same SSRF guard
            fetch_module._assert_public_host(robots_url)
            polite(urlparse(robots_url).netloc)
            resp = httpx.get(robots_url, headers={"User-Agent": BOT_UA}, timeout=10, follow_redirects=False)
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                robots_url = str(httpx.URL(robots_url).join(resp.headers["location"]))
                continue
            break
    except (fetch_module.FetchError, httpx.HTTPError) as exc:
        return True, f"robots.txt unreachable ({type(exc).__name__}); treated as allowed"
    if resp.status_code != 200:
        return True, f"robots.txt HTTP {resp.status_code}; treated as allowed"
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(resp.text.splitlines())
    ok = parser.can_fetch(BOT_UA, url)
    return ok, "robots.txt allows" if ok else "robots.txt disallows this path for our user agent"


class Budget:
    def __init__(self, cap: float):
        self.cap, self.spent, self.reserved = cap, 0.0, 0.0
        self.lock = threading.Lock()

    def reserve(self) -> bool:
        with self.lock:
            if self.spent + self.reserved + EST_COST_USD > self.cap:
                return False
            self.reserved += EST_COST_USD
            return True

    def settle(self, actual: float) -> None:
        with self.lock:
            self.reserved -= EST_COST_USD
            self.spent += actual


def _fetch_with_case_retry(url: str):
    """IRS filers often type URLs in capitals; when the typed path 404s, try the lower-case path once."""
    try:
        polite(urlparse(url).netloc)
        return fetch_module.fetch_policy(url), url
    except fetch_module.FetchError as exc:
        lower = url[: url.index(urlparse(url).netloc) + len(urlparse(url).netloc)] + urlparse(url).path.lower()
        if "HTTP 404" in str(exc) and lower != url:
            polite(urlparse(url).netloc)
            return fetch_module.fetch_policy(lower), lower
        raise


def _failure(kind: str, detail: str, url: str) -> dict[str, Any]:
    if kind in ("not_policy", "no_pdf_link") and APPLICATION_RE.search(url):
        kind = "application_form_instead_of_policy"
    return {"status": "failed", "failure": kind, "detail": detail[:300]}


def read_one(row: dict[str, str], budget: Budget) -> dict[str, Any]:
    record: dict[str, Any] = {
        "target": row, "source_url": row["url"], "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reader_version": READER_VERSION, "detector": DETECTOR, "user_agent": BOT_UA,
        "irs_facilities": [{"object_id": row["object_id"], "facility_index": int(i)} for i in row["facility_indexes"].split()],
        "cms_ids": row["cms_ids"].split(),
    }
    allowed, robots_note = robots_allows(row["url"])
    record["robots"] = robots_note
    if not allowed:
        return {**record, **_failure("blocked_robots", robots_note, row["url"])}
    try:
        got, used_url = _fetch_with_case_retry(row["url"])
    except fetch_module.FetchError as exc:
        kind = "http_404" if "HTTP 404" in str(exc) else "http_error" if "HTTP" in str(exc) else exc.code
        return {**record, **_failure(kind, str(exc), row["url"])}
    record.update({"final_url": got.url, "fetched_url": used_url, "kind": got.kind})
    if got.kind == "pdf":
        record["sha256"] = hashlib.sha256(got.pdf_bytes).hexdigest()
        record["bytes"] = len(got.pdf_bytes)
    else:
        record["sha256"] = hashlib.sha256(got.text.encode("utf-8")).hexdigest()
    if not budget.reserve():
        return {**record, **_failure("budget", "BULK_BUDGET_USD reached before this read", row["url"])}
    t0 = time.perf_counter()
    try:
        result = (read_policy(got.pdf_bytes, url=got.url, persist=False, use_cache=False) if got.kind == "pdf"
                  else read_policy_text(got.text, url=got.url))
    except DocumentError as exc:
        budget.settle(0.0)
        kind = "scanned_or_no_text" if exc.code == "pdf_empty" else exc.code
        return {**record, **_failure(kind, str(exc), got.url)}
    except PolicyReaderError as exc:
        budget.settle(0.0)
        return {**record, **_failure("model_error", str(exc), got.url)}
    cost = result.estimated_cost_usd() or 0.0
    budget.settle(cost)
    rules = result.rules.model_dump(mode="json")
    return {**record, "status": "read_ok", "rules": rules, "model": result.model, "cost_usd": round(cost, 5),
            "seconds": round(time.perf_counter() - t0, 2), "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens, "extraction_warnings": list(result.extraction_warnings or [])}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    fetch_module.USER_AGENT = BOT_UA  # identify the bulk run as a research bot (live mode keeps its own UA)
    rows = list(csv.DictReader(TARGETS.open(encoding="utf-8")))
    if args.limit:
        rows = rows[: args.limit]
    todo = [r for r in rows if not (OUT_DIR / f"{slug_for(r)}.json").exists()]
    spent_before = sum(json.loads(p.read_text()).get("cost_usd") or 0 for p in OUT_DIR.glob("*.json"))
    cap = float(os.getenv("BULK_BUDGET_USD") or 15)
    budget = Budget(cap - spent_before)
    print(f"{len(todo)} to read ({len(rows) - len(todo)} done); budget left ${cap - spent_before:.2f}", flush=True)

    def work(row: dict[str, str]) -> None:
        try:
            record = read_one(row, budget)
        except Exception as exc:  # recorded, never hidden
            record = {"target": row, "source_url": row["url"], "status": "failed", "failure": "unexpected_error",
                      "detail": f"{type(exc).__name__}: {exc}"[:300]}
        (OUT_DIR / f"{slug_for(row)}.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
        print(f"{record['status']:8} {record.get('failure', ''):22} ${record.get('cost_usd', 0):.3f} {row['url'][:80]}",
              flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, todo))
    print(f"spent ${budget.spent:.2f} this run", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
