"""Smoke test a deployed BillBack: no API key, no patient data, a handful of requests.

    python scripts/smoke_live.py https://billback-ten.vercel.app
    python scripts/smoke_live.py https://<preview>.vercel.app --out eval/results/smoke_live_preview.json
    python scripts/smoke_live.py <url> --skip-rate-limit      # don't push /api/policy/manual into a 429

What it sends: the fictional sample bill the site itself serves (/samples/sample-bill.jpg), a made-up household
(3 people, $30,000), and typed-in policy limits for a made-up hospital (rate-limit check). Nothing about a real
person. Calls the model only if the deployment reads the sample bill live (it says so: check "sample bill").

Prints a pass/fail table and writes JSON (default eval/results/smoke_live.json). Exit 1 if any check FAILs.
WARN = works, but not the way the release checklist wants it (e.g. the sample was read live, not from the cache).
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

import httpx

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO / "eval" / "results" / "smoke_live.json"
USER_AGENT = "billback-smoke-test/1"
SAMPLE_PATH = "/samples/sample-bill.jpg"
HOUSEHOLD = {"household_size": 3, "annual_income": 30000}
PACKET_TITLES = {"en": "Request for Financial Assistance", "es": "Solicitud de asistencia financiera"}
NOT_FOUND_TEXT = "could not be found"
PAGE_HEADERS = {  # header -> what a production page must send (S3)
    "content-security-policy": "frame-ancestors 'none'",
    "strict-transport-security": "max-age=",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "permissions-policy": "camera=",
}
API_HEADERS = {
    "content-security-policy": "default-src 'none'",
    "strict-transport-security": "max-age=",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
}
RATE_LIMIT_TRIES = 40  # policy_manual allows 30 per 10 minutes per client (backend/rate_limit.py)


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # PASS / FAIL / WARN / SKIP
    detail: str


@dataclass
class Flow:
    """What the sample-bill flow learned, passed from one check to the next."""
    sample: Optional[bytes] = None
    bill: Optional[dict[str, Any]] = None
    slug: Optional[str] = None
    state: Optional[str] = None
    eligibility: Optional[dict[str, Any]] = None


def _envelope(resp: httpx.Response) -> dict[str, Any]:
    try:
        body = resp.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _missing_headers(headers: httpx.Headers, wanted: dict[str, str]) -> list[str]:
    return [name for name, needle in wanted.items() if needle not in headers.get(name, "")]


# ---------------------------------------------------------------- the checks

def check_health(client: httpx.Client, flow: Flow) -> Check:
    resp = client.get("/api/health")
    ok = resp.status_code == 200 and _envelope(resp).get("data", {}).get("ok") is True
    return Check("api health", "PASS" if ok else "FAIL", f"HTTP {resp.status_code}")


def check_home(client: httpx.Client, flow: Flow) -> Check:
    resp = client.get("/")
    html = resp.text
    if resp.status_code != 200 or "<title>" not in html or "BillBack" not in html:
        return Check("home page renders", "FAIL", f"HTTP {resp.status_code}")
    nonce = re.search(r"'nonce-([^']+)'", resp.headers.get("content-security-policy", ""))
    if not nonce:
        return Check("home page renders", "WARN", "renders, but no per-request CSP nonce (old build?)")
    scripts = re.findall(r"<script\b[^>]*>", html)
    unsigned = [tag for tag in scripts if f'nonce="{nonce.group(1)}"' not in tag]
    if unsigned:
        return Check("home page renders", "FAIL", f"{len(unsigned)}/{len(scripts)} script tags lack this request's nonce")
    return Check("home page renders", "PASS", f"{len(scripts)} script tags, all carry the request's nonce")


def check_page_headers(client: httpx.Client, flow: Flow) -> Check:
    resp = client.get("/")
    missing = _missing_headers(resp.headers, PAGE_HEADERS)
    if resp.headers.get("x-frame-options", "").upper() != "DENY":
        missing.append("x-frame-options")
    return Check("security headers (page)", "FAIL" if missing else "PASS",
                 "missing/wrong: " + ", ".join(missing) if missing else "CSP, HSTS, nosniff, referrer, permissions, DENY")


def check_api_headers(client: httpx.Client, flow: Flow) -> Check:
    resp = client.get("/api/health")
    missing = _missing_headers(resp.headers, API_HEADERS)
    return Check("security headers (API)", "FAIL" if missing else "PASS",
                 "missing/wrong: " + ", ".join(missing) if missing else "CSP default-src 'none', HSTS, nosniff, referrer")


def check_version(client: httpx.Client, flow: Flow) -> Check:
    """The commit the backend runs: decision.versions.engine_version (VERCEL_GIT_COMMIT_SHA on a Git deploy)."""
    if not flow.eligibility:
        return Check("version / commit", "SKIP", "no eligibility answer to read it from")
    versions = (flow.eligibility.get("decision") or {}).get("versions") or {}
    version = versions.get("engine_version")
    if not version:
        return Check("version / commit", "WARN", "this build's answers carry no decision record (pre-S2 build)")
    looks_like_sha = bool(re.fullmatch(r"[0-9a-f]{7,40}", version))
    return Check("version / commit", "PASS" if looks_like_sha else "WARN",
                 f"engine_version={version}" + ("" if looks_like_sha else " (no Git SHA: CLI deploy, not Git-connected)"))


def check_sample_bill(client: httpx.Client, flow: Flow) -> Check:
    sample = client.get(SAMPLE_PATH)
    if sample.status_code != 200:
        return Check("sample bill", "FAIL", f"{SAMPLE_PATH} HTTP {sample.status_code}")
    flow.sample = sample.content
    # ?simulate=ai_down is ignored unless DEMO_TRIGGERS=1, so this one read also proves the triggers are off.
    resp = client.post("/api/bill/read", params={"simulate": "ai_down"},
                       files={"file": ("sample-bill.jpg", flow.sample, "image/jpeg")})
    env = _envelope(resp)
    if (env.get("code") == "ai_unavailable" and "simulated" in json.dumps(env)) or resp.status_code == 503:
        return Check("sample bill", "FAIL", f"HTTP {resp.status_code} {env.get('code')}: demo triggers look ON")
    if resp.status_code != 200 or not env.get("success"):
        return Check("sample bill", "FAIL", f"HTTP {resp.status_code} {env.get('code') or resp.text[:120]}")
    flow.bill = env.get("data") or {}
    name = ((flow.bill.get("fields") or {}).get("hospital_name") or {}).get("value")
    if env.get("source") == "cache" and "sample_bill" in (env.get("cached") or []):
        return Check("sample bill", "PASS", f"read from the saved sample ({name}); R1 badge data: cached=sample_bill")
    if flow.bill.get("cached"):
        return Check("sample bill", "WARN", f"saved reading ({name}) but the envelope has no source/cached for the R1 badge")
    return Check("sample bill", "WARN", f"read LIVE by the model ({name}): costs money, no saved-result badge")


def check_hospital_match(client: httpx.Client, flow: Flow) -> Check:
    fields = (flow.bill or {}).get("fields") or {}
    name = (fields.get("hospital_name") or {}).get("value")
    address = (fields.get("hospital_address") or {}).get("value")
    if not name:
        return Check("hospital match", "SKIP", "no bill fields")
    resp = client.post("/api/hospitals/match", json={"hospital_name": name, "hospital_address": address})
    data = _envelope(resp).get("data") or {}
    if resp.status_code == 200 and data.get("matched"):
        flow.slug, flow.state = data.get("slug"), data.get("bill_state") or "WI"
        return Check("hospital match", "PASS", f"{name} -> {flow.slug}")
    hospitals = _envelope(client.get("/api/hospitals")).get("data") or []  # older builds: pick it from the list
    hit = next((h for h in hospitals if name.split()[0].lower() in h.get("name", "").lower()), None)
    if hit:
        flow.slug, flow.state = hit["slug"], hit.get("state") or "WI"
        return Check("hospital match", "WARN", f"/api/hospitals/match HTTP {resp.status_code}; picked {flow.slug} from the list")
    return Check("hospital match", "FAIL", f"HTTP {resp.status_code}, {name} not found")


def check_eligibility(client: httpx.Client, flow: Flow) -> Check:
    if not flow.slug:
        return Check("eligibility (saved policy)", "SKIP", "no hospital")
    resp = client.post("/api/eligibility", json={"hospital_slug": flow.slug, "state": flow.state, **HOUSEHOLD})
    env = _envelope(resp)
    if resp.status_code != 200 or not env.get("success"):
        return Check("eligibility (saved policy)", "FAIL", f"HTTP {resp.status_code} {env.get('code')}")
    flow.eligibility = env["data"]
    status = flow.eligibility.get("status")
    badge = "saved_policy" in (env.get("cached") or [])
    return Check("eligibility (saved policy)", "PASS" if badge else "WARN",
                 f"{status} at {flow.eligibility.get('percent_of_fpl')}% FPL"
                 + ("; R1 badge data: cached=saved_policy" if badge else "; envelope has no cached=saved_policy"))


def _packet(client: httpx.Client, flow: Flow, lang: str) -> Check:
    name = f"packet PDF ({lang.upper()})"
    if not flow.eligibility or not flow.bill:
        return Check(name, "SKIP", "no eligibility answer")
    fields = flow.bill.get("fields") or {}
    evidence = flow.eligibility.get("evidence") or {}
    body = {
        "bill": {k: (fields.get(k) or {}).get("value") or "" for k in
                 ("hospital_name", "hospital_address", "amount_due", "service_date", "account_number")},
        "hospital_slug": flow.slug, "state": flow.state, "lang": lang, **HOUSEHOLD,
        "eligibility": {"status": flow.eligibility.get("status"), "percent_of_fpl": flow.eligibility.get("percent_of_fpl"),
                        "quote": evidence.get("quote") or "", "page": evidence.get("page"),
                        "fpl_year": flow.eligibility.get("fpl_year")},
    }
    resp = client.post("/api/packet", json=body)
    if resp.status_code != 200 or not resp.content.startswith(b"%PDF"):
        return Check(name, "FAIL", f"HTTP {resp.status_code} {resp.headers.get('content-type')}")
    from pypdf import PdfReader  # in requirements.txt; imported here so --help works without it
    text = " ".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(resp.content)).pages)
    flat = re.sub(r"\s+", " ", text)
    wanted = [PACKET_TITLES[lang], fields.get("hospital_name", {}).get("value") or ""]
    missing = [w for w in wanted if w and w.lower() not in flat.lower()]
    return Check(name, "FAIL" if missing else "PASS",
                 f"{len(resp.content) // 1024} KB" + (f"; missing text: {missing}" if missing else "; title + hospital found"))


def check_packet_en(client: httpx.Client, flow: Flow) -> Check:
    return _packet(client, flow, "en")


def check_packet_es(client: httpx.Client, flow: Flow) -> Check:
    return _packet(client, flow, "es")


def _page(client: httpx.Client, path: str) -> tuple[int, bool]:
    resp = client.get(path)
    return resp.status_code, NOT_FOUND_TEXT in resp.text


def check_states_hidden(client: httpx.Client, flow: Flow) -> Check:
    code, not_found = _page(client, "/states")
    if code == 404:
        return Check("/states hidden in production", "PASS", "HTTP 404")
    if not_found:
        return Check("/states hidden in production", "WARN", f"shows 'not found' but answers HTTP {code}")
    return Check("/states hidden in production", "FAIL", f"HTTP {code}: the page is public")


def _public_page(path: str) -> Callable[[httpx.Client, Flow], Check]:
    def check(client: httpx.Client, flow: Flow) -> Check:
        code, not_found = _page(client, path)
        if code == 200 and not not_found:
            return Check(f"{path} up", "PASS", "HTTP 200")
        return Check(f"{path} up", "FAIL", f"HTTP {code}" + (" (not found page)" if not_found else ""))
    return check


def check_rate_limit(client: httpx.Client, flow: Flow) -> Check:
    """Typed-in limits for a made-up hospital (plain code, no AI) until the limiter answers 429."""
    body = {"hospital_name": "Smoke Test Hospital", "state": "WI", "free_max_percent": 200}
    for attempt in range(1, RATE_LIMIT_TRIES + 1):
        resp = client.post("/api/policy/manual", json=body)
        if resp.status_code == 429:
            retry = resp.headers.get("retry-after")
            return Check("rate limit", "PASS" if retry else "FAIL",
                         f"429 after {attempt} requests, Retry-After={retry}")
        if resp.status_code not in (200, 201):
            return Check("rate limit", "FAIL", f"HTTP {resp.status_code} on request {attempt}")
    return Check("rate limit", "FAIL", f"no 429 after {RATE_LIMIT_TRIES} requests (limiter off, or per-instance)")


CHECKS: list[Callable[[httpx.Client, Flow], Check]] = [
    check_health, check_home, check_page_headers, check_api_headers,
    check_sample_bill, check_hospital_match, check_eligibility, check_version, check_packet_en, check_packet_es,
    check_states_hidden, _public_page("/trust"), _public_page("/navigators"),
]


def run(client: httpx.Client, rate_limit: bool = True) -> list[Check]:
    flow, results = Flow(), []
    for check in CHECKS + ([check_rate_limit] if rate_limit else []):
        name = getattr(check, "__name__", "check")
        try:
            results.append(check(client, flow))
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            results.append(Check(name.removeprefix("check_").replace("_", " "), "FAIL", f"{type(exc).__name__}: {exc}"))
    return results


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base_url")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--label", default="", help="free text saved with the run, e.g. 'baseline: old EvoHacks build'")
    ap.add_argument("--skip-rate-limit", action="store_true", help="don't send the requests that trigger a 429")
    args = ap.parse_args(argv)

    base = args.base_url.rstrip("/")
    started = time.perf_counter()
    with httpx.Client(base_url=base, timeout=90, follow_redirects=False, headers={"User-Agent": USER_AGENT}) as client:
        results = run(client, rate_limit=not args.skip_rate_limit)
    width = max(len(c.name) for c in results)
    for c in results:
        print(f"{c.status:<5} {c.name:<{width}}  {c.detail}")
    counts = {s: sum(c.status == s for c in results) for s in ("PASS", "FAIL", "WARN", "SKIP")}
    print(" · ".join(f"{k} {v}" for k, v in counts.items()))
    record = {"base_url": base, "label": args.label, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "seconds": round(time.perf_counter() - started, 1), "counts": counts, "checks": [asdict(c) for c in results]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"wrote {args.out.relative_to(REPO) if args.out.is_relative_to(REPO) else args.out}")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
