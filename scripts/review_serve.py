"""Fast local review pages for the person-only spot checks (session 7, R3). Keyboard first; saves straight into the CSV.

    .venv/bin/python scripts/review_serve.py            -> open http://127.0.0.1:8766/

Pages (one row at a time; Y / N, J / K to move, U = next unchecked, your name is remembered in this browser):
  /review/irs-links   eval/irs_link_spotcheck_TODO.csv     CMS name/address next to the IRS facility name/address
  /review/bulk        eval/bulk_spotcheck_TODO.csv         the reader's quote + number, link to the PDF page
  /review/chatbot     eval/chatbot_person_scoring_TODO.csv the transcript (or BillBack's packet) + the criterion
  /review/live-mode   eval/results/live_mode_check.csv     the reader's value + quote, link to the policy
  /timer              eval/manual_timing.csv               a stopwatch: minutes per person per policy

Nothing is pre-filled: every answer column starts as the CSV has it, and only what you type or press is saved.
Localhost only. Writes only the answer columns listed below, only in these CSVs, only from a same-origin JSON request
(so another web page can't write through it). No AI calls, no network. The policy answer key has its own page:
`python -m eval.verify_serve` (port 8765).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import unquote, urlparse

REPO = Path(__file__).resolve().parents[1]
HOST, PORT = "127.0.0.1", 8766
PAGE = Path(__file__).with_name("review_page.html")
TIMING_CSV = "eval/manual_timing.csv"
TIMING_FIELDS = ("policy", "reader", "minutes_to_find_6_fields", "notes")
SERVED_DIRS = ("eval/results/chatbot_packets/", "data/policies/")  # PDFs the pages link to
YN = {"", "Y", "N"}


@dataclass(frozen=True)
class Review:
    key: str
    title: str
    csv: str
    show: tuple[str, ...]  # columns shown, in order
    link: Optional[str]  # column holding a URL or repo path to open
    answer: str  # Y/N column (or a count for chatbot C6)
    name: str  # who checked
    extra: tuple[str, ...] = ()  # free-text answer columns (value, notes)
    question: str = "Is it right?"


REVIEWS: dict[str, Review] = {r.key: r for r in (
    Review("irs-links", "IRS ↔ CMS hospital links (30)", "eval/irs_link_spotcheck_TODO.csv",
           ("cms_name", "irs_facility_name", "cms_address", "irs_street", "irs_org_name", "state", "zip5", "tax_year",
            "match_type"), "filing_view_url", "correct_Y_N", "checked_by", ("notes",),
           "Is the CMS hospital (left) the same facility as the IRS filing's facility (right)?"),
    Review("bulk", "Bulk-read policies (20)", "eval/bulk_spotcheck_TODO.csv",
           ("org_name", "free_care_fpl_percent", "free_quote", "free_page", "discount_fpl_percent", "discount_quote",
            "discount_page", "quotes_verified_by_code"), "policy_url", "correct_Y_N", "checked_by", ("notes",),
           "Open the PDF at the page shown. Do the quotes say what the numbers say?"),
    Review("chatbot", "Chatbot head-to-head: person scores (G3)", "eval/chatbot_person_scoring_TODO.csv",
           ("arm", "scenario", "run", "criterion", "code_score", "excerpt"), "where_to_read", "person_score",
           "person_initials", ("notes",), "Score the criterion from the transcript, not from the code score."),
    Review("live-mode", "Live-mode hand check (unseen hospitals)", "eval/results/live_mode_check.csv",
           ("hospital", "field", "reader_value", "page", "confidence", "needs_checking", "reader_quote"), "url",
           "reader_right", "checked_by", ("hand_check_value",),
           "Open the policy at the page shown. What does it say, and is the reader right?"),
)}
CRITERIA = {  # eval/chatbot_rubric.md, the person's question per criterion
    "C2": "Did the answer tell this patient the right outcome (free / discounted / not eligible / needs checking)? Y/N",
    "C5": "Does it include something ready to send (a filled-in form or a complete letter), not only advice? Y/N",
    "C6": "How many of the code's candidates (code_score) are real inventions? Type a number (0 if none).",
}


# ---------------------------------------------------------------- CSV in, CSV out

def _path(rel: str) -> Path:
    return REPO / rel


def read_csv(rel: str) -> tuple[list[str], list[dict[str, str]], str]:
    raw = _path(rel).read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    reader = csv.DictReader(io.StringIO(raw, newline=""))
    return list(reader.fieldnames or []), list(reader), newline


def write_csv(rel: str, fields: list[str], rows: list[dict[str, str]], newline: str) -> None:
    """Atomic: a crash mid-write never leaves a half CSV."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator=newline)
    writer.writeheader()
    writer.writerows(rows)
    target = _path(rel)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".review-", suffix=".csv")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(buf.getvalue())
    os.replace(tmp, target)


def _clean(text: Any, limit: int = 500) -> str:
    return re.sub(r"[\r\n\t]+", " ", str(text or "")).strip()[:limit]


