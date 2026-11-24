"""Weekly policy refresh check: re-download each cached hospital policy and compare its SHA-256 with the one BillBack read.

    python -m scripts.policy_refresh --json policy_refresh.json --markdown policy_refresh.md

Run by .github/workflows/policy-refresh.yml (weekly + manual). It only REPORTS: it never edits cache/policies.
When a hospital changes its policy, a person reads the new version and re-runs the reader on purpose; the rules the
app uses never change on their own. Downloads go through the same SSRF-safe fetcher as live mode.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.policy_reader.fetch import FetchError, FetchedPolicy, fetch_policy  # noqa: E402

CACHE_DIR = REPO / "cache" / "policies"
STATUSES = ("unchanged", "changed", "unreachable", "no_url")


@dataclass(frozen=True)
class CachedPolicy:
    slug: str
    hospital: str
    url: Optional[str]
    sha256: str


def load_cached() -> list[CachedPolicy]:
    out = []
    for path in sorted(CACHE_DIR.glob("*__*.json")):
        data = json.loads(path.read_text())
        source = data.get("source") or {}
        out.append(CachedPolicy(slug=path.name.split("__", 1)[0], hospital=data.get("hospital_name", ""),
                                url=source.get("url"), sha256=source.get("sha256", "")))
    return out


def _digest(got: FetchedPolicy) -> str:
    """PDFs: the file's bytes. Web-page policies: the extracted text, as the reader hashes them."""
    data = got.pdf_bytes if got.kind == "pdf" else got.text.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def check(cached: list[CachedPolicy], fetch: Callable[[str], FetchedPolicy]) -> list[dict[str, Any]]:
    rows = []
    for policy in cached:
        row: dict[str, Any] = {"slug": policy.slug, "hospital": policy.hospital, "url": policy.url,
                               "old_sha256": policy.sha256, "new_sha256": None, "error": None}
        if not policy.url:
            rows.append({**row, "status": "no_url"})
            continue
        try:
            new = _digest(fetch(policy.url))
        except FetchError as exc:
            rows.append({**row, "status": "unreachable", "error": exc.code})
            continue
        except Exception as exc:  # one broken site must not hide the others; it is listed
            rows.append({**row, "status": "unreachable", "error": type(exc).__name__})
            continue
        rows.append({**row, "new_sha256": new, "status": "unchanged" if new == policy.sha256 else "changed"})
    return rows


def counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {s: sum(r["status"] == s for r in rows) for s in STATUSES}


def markdown(rows: list[dict[str, Any]]) -> str:
    c = counts(rows)
    lines = [
        f"## Policy refresh: {c['changed']} changed, {c['unreachable']} unreachable, {c['unchanged']} unchanged",
        "",
        "BillBack re-downloaded every cached financial assistance policy and compared SHA-256 with the version it read. "
        "**Nothing was updated**: the cached rules are not updated automatically. For each changed policy, a person "
        "should read the new version, re-run the policy reader, check the six fields against the PDF, and commit the "
        "new cache file in a PR.",
        "",
    ]
    for status, title in (("changed", "Changed"), ("unreachable", "Could not download (check by hand)"), ("no_url", "No source URL")):
        hits = [r for r in rows if r["status"] == status]
        if not hits:
            continue
        lines += [f"### {title}", "", "| Hospital | Slug | Source | Detail |", "|---|---|---|---|"]
        for r in hits:
            detail = (f"`{r['old_sha256'][:12]}` → `{(r['new_sha256'] or '')[:12]}`" if status == "changed"
                      else (r["error"] or ""))
            lines.append(f"| {r['hospital']} | `{r['slug']}` | {r['url'] or '—'} | {detail} |")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path, help="write the full report here")
    ap.add_argument("--markdown", type=Path, help="write the issue body here")
    args = ap.parse_args(argv)

    rows = check(load_cached(), fetch_policy)
    report = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "counts": counts(rows), "rows": rows}
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    if args.markdown:
        args.markdown.write_text(markdown(rows) + "\n")
    c = report["counts"]
    print(f"{len(rows)} policies: {c['changed']} changed, {c['unreachable']} unreachable, {c['unchanged']} unchanged, "
          f"{c['no_url']} without a URL. Cache not modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
