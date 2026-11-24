"""scripts/review_serve.py: saves only the answer columns, never pre-fills, refuses cross-site writes."""

import csv
import io
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from scripts import review_serve as rs


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "REPO", tmp_path)
    (tmp_path / "eval" / "results").mkdir(parents=True)
    (tmp_path / "data" / "policies").mkdir(parents=True)
    (tmp_path / "data" / "policies" / "fort.pdf").write_bytes(b"%PDF-1.4 fake")
    with (tmp_path / "eval" / "irs_link_spotcheck_TODO.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cms_id", "cms_name", "irs_facility_name", "filing_view_url", "correct_Y_N", "checked_by", "notes"])
        w.writerow(["010007", "MIZELL MEMORIAL", "MIZELL MEMORIAL HOSPITAL INC", "https://example.org/x", "", "", ""])
        w.writerow(["180013", "THE MEDICAL CENTER, BOWLING GREEN", "THE MEDICAL CENTER AT BOWLING GREEN", "", "", "", ""])
    (tmp_path / "eval" / "manual_timing.csv").write_text("policy,reader,minutes_to_find_6_fields,notes\n")
    return tmp_path


def _rows(path):
    return list(csv.DictReader(path.open(newline="")))


def test_payload_shows_rows_with_blank_answers(repo):
    data = rs.payload(rs.REVIEWS["irs-links"])
    assert [r["answer"] for r in data["rows"]] == ["", ""]  # nothing pre-filled
    assert data["rows"][1]["show"]["cms_name"] == "THE MEDICAL CENTER, BOWLING GREEN"


def test_save_answer_writes_only_answer_columns(repo):
    path = repo / "eval" / "irs_link_spotcheck_TODO.csv"
    rs.save_answer(rs.REVIEWS["irs-links"], 1, "y", "B", {"notes": "same address", "cms_name": "HACKED"})
    rows = _rows(path)
    assert rows[1]["correct_Y_N"] == "Y" and rows[1]["checked_by"] == "B" and rows[1]["notes"] == "same address"
    assert rows[1]["cms_name"] == "THE MEDICAL CENTER, BOWLING GREEN"  # not an answer column: untouched
    assert rows[0]["correct_Y_N"] == ""
    assert rs.progress()[0]["done"] == 1


@pytest.mark.parametrize("answer, name, error", [("maybe", "B", "Y or N"), ("Y", "", "name")])
def test_save_answer_validates(repo, answer, name, error):
    with pytest.raises(ValueError, match=error):
        rs.save_answer(rs.REVIEWS["irs-links"], 0, answer, name, {})


def test_add_timing_appends_a_row(repo):
    rs.add_timing("fort.pdf", "C", 7.25, "")
    assert _rows(repo / "eval" / "manual_timing.csv") == [
        {"policy": "fort.pdf", "reader": "C", "minutes_to_find_6_fields": "7.2", "notes": ""}]
    with pytest.raises(ValueError):
        rs.add_timing("../../etc/passwd", "C", 5, "")


def test_transcript_section_keeps_headings_inside_the_answer(repo):
    (repo / "eval" / "results" / "chatbot_transcripts.md").write_text(
        "# T\n\n## b1-CB-01-run-1\n\nanswer one\n## 1. Step inside the answer\nmore\n\n## b1-CB-01-run-2\n\nother\n")
    assert rs.transcript("b1-cb-01-run-1") == "answer one\n## 1. Step inside the answer\nmore"


def test_http_refuses_cross_site_posts(repo):
    server = ThreadingHTTPServer(("127.0.0.1", 0), rs.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    def post(headers):
        req = urllib.request.Request(base + "/api/review/irs-links", method="POST", headers=headers,
                                     data=json.dumps({"i": 0, "answer": "Y", "name": "B"}).encode())
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as exc:
            return exc.code

    try:
        assert post({"Content-Type": "text/plain"}) == 403
        assert post({"Content-Type": "application/json", "Origin": "https://evil.example"}) == 403
        assert _rows(repo / "eval" / "irs_link_spotcheck_TODO.csv")[0]["correct_Y_N"] == ""
        assert post({"Content-Type": "application/json", "Origin": base}) == 200
        assert _rows(repo / "eval" / "irs_link_spotcheck_TODO.csv")[0]["correct_Y_N"] == "Y"
        assert urllib.request.urlopen(base + "/data/policies/fort.pdf").read().startswith(b"%PDF")
    finally:
        server.shutdown()