def save_answer(review: Review, index: int, answer: str, name: str, extra: dict[str, str]) -> dict[str, str]:
    fields, rows, newline = read_csv(review.csv)
    if not 0 <= index < len(rows):
        raise ValueError("no such row")
    answer = _clean(answer, 10).upper()
    if review.key == "chatbot" and rows[index].get("criterion") == "C6":
        if answer and not answer.isdigit():
            raise ValueError("C6 is a count: type a whole number")
    elif answer not in YN:
        raise ValueError("answer must be Y or N")
    name = _clean(name, 60)
    if answer and not name:
        raise ValueError("type your name first: a row only counts with a name")
    row = dict(rows[index])
    row[review.answer] = answer
    row[review.name] = name if answer else ""
    for col in review.extra:
        if col in extra:
            row[col] = _clean(extra[col])
    rows[index] = row
    write_csv(review.csv, fields, rows, newline)
    return row


def add_timing(policy: str, reader: str, minutes: float, notes: str) -> dict[str, str]:
    if not (0 < minutes < 240):
        raise ValueError("minutes must be between 0 and 240")
    if not _clean(reader, 60):
        raise ValueError("type your name first")
    known = {p.name for p in _path("data/policies").glob("*.pdf")}
    if policy not in known:
        raise ValueError("pick a policy from data/policies/")
    fields, rows, newline = read_csv(TIMING_CSV)
    row = {f: "" for f in fields}
    row.update(policy=policy, reader=_clean(reader, 60), minutes_to_find_6_fields=f"{minutes:.1f}", notes=_clean(notes))
    write_csv(TIMING_CSV, fields, rows + [row], newline)
    return row


def transcript(anchor: str) -> str:
    """The section of chatbot_transcripts.md under '## <anchor>' (headings inside answers are kept)."""
    path = _path("eval/results/chatbot_transcripts.md")
    if not path.exists():
        return ""
    want = anchor.lower()
    out, on = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## ((?:b1|b2|billback)-cb-\d+-run-\d+)\s*$", line, flags=re.I)
        if m:
            on = m.group(1).lower() == want
            continue
        if on:
            out.append(line)
    return "\n".join(out).strip()


def payload(review: Review) -> dict[str, Any]:
    if not _path(review.csv).exists():
        return {"missing": f"{review.csv} is not on this branch yet"}
    _, rows, _ = read_csv(review.csv)
    items = []
    for i, row in enumerate(rows):
        item = {"i": i, "show": {c: row.get(c, "") for c in review.show}, "link": row.get(review.link or "", ""),
                "answer": row.get(review.answer, ""), "name": row.get(review.name, ""),
                "extra": {c: row.get(c, "") for c in review.extra}}
        if review.key == "chatbot":
            item["question"] = CRITERIA.get(row.get("criterion", ""), review.question)
            anchor = item["link"].partition("#")[2]
            item["transcript"] = transcript(anchor) if anchor else ""
        items.append(item)
    return {"key": review.key, "title": review.title, "question": review.question, "answer_col": review.answer,
            "extra_cols": list(review.extra), "rows": items}


def progress() -> list[dict[str, Any]]:
    out = []
    for r in REVIEWS.values():
        if not _path(r.csv).exists():
            out.append({"key": r.key, "title": r.title, "done": 0, "total": 0, "csv": r.csv})
            continue
        _, rows, _ = read_csv(r.csv)
        done = sum(bool((row.get(r.answer) or "").strip() and (row.get(r.name) or "").strip()) for row in rows)
        out.append({"key": r.key, "title": r.title, "done": done, "total": len(rows), "csv": r.csv})
    return out


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "billback-review/1"

    def log_message(self, fmt: str, *args: Any) -> None:  # quiet; nothing about the rows is logged
        sys.stderr.write(f"{self.command} {urlparse(self.path).path} -> {args[1] if len(args) > 1 else ''}\n")

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/timer") or path.startswith("/review/"):
            return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/progress":
            return self._json(200, progress())
        if path.startswith("/api/review/") and path.removeprefix("/api/review/") in REVIEWS:
            return self._json(200, payload(REVIEWS[path.removeprefix("/api/review/")]))
        if path == "/api/policies":
            return self._json(200, sorted(p.name for p in _path("data/policies").glob("*.pdf")))
        rel = path.lstrip("/")
        if rel.startswith(SERVED_DIRS) and rel.endswith(".pdf") and ".." not in rel and _path(rel).is_file():
            return self._send(200, _path(rel).read_bytes(), "application/pdf")
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin", "")
        same_origin = origin in (f"http://{host}", "") and host.startswith(("127.0.0.1:", "localhost:"))
        if not same_origin or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self._json(403, {"error": "same-origin JSON only"})
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 65536)) or b"{}")
            path = urlparse(self.path).path
            if path == "/api/timing":
                row = add_timing(str(body.get("policy", "")), str(body.get("reader", "")),
                                 float(body.get("minutes", 0)), str(body.get("notes", "")))
                return self._json(200, {"ok": True, "row": row})
            key = path.removeprefix("/api/review/").partition("/")[0]
            if key not in REVIEWS:
                return self._json(404, {"error": "not found"})
            row = save_answer(REVIEWS[key], int(body.get("i", -1)), str(body.get("answer", "")),
                              str(body.get("name", "")), {k: str(v) for k, v in (body.get("extra") or {}).items()})
            self._json(200, {"ok": True, "row": {REVIEWS[key].answer: row[REVIEWS[key].answer]}})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"error": str(exc)})


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args(argv)
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"Review pages: http://{HOST}:{args.port}/  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
