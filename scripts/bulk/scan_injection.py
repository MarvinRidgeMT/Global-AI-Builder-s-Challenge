#!/usr/bin/env python3
"""G2 follow-up: run the security session's hidden-instruction detector (backend/security/injection.py, S1) on every
bulk-read policy. The PDFs were not saved, so each one is re-fetched (same politeness as read_policies.py) and its
sha256 compared with the one saved at read time; only an exact match counts as "the document we read".

Writes the result into each record's `detector` field. eval/bulk_policy_read.py then excludes flagged documents
from "read OK" and lists them.

    .venv/bin/python scripts/bulk/scan_injection.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.policy_reader import fetch as fetch_module  # noqa: E402
from backend.security import injection  # noqa: E402
from scripts.bulk.read_policies import BOT_UA, OUT_DIR, polite  # noqa: E402

DETECTOR = "backend/security/injection.py (S1) @ " + subprocess.run(
    ["git", "-C", str(ROOT), "log", "-1", "--format=%h", "--", "backend/security/injection.py"],
    capture_output=True, text=True).stdout.strip()


def scan_record(record: dict) -> dict:
    url = record.get("final_url") or record["source_url"]
    base = {"detector": DETECTOR, "scanned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "url": url}
    try:
        polite(url.split("/")[2])
        got = fetch_module.fetch_policy(url)
    except fetch_module.FetchError as exc:
        return {**base, "status": "not_scanned", "why": f"re-fetch failed: {exc}"}
    if got.kind == "pdf":
        sha, scan = hashlib.sha256(got.pdf_bytes).hexdigest(), injection.scan_pdf(got.pdf_bytes)
    else:
        sha, scan = hashlib.sha256(got.text.encode("utf-8")).hexdigest(), injection.scan_text(got.text)
    same = sha == record.get("sha256")
    return {**base, "status": "scanned" if same else "scanned_changed_document", "sha256_matches_read": same,
            **scan.to_dict()}


def main() -> int:
    fetch_module.USER_AGENT = BOT_UA
    paths = [p for p in sorted(OUT_DIR.glob("*.json")) if json.loads(p.read_text()).get("status") == "read_ok"]
    for n, path in enumerate(paths, 1):
        record = json.loads(path.read_text())
        try:
            result = scan_record(record)
        except Exception as exc:  # recorded, never hidden
            result = {"detector": DETECTOR, "status": "not_scanned", "why": f"{type(exc).__name__}: {exc}"[:300]}
        record["detector"] = result
        path.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
        print(f"[{n}/{len(paths)}] {result['status']:26} flagged={result.get('flagged')} {result.get('reasons', '')} "
              f"{path.stem[:50]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
