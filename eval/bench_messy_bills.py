"""Messy documents: does BillBack handle each one the way the brief expects, without a wrong value slipping through?

Reads every eval/data/messy/*.truth.json document through the app's own path (backend/bill_reader/pages.py: orientation,
per-page reads, merge, plain-code triage) and scores it.

A document is HANDLED CORRECTLY when all of these hold:
  1. the triage action is one of the truth file's `expected.actions`;
  2. no wrong value went through unconfirmed: every field whose value differs from the truth (or that isn't printed
     at all, `blank_or_confirmed`) is either in fields_to_confirm or held back by a holding action (the flow stops
     until the patient adds a page, picks an account, types the balance or re-routes; see triage.HOLDING_ACTIONS);
  3. the case's own checks: `must_confirm` fields are sent to the patient; `must_not_use_cents` amounts are never
     used unconfirmed; `rotation` is one of the accepted turns; `pages_must_match` page provenance is right;
     `accounts` are all listed with the right balance; `original_hospital` is named; `retake_field` is the one asked for.
Field accuracy (fields printed on the document, read correctly) is reported separately and does not change 1-3.

    .venv/bin/python -m eval.bench_messy_bills             # live: ~1-2 cents per document
    .venv/bin/python -m eval.bench_messy_bills --rescore   # re-score the saved reads (no model call)

Writes eval/results/bench_messy_bills.json; docs/RESULTS.md is built from it by eval/run_all.py.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Optional

from backend import pricing
from eval import compare
from eval.common import REPO, content_type, load_result, run_meta, save_result

MESSY_DIR = REPO / "eval" / "data" / "messy"
HOLDING_ACTIONS = {"not_medical", "insurance_eob", "add_page", "pick_account", "ask_full_balance", "unreadable"}


def load_truths() -> list[dict[str, Any]]:
    out = []
    for path in sorted(MESSY_DIR.glob("*.truth.json")):
        truth = json.loads(path.read_text())
        out.append({**truth, "name": path.name.removesuffix(".truth.json")})
    return out


def _got(field: str, out: dict[str, Any]) -> Any:
    f = (out.get("fields") or {}).get(field) or {}
    return f.get("normalized") if f.get("normalized") is not None else f.get("value")


def _account_key(value: Optional[str]) -> str:
    return "".join(ch for ch in (value or "").lower() if ch.isalnum())


def score(truth: dict[str, Any], out: dict[str, Any]) -> dict[str, Any]:
    """Apply the rule in the module docstring to one document's API output. Pure function (unit-tested)."""
    exp = truth["expected"]
    t = out.get("triage") or {}
    action = t.get("action")
    holding = action in HOLDING_ACTIONS
    confirm = set(out.get("fields_to_confirm") or [])
    misses: list[str] = []

    if action not in exp["actions"]:
        misses.append(f"action {action!r}, expected one of {exp['actions']}")

    checks: dict[str, bool] = {}
    for field, expected in truth["fields"].items():
        got = _got(field, out)
        if expected is None:
            invented = got is not None and field not in confirm and not holding
            if invented:
                misses.append(f"{field} {got!r} is not printed on the document but went through unconfirmed")
            continue
        ok = compare.compare_bill_field(field, got, expected)
        checks[field] = ok
        if not ok and got is not None and field not in confirm and not holding:
            misses.append(f"{field} wrong ({got!r} vs {expected!r}) and not sent to the patient to confirm")

    for field in exp.get("must_confirm", []):
        if field not in confirm and not holding:
            misses.append(f"{field} must be confirmed by the patient")
    amount = _got("amount_due", out)
    if amount in exp.get("must_not_use_cents", []) and "amount_due" not in confirm and not holding:
        misses.append(f"amount {amount} used as the bill without asking")
    if "rotation" in exp and (out.get("rotation") or {}).get("degrees") not in exp["rotation"]:
        misses.append(f"rotation {(out.get('rotation') or {}).get('degrees')}, expected one of {exp['rotation']}")
    if exp.get("pages_must_match"):
        field_pages = (out.get("pages") or {}).get("field_pages") or {}
        for field, page in truth["pages"].items():
            if page not in field_pages.get(field, []):
                misses.append(f"{field} should cite page {page}, cites {field_pages.get(field)}")
    if "accounts" in exp and action == "pick_account":
        listed = {_account_key(a.get("account_number")): a for a in (t.get("params") or {}).get("accounts", [])}
        for acct in exp["accounts"]:
            got_acct = listed.get(_account_key(acct["account_number"]))
            if not got_acct:
                misses.append(f"account {acct['account_number']} not listed")
            elif not compare.money_equal(got_acct.get("amount_cents"), acct["amount_due"]):
                misses.append(f"account {acct['account_number']} balance {got_acct.get('amount_cents')} vs {acct['amount_due']}")
    if "original_hospital" in exp and action == "collections_letter":
        params = t.get("params") or {}
        want = exp["original_hospital"]
        if not compare.name_match(params.get("original_hospital"), want["hospital_name"]):
            misses.append(f"original hospital {params.get('original_hospital')!r} vs {want['hospital_name']!r}")
        if not compare.account_equal(params.get("original_account"), want["account_number"]):
            misses.append(f"original account {params.get('original_account')!r} vs {want['account_number']!r}")
    if "retake_field" in exp and action == "retake_area" and (t.get("params") or {}).get("field") != exp["retake_field"]:
        misses.append(f"retake asks for {(t.get('params') or {}).get('field')!r}, expected {exp['retake_field']!r}")

    return {"handled": not misses, "misses": misses, "action": action, "field_checks": checks,
            "fields_correct": sum(checks.values()), "fields_scored": len(checks)}


