"""Serve the verification page with the policy page image and the reader's quote boxed (rubric A3).

    .venv/bin/python -m eval.verify_serve          -> open http://127.0.0.1:8765/eval/verify/

A browser can't call the app's API from a file:// page, so this tiny local server does two things: serves the repo's
files (the page, rows.js, the policy PDFs) and answers /api/policy/page with the app's own receipt code
(backend/policy_page.locate: the page as a PNG + one box per line of the quote). Localhost only; no AI calls; nothing
is written to disk.
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, urlparse

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend import policy_page  # noqa: E402

HOST = "127.0.0.1"
PORT = 8765
ALLOWED_PREFIXES = ("/eval/verify/", "/data/policies/", "/api/policy/page")


def page_payload(query: str) -> tuple[int, dict]:
    params = parse_qs(query)
    slug, quote = (params.get("slug") or [""])[0], (params.get("quote") or [""])[0]
    try:
        page = int((params.get("page") or ["0"])[0])
    except ValueError:
        return 400, {"error": "page must be a number"}
    if len(quote) > policy_page.MAX_QUOTE_CHARS:
        quote = quote[:policy_page.MAX_QUOTE_CHARS]
    try:
        return 200, policy_page.locate(slug, page, quote)
    except (LookupError, ValueError) as exc:
        return 404, {"error": str(exc)}


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        url = urlparse(self.path)
        if not url.path.startswith(ALLOWED_PREFIXES):  # only the page, its data and the policy PDFs
            self.send_error(404)
            return
        if url.path == "/api/policy/page":
            status, body = page_payload(url.query)
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, fmt: str, *args) -> None:  # keep the terminal quiet
        return


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args(argv)
    server = ThreadingHTTPServer((HOST, args.port), partial(Handler, directory=str(REPO)))
    print(f"open http://{HOST}:{args.port}/eval/verify/  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
