"""G4: a second, independent check of the policy reader with Claude's Citations API.

Docs read 2026-11-24 (https://platform.claude.com/docs/en/build-with-claude/citations):
* Citations and structured outputs are incompatible (400 error), so this is a separate plain-text call.
* PDF citations are `page_location` with `cited_text`, `start_page_number` (1-indexed) and `end_page_number` (exclusive).
* Cost: slightly more input tokens (system additions + chunking); `cited_text` does not count toward output tokens.

For each read policy PDF (the 22 cached first, then G2's bulk reads, re-fetched and checked against their saved sha256),
ask one question with citations on, parse the cited spans, and let plain code compare the numbers and pages with the
reader's structured output and its verified quote pages. The production reader is not changed.

    .venv/bin/python -m eval.citations_check            # live, capped by CITATIONS_BUDGET_USD (default 5)
    .venv/bin/python -m eval.citations_check --offline  # re-score saved responses
Writes eval/results/citations_check.json + .md.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from eval.common import REPO, RESULTS, git_commit, load_result, save_result

NAME = "citations_check"
MODEL = "claude-sonnet-5-5"
DOCS_URL = "https://platform.claude.com/docs/en/build-with-claude/citations"
QUESTION = ("What household income limit, as a percent of the federal poverty guidelines, qualifies for free care? "
            "For discounted care?\n\nAnswer in exactly two lines and cite the policy for each:\n"
            "FREE: <number>% (or NONE if the policy gives no such limit)\nDISCOUNT: <number>% (or NONE)")
PDF_DIRS = (REPO / "data" / "policies", REPO / "data" / "real-policies", REPO / "cache")
BULK = REPO / "data" / "bulk_policies"
EST_COST = 0.08


def _pdf_by_sha() -> dict[str, Path]:
    out: dict[str, Path] = {}
    for folder in PDF_DIRS:
        for path in folder.rglob("*.pdf"):
            out.setdefault(hashlib.sha256(path.read_bytes()).hexdigest(), path)
    return out


def _reader_view(rules: dict[str, Any]) -> dict[str, Any]:
    view = {}
    for key in ("free_care", "discount"):
        block = rules.get(key) or {}
        ev = block.get("evidence") or {}
        pct = block.get("fpl_max_percent")
        view[key] = {"percent": int(round(pct)) if isinstance(pct, (int, float)) else None, "page": ev.get("page"),
                     "verified": ev.get("verified"), "quote": ev.get("quote")}
    return view


def targets() -> list[dict[str, Any]]:
    """(name, rules, how to get the PDF). Cached policies first (local PDFs), then G2 PDFs (re-fetch by URL)."""
    by_sha = _pdf_by_sha()
    out = []
    index = json.loads((REPO / "cache" / "policies" / "index.json").read_text())["hospitals"]
    for h in index:
        rules = json.loads((REPO / "cache" / "policies" / h["file"]).read_text())
        sha = (rules.get("source") or {}).get("sha256")
        out.append({"name": h["slug"], "source": "cache", "rules": rules, "sha256": sha,
                    "pdf_path": str(by_sha[sha].relative_to(REPO)) if sha in by_sha else None, "url": h.get("source_url")})
    if BULK.exists():
        for path in sorted(BULK.glob("*.json")):
            rec = json.loads(path.read_text())
            det = rec.get("detector")
            if isinstance(det, dict) and det.get("flagged"):  # excluded by backend/security/injection.py (S1)
                continue
            if rec.get("status") == "read_ok" and rec.get("kind") == "pdf":
                out.append({"name": path.stem, "source": "bulk", "rules": rec["rules"], "sha256": rec.get("sha256"),
                            "pdf_path": None, "url": rec.get("final_url")})
    return out


def _pdf_bytes(t: dict[str, Any]) -> tuple[Optional[bytes], Optional[str]]:
    if t["pdf_path"]:
        return (REPO / t["pdf_path"]).read_bytes(), None
    if not t["url"]:
        return None, "no_pdf"
    from backend.policy_reader import fetch as fetch_module

    fetch_module.USER_AGENT = "BillBack research bot (hackathon project); contact: TODO(A)"
    try:
        time.sleep(1.0)  # politeness: at most one request per second (sequential run)
        got = fetch_module.fetch_policy(t["url"])
    except fetch_module.FetchError as exc:
        return None, f"refetch_failed: {exc}"
    if got.kind != "pdf":
        return None, "not_pdf_on_refetch"
    if hashlib.sha256(got.pdf_bytes).hexdigest() != t["sha256"]:
        return None, "pdf_changed_since_read"
    return got.pdf_bytes, None


def ask(client, pdf: bytes) -> dict[str, Any]:
    t0 = time.perf_counter()
    resp = client.messages.create(
        model=MODEL, max_tokens=2000,
        messages=[{"role": "user", "content": [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                            "data": base64.standard_b64encode(pdf).decode("ascii")},
             "title": "Hospital financial assistance policy", "citations": {"enabled": True}},
            {"type": "text", "text": QUESTION}]}])
    blocks = []
    for b in resp.content:
        if getattr(b, "type", "") != "text":
            continue
        cites = [{"cited_text": c.cited_text, "start_page_number": getattr(c, "start_page_number", None),
                  "end_page_number": getattr(c, "end_page_number", None), "type": c.type}
                 for c in (getattr(b, "citations", None) or [])]
        blocks.append({"text": b.text, "citations": cites})
    from backend.pricing import estimate_cost_usd

    cost = estimate_cost_usd(MODEL, resp.usage.input_tokens, resp.usage.output_tokens) or 0.0
    return {"blocks": blocks, "input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
            "cost_usd": round(cost, 5), "seconds": round(time.perf_counter() - t0, 2), "model": resp.model}


_LABEL = re.compile(r"\b(FREE|DISCOUNT)\s*:", re.I)
_FIRST_ANSWER = re.compile(r"^\s*\**\s*(NONE|[^\n]*?(\d{2,3}(?:\.\d+)?)\s*%)", re.I)


def parse(blocks: list[dict[str, Any]]) -> dict[str, Any]:
    """Split the joined answer into the FREE and DISCOUNT lines and attach each block's citations to the line it falls
    in. The API often returns the label ("FREE: ") and the cited value ("200%") as separate text blocks."""
    out = {"free_care": {"percent": None, "all_percents": [], "pages": [], "cited": []},
           "discount": {"percent": None, "all_percents": [], "pages": [], "cited": []}}
    full = "".join(b["text"] for b in blocks)
    labels = [(m.start(), "free_care" if m.group(1).upper() == "FREE" else "discount", m.end()) for m in _LABEL.finditer(full)]
    for i, (_, key, after) in enumerate(labels):
        line_end = labels[i + 1][0] if i + 1 < len(labels) else len(full)
        line = full[after:line_end]
        out[key]["all_percents"] = [int(round(float(x))) for x in re.findall(r"(\d{2,3}(?:\.\d+)?)\s*%", line)]
        first = _FIRST_ANSWER.match(line)
        if first and first.group(1).upper() != "NONE" and first.group(2):
            out[key]["percent"] = int(round(float(first.group(2))))
    offset = 0
    for b in blocks:
        owner = None
        end = offset + len(b["text"])
        for start, key, _ in labels:
            if start < end:  # the last label that starts before this block ends owns its citations
                owner = key
        offset = end
        if owner is None:
            continue
        for c in b["citations"]:
            if c["start_page_number"] is not None:
                out[owner]["pages"].extend(range(c["start_page_number"], (c["end_page_number"] or c["start_page_number"] + 1)))
            out[owner]["cited"].append(c["cited_text"])
    for v in out.values():
        v["pages"] = sorted(set(v["pages"]))
    return out


def score(reader: dict[str, Any], cited: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for key in ("free_care", "discount"):
        r, c = reader[key], cited[key]
        comparable = r["percent"] is not None or c["percent"] is not None
        agree = r["percent"] == c["percent"]
        same_page = bool(r["page"] and c["pages"] and int(r["page"]) in c["pages"])
        number_in_cited_text = c["percent"] is None or any(re.search(rf"\b{c['percent']}\s*%", t or "") for t in c["cited"])
        out[key] = {"reader_percent": r["percent"], "cited_percent": c["percent"], "agree": agree,
                    "comparable": comparable, "reader_page": r["page"], "cited_pages": c["pages"],
                    "same_page": same_page if r["page"] and c["pages"] else None,
                    "number_in_cited_text": number_in_cited_text, "reader_quote": r["quote"], "cited_text": c["cited"][:3]}
    return out


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    done = [r for r in rows if r.get("score")]
    out = {}
    for key in ("free_care", "discount"):
        comp = [r["score"][key] for r in done if r["score"][key]["comparable"]]
        pages = [r["score"][key] for r in done if r["score"][key]["same_page"] is not None]
        out[key] = {"agree": sum(s["agree"] for s in comp), "comparable": len(comp),
                    "same_page": sum(bool(s["same_page"]) for s in pages), "page_comparable": len(pages),
                    "number_found_in_cited_text": sum(s["number_in_cited_text"] for s in comp)}
    return out


def write_md(p: dict[str, Any]) -> None:
    f, d = p["summary"]["free_care"], p["summary"]["discount"]
    lines = ["# Second check with the Citations API (G4)", "",
             f"Generated {p['generated_at']} · commit {p['git_commit']} · `{MODEL}` with `citations: {{enabled: true}}` · "
             f"docs: {DOCS_URL}", "",
             f"**Two independent checks agree: {f['agree']}/{f['comparable']} (free), {d['agree']}/{d['comparable']} "
             f"(discount); same page: {f['same_page'] + d['same_page']}/{f['page_comparable'] + d['page_comparable']}.**", "",
             f"Policies checked: {p['checked']} of {p['candidates']} ({p['by_source']}) · skipped: {p['skipped']} · "
             f"cost ${p['cost_usd']:.2f} of the ${p['budget_usd']:.2f} cap · median {p['seconds_median']} s per call.", "",
             (f"Excluded after the live run (flagged by the hidden-instruction detector): {', '.join(p['excluded_after_run'])}. "
              "Their API cost is still counted." if p.get("excluded_after_run") else ""), "",
             "The production reader is not changed. Agreement = the cited answer's number equals the reader's number "
             "(both NONE counts as agreement); same page = the reader's verified quote page is among the cited pages.", "",
             "## Disagreements (both sides shown; not a verdict)", ""]
    for r in p["rows"]:
        if not r.get("score"):
            continue
        for key, label in (("free_care", "free care"), ("discount", "discounted care")):
            s = r["score"][key]
            if s["comparable"] and not s["agree"]:
                lines += [f"### {r['name']}: {label}", "",
                          f"- Reader: **{s['reader_percent']}%**, page {s['reader_page']}, quote \"{(s['reader_quote'] or '')[:180]}\"",
                          f"- Citations answer: **{s['cited_percent']}%**, pages {s['cited_pages']}, cited "
                          f"\"{' … '.join(t[:120] for t in s['cited_text'])}\"", ""]
    lines += ["## Skipped", "", *[f"- {r['name']}: {r['skipped']}" for r in p["rows"] if r.get("skipped")]]
    (RESULTS / f"{NAME}.md").write_text("\n".join(lines) + "\n")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args(argv)
    cap = float(os.getenv("CITATIONS_BUDGET_USD") or 5)
    ts = targets()
    if args.offline:
        saved = load_result(NAME)
        if not saved:
            print("no saved run")
            return 1
        names = {t["name"] for t in ts}
        rows = [r for r in saved["rows"] if r["name"] in names]  # drops policies excluded since the live run
        excluded = sorted({r["name"] for r in saved["rows"]} - names)
    else:
        import anthropic
        from dotenv import load_dotenv

        load_dotenv()
        client = anthropic.Anthropic(max_retries=2, timeout=300)
        rows, spent = [], 0.0
        for t in ts:
            row = {"name": t["name"], "source": t["source"], "url": t["url"], "reader": _reader_view(t["rules"])}
            if spent + EST_COST > cap:
                rows.append({**row, "skipped": "budget"})
                continue
            pdf, why = _pdf_bytes(t)
            if pdf is None:
                rows.append({**row, "skipped": why})
                continue
            try:
                row["response"] = ask(client, pdf)
            except Exception as exc:  # recorded, never hidden
                rows.append({**row, "skipped": f"api_error: {type(exc).__name__}: {str(exc)[:200]}"})
                continue
            spent += row["response"]["cost_usd"]
            rows.append(row)
            print(f"{t['name'][:40]:40} ${spent:.2f}", flush=True)
    for r in rows:
        if r.get("response"):
            r["parsed"] = parse(r["response"]["blocks"])
            r["score"] = score(r["reader"], r["parsed"])
    done = [r for r in rows if r.get("response")]
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "git_commit": git_commit(),
               "model": MODEL, "docs": DOCS_URL, "question": QUESTION, "budget_usd": cap,
               "docs_confirmed": ["citations + structured outputs -> 400; separate plain-text call",
                                  "PDF citations: page_location, cited_text, 1-indexed start, exclusive end page",
                                  "cost: slight input increase; cited_text not counted as output tokens"],
               "candidates": len(ts), "checked": len(done),
               "excluded_after_run": excluded if args.offline else [],
               "by_source": {s: sum(r["source"] == s for r in done) for s in ("cache", "bulk")},
               "skipped": sum(bool(r.get("skipped")) for r in rows),
               "cost_usd": round(sum(r["response"]["cost_usd"] for r in (saved["rows"] if args.offline else rows)
                                     if r.get("response")), 4),  # every call made, including excluded documents
               "seconds_median": round(statistics.median(r["response"]["seconds"] for r in done), 1) if done else None,
               "summary": summarize(rows), "rows": rows}
    if args.offline:
        payload["generated_at"] = saved["generated_at"]
        payload["rescored_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save_result(NAME, payload)
    write_md(payload)
    s = payload["summary"]
    print(f"agree free {s['free_care']['agree']}/{s['free_care']['comparable']}, discount "
          f"{s['discount']['agree']}/{s['discount']['comparable']}; cost ${payload['cost_usd']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