def _files(truth: dict[str, Any]) -> list[tuple[bytes, str]]:
    return [((REPO / f).read_bytes(), content_type(Path(f))) for f in truth["files"]]


def read_one(truth: dict[str, Any]) -> dict[str, Any]:
    from backend.bill_reader.pages import read_pages

    start = time.perf_counter()
    try:
        merged = read_pages(_files(truth))
    except Exception as exc:  # a crash is a miss, recorded with its type; it must not stop the other documents
        return {"error": f"{type(exc).__name__}: {exc}", "seconds": time.perf_counter() - start}
    return {"output": merged.to_dict(), "seconds": time.perf_counter() - start,
            "input_tokens": merged.input_tokens, "output_tokens": merged.output_tokens,
            "cost_usd": pricing.estimate_cost_usd(merged.model, merged.input_tokens, merged.output_tokens)}


def row_for(truth: dict[str, Any], read: dict[str, Any]) -> dict[str, Any]:
    base = {"name": truth["name"], "case": truth["case"], "title": truth["title"], "doc_type": truth["doc_type"],
            "expected_actions": truth["expected"]["actions"], **read}
    if "error" in read:
        return {**base, "handled": False, "misses": [f"error: {read['error']}"], "action": None,
                "field_checks": {}, "fields_correct": 0, "fields_scored": sum(v is not None for v in truth["fields"].values())}
    return {**base, **score(truth, read["output"])}


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    costs = [r["cost_usd"] for r in rows if r.get("cost_usd") is not None]
    secs = [r["seconds"] for r in rows if "seconds" in r]
    return {
        "documents": len(rows),
        "cases": len({r["case"] for r in rows}),
        "handled": sum(r["handled"] for r in rows),
        "fields_correct": sum(r["fields_correct"] for r in rows),
        "fields_scored": sum(r["fields_scored"] for r in rows),
        "errors": sum(1 for r in rows if "error" in r),
        "avg_seconds": sum(secs) / len(secs) if secs else None,
        "avg_cost_usd": sum(costs) / len(costs) if costs else None,
        "misses": {r["name"]: r["misses"] for r in rows if r["misses"]},
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rescore", action="store_true", help="re-score the saved reads with today's rules (no model call)")
    args = ap.parse_args(argv)
    truths = load_truths()
    previous = load_result("bench_messy_bills") or {}
    if args.rescore:
        if not previous.get("rows"):
            print("no saved messy-document run to re-score; run without --rescore first")
            return 0
        reads = {r["name"]: {k: r[k] for k in ("output", "error", "seconds", "input_tokens", "output_tokens", "cost_usd")
                             if k in r} for r in previous["rows"]}
        meta = previous.get("meta") or {}
    else:
        meta = run_meta()
        reads = {}
        for t in truths:
            reads[t["name"]] = read_one(t)
            out = reads[t["name"]].get("output") or {}
            print(f"{t['name']:28} {(out.get('triage') or {}).get('action') or reads[t['name']].get('error')}"
                  f"  {reads[t['name']]['seconds']:.1f}s", flush=True)
    rows = [row_for(t, reads[t["name"]]) for t in truths if t["name"] in reads]
    payload = run_meta(meta=meta, rule=__doc__.split("A document is HANDLED CORRECTLY")[1].split("Field accuracy")[0].strip(),
                       summary=summarize(rows), rows=rows)
    save_result("bench_messy_bills", payload)
    s = payload["summary"]
    print(f"Messy documents handled correctly: {s['handled']}/{s['documents']} ({s['cases']} cases); "
          f"fields {s['fields_correct']}/{s['fields_scored']}")
    for name, misses in s["misses"].items():
        print(f"  MISS {name}: " + "; ".join(misses))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
