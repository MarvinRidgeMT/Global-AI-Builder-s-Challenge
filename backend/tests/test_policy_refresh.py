"""Weekly policy refresh check (scripts/policy_refresh.py): re-download each cached policy, compare SHA-256, report.

Never changes cache/policies: a person reviews every change. No network here (the fetcher is stubbed).
"""

import hashlib
import json

from backend.policy_reader.fetch import FetchError, FetchedPolicy
from scripts import policy_refresh as pr

SAME = b"%PDF-1.7 same bytes"


def policy(slug: str, url, data: bytes = SAME) -> pr.CachedPolicy:
    return pr.CachedPolicy(slug=slug, hospital=slug.title(), url=url, sha256=hashlib.sha256(data).hexdigest())


def fetcher(answers):
    def fetch(url):
        got = answers[url]
        if isinstance(got, Exception):
            raise got
        return got
    return fetch


def test_unchanged_changed_unreachable_and_no_url():
    cached = [policy("a", "https://a.example/fap.pdf"), policy("b", "https://b.example/fap.pdf"),
              policy("c", "https://c.example/fap.pdf"), policy("d", None)]
    fetch = fetcher({
        "https://a.example/fap.pdf": FetchedPolicy("pdf", "https://a.example/fap.pdf", pdf_bytes=SAME),
        "https://b.example/fap.pdf": FetchedPolicy("pdf", "https://b.example/fap.pdf", pdf_bytes=b"%PDF new version"),
        "https://c.example/fap.pdf": FetchError("could not find that website", "fetch_failed"),
    })
    rows = {r["slug"]: r for r in pr.check(cached, fetch)}
    assert rows["a"]["status"] == "unchanged"
    assert rows["b"]["status"] == "changed" and rows["b"]["new_sha256"] == hashlib.sha256(b"%PDF new version").hexdigest()
    assert rows["c"]["status"] == "unreachable" and rows["c"]["error"] == "fetch_failed"
    assert rows["d"]["status"] == "no_url"


def test_web_page_policies_hash_the_extracted_text():
    text = "Financial assistance policy text"
    cached = [policy("w", "https://w.example/fap", text.encode("utf-8"))]
    fetch = fetcher({"https://w.example/fap": FetchedPolicy("html_text", "https://w.example/fap", text=text)})
    assert pr.check(cached, fetch)[0]["status"] == "unchanged"


def test_an_unexpected_crash_on_one_policy_is_reported_not_fatal():
    cached = [policy("x", "https://x.example/fap.pdf"), policy("y", "https://y.example/fap.pdf")]
    fetch = fetcher({"https://x.example/fap.pdf": RuntimeError("boom"),
                     "https://y.example/fap.pdf": FetchedPolicy("pdf", "https://y.example/fap.pdf", pdf_bytes=SAME)})
    rows = pr.check(cached, fetch)
    assert [r["status"] for r in rows] == ["unreachable", "unchanged"]


def test_markdown_lists_changed_policies_and_says_nothing_was_updated():
    rows = [{"slug": "b", "hospital": "B Hospital", "url": "https://b.example/fap.pdf", "status": "changed",
             "old_sha256": "a" * 64, "new_sha256": "b" * 64, "error": None}]
    md = pr.markdown(rows)
    assert "B Hospital" in md and "https://b.example/fap.pdf" in md
    assert "not updated" in md.lower()


def test_loads_every_cached_policy_from_the_repo():
    cached = pr.load_cached()
    assert len(cached) >= 20 and all(c.sha256 and len(c.sha256) == 64 for c in cached)
    assert any(c.slug == "fort-healthcare-inc" for c in cached)


def test_main_writes_reports_and_never_touches_the_cache(tmp_path, monkeypatch):
    before = {p.name: p.read_bytes() for p in pr.CACHE_DIR.glob("*__*.json")}
    monkeypatch.setattr(pr, "load_cached", lambda: [policy("a", "https://a.example/fap.pdf")])
    monkeypatch.setattr(pr, "fetch_policy", fetcher({
        "https://a.example/fap.pdf": FetchedPolicy("pdf", "https://a.example/fap.pdf", pdf_bytes=b"%PDF changed")}))
    out, md = tmp_path / "r.json", tmp_path / "r.md"
    assert pr.main(["--json", str(out), "--markdown", str(md)]) == 0
    assert json.loads(out.read_text())["counts"]["changed"] == 1
    assert "Policy refresh" in md.read_text()
    assert {p.name: p.read_bytes() for p in pr.CACHE_DIR.glob("*__*.json")} == before
