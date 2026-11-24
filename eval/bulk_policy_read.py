"""G2: how the bulk read of hospital policies went, measured honestly. Offline: reads data/bulk_policies/*.json.

Reports attempted / read ok / quote verified by code / failed (by reason), cost and time, policies read vs
facilities covered (via EIN / CMS links), and agreement with the IRS filing for each read policy (eval/irs_vs_policy).
Exports 20 random read policies to eval/bulk_spotcheck_TODO.csv for B (never filled by code).

    .venv/bin/python -m eval.bulk_policy_read
Writes eval/results/bulk_policy_read.json + .md.
"""

from __future__ import annotations

import collections
import csv
import json
import random
import statistics
from typing import Any, Optional

from backend import irs_estimates
from eval.common import REPO, RESULTS, run_meta, save_result
from eval.irs_vs_policy import KINDS, bulk_pairs, compare, tally

NAME = "bulk_policy_read"
DIR = REPO / "data" / "bulk_policies"
SPOTCHECK = REPO / "eval" / "bulk_spotcheck_TODO.csv"
SPOT_N = 20
SEED = 20261125


def flagged(record: dict[str, Any]) -> bool:
    """The security session's detector (backend/security/injection.py) flagged this document: excluded, listed."""
    det = record.get("detector")
    return isinstance(det, dict) and bool(det.get("flagged"))


def _records() -> list[dict[str, Any]]:
    out = []
    for p in sorted(DIR.glob("*.json")):
        r = json.loads(p.read_text())
        if r.get("status") == "read_ok" and flagged(r):
            det = r["detector"]
            spans = "; ".join(f"p{x.get('page')}: {x.get('text', '')[:60]}" for x in det.get("spans", [])[:2])
            r = {**r, "status": "failed", "failure": "injection_flagged",
                 "detail": f"{', '.join(det.get('reasons', []))}: {spans}"}
        out.append(r)
    return out


def _detector_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    dets = [r["detector"] for r in records if isinstance(r.get("detector"), dict)]
    return {"source": sorted({d.get("detector") for d in dets}) or ["not run"],
            "scanned": sum(d.get("status", "").startswith("scanned") for d in dets),
            "scanned_exact_document": sum(d.get("status") == "scanned" for d in dets),
            "scanned_changed_document": sum(d.get("status") == "scanned_changed_document" for d in dets),
            "not_scanned": sum(d.get("status") == "not_scanned" for d in dets),
            "flagged": sum(bool(d.get("flagged")) for d in dets),
            "flagged_reasons": dict(collections.Counter(x for d in dets if d.get("flagged") for x in d.get("reasons", [])))}


def _verified(rules: dict[str, Any], key: str) -> bool:
    ev = (rules.get(key) or {}).get("evidence") or {}
    return bool(ev.get("verified"))


def _has_number(rules: dict[str, Any], key: str) -> bool:
    return isinstance((rules.get(key) or {}).get("fpl_max_percent"), (int, float))


def write_spotcheck(read_ok: list[dict[str, Any]]) -> None:
    if SPOTCHECK.exists():
        return  # never overwrite a person's answers
    rng = random.Random(SEED)
    sample = rng.sample(read_ok, min(SPOT_N, len(read_ok)))
    with SPOTCHECK.open("w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["policy_url", "org_name", "free_care_fpl_percent", "free_quote", "free_page", "discount_fpl_percent",
                    "discount_quote", "discount_page", "quotes_verified_by_code", "correct_Y_N", "checked_by", "notes"])
        for r in sample:
            rules = r["rules"]
            fc, dc = rules.get("free_care") or {}, rules.get("discount") or {}
            fe, de = fc.get("evidence") or {}, dc.get("evidence") or {}
            w.writerow([r.get("final_url") or r["source_url"], r["target"].get("org_name"), fc.get("fpl_max_percent"),
                        fe.get("quote"), fe.get("page"), dc.get("fpl_max_percent"), de.get("quote"), de.get("page"),
                        f"free={fe.get('verified')} discount={de.get('verified')}", "", "", ""])


def person_spotcheck() -> str:
    if not SPOTCHECK.exists():
        return "TODO(team)"
    rows = list(csv.DictReader(SPOTCHECK.open(encoding="utf-8")))
    filled = [r for r in rows if (r.get("correct_Y_N") or "").strip().upper() in ("Y", "N")]
    if not filled:
        return "TODO(team)"
    return f"{sum(r['correct_Y_N'].strip().upper() == 'Y' for r in filled)}/{len(filled)} correct"


def main(argv: Optional[list[str]] = None) -> int:
    records = _records()
    read_ok = [r for r in records if r.get("status") == "read_ok"]
    failed = [r for r in records if r.get("status") != "read_ok"]
    # spend and time count every model call made, including reads later excluded by the detector
    costs = [r["cost_usd"] for r in records if r.get("cost_usd") is not None]
    secs = [r["seconds"] for r in records if r.get("seconds") is not None]
    cms_covered = sorted({c for r in read_ok for c in r.get("cms_ids") or []})
    irs_estimates._data.cache_clear()
    agreement_rows = [compare(slug, rules, rows, source) for slug, rules, rows, source in bulk_pairs()]
    write_spotcheck(read_ok)
    payload = run_meta(
        reader=sorted({r.get("reader_version") for r in read_ok}),
        models=sorted({r.get("model") for r in read_ok if r.get("model")}),
        detector=_detector_summary(records),
        targets=len(list(csv.DictReader((DIR / "targets.csv").open(encoding="utf-8")))) if (DIR / "targets.csv").exists() else None,
        attempted=len(records),
        read_ok=len(read_ok),
        with_free_care_number=sum(_has_number(r["rules"], "free_care") for r in read_ok),
        free_care_quote_verified_by_code=sum(_verified(r["rules"], "free_care") for r in read_ok),
        discount_quote_verified_by_code=sum(_verified(r["rules"], "discount") for r in read_ok),
        failed=len(failed),
        failed_by_reason=dict(collections.Counter(r.get("failure") or "unknown" for r in failed).most_common()),
        cost_total_usd=round(sum(costs), 4), cost_median_usd=round(statistics.median(costs), 4) if costs else None,
        seconds_median=round(statistics.median(secs), 1) if secs else None,
        seconds_total=round(sum(secs), 1),
        policies_read=len(read_ok),
        cms_hospitals_covered=len(cms_covered),
        irs_facilities_covered=sum(len(r.get("irs_facilities") or []) for r in read_ok),
        irs_agreement={"free_care": tally(agreement_rows, "free_care"), "discount": tally(agreement_rows, "discount")},
        irs_disagreements=[{"policy": a["policy"], "kind": label, "policy_percent": a[key]["policy_percent"],
                            "irs_percents": a[key]["irs_percents"], "reason": a[key]["reason"]}
                           for a in agreement_rows for key, _, label in KINDS if a[key]["status"] == "disagree"],
        person_spot_checked=person_spotcheck(),
        failures=[{"url": r["source_url"], "failure": r.get("failure"), "detail": r.get("detail")} for r in failed],
    )
    save_result(NAME, payload)
    write_md(payload)
    print(f"read ok {payload['read_ok']}/{payload['attempted']}, cost ${payload['cost_total_usd']}, CMS hospitals covered "
          f"{payload['cms_hospitals_covered']}, IRS agreement free {payload['irs_agreement']['free_care']}")
    return 0


def write_md(p: dict[str, Any]) -> None:
    fa, da = p["irs_agreement"]["free_care"], p["irs_agreement"]["discount"]
    lines = [
        "# Bulk policy read (G2)", "",
        f"Generated {p['generated_at']} · commit {p['git_commit']} · reader: {', '.join(p['reader'])} · model: "
        f"{', '.join(p['models'])}", "",
        f"- Hidden-instruction detector ({', '.join(p['detector']['source'])}): scanned {p['detector']['scanned']} of the "
        f"policies read ({p['detector']['scanned_exact_document']} the exact document read, "
        f"{p['detector']['scanned_changed_document']} changed since; {p['detector']['not_scanned']} could not be "
        f"re-fetched) · flagged and excluded: **{p['detector']['flagged']}** {p['detector']['flagged_reasons'] or ''}",
        f"- Attempted **{p['attempted']}** of {p['targets']} targets · read OK **{p['read_ok']}** · failed {p['failed']}",
        f"- Free-care limit found: {p['with_free_care_number']} · free-care quote verified by code: "
        f"{p['free_care_quote_verified_by_code']} · discount quote verified by code: {p['discount_quote_verified_by_code']}",
        f"- Policies read: **{p['policies_read']}** · CMS hospitals covered through those policies' IRS links: "
        f"**{p['cms_hospitals_covered']}** · IRS facilities covered: {p['irs_facilities_covered']}",
        f"- Cost: ${p['cost_total_usd']:.2f} total, ${p['cost_median_usd']} median per policy · median "
        f"{p['seconds_median']} s per read",
        f"- Agreement with the IRS filing (two independent sources): {fa['agree']}/{fa['comparable']} free care, "
        f"{da['agree']}/{da['comparable']} discounted care",
        f"- Person spot-checked (20 random, B): {p['person_spot_checked']}", "",
        "## Failures by reason", "", "| Reason | Count |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in p["failed_by_reason"].items()], "",
        "## Every failure", "", "| URL | Reason | Detail |", "|---|---|---|",
        *[f"| {f['url']} | {f['failure']} | {(f['detail'] or '').replace('|', '/')[:140]} |" for f in p["failures"]], "",
        "## Disagreements with the IRS filing (for B; not a verdict)", "", "| Policy | Kind | Policy | IRS | Category |",
        "|---|---|---|---|---|",
        *[f"| {d['policy']} | {d['kind']} | {d['policy_percent']} | {d['irs_percents']} | {d['reason']} |"
          for d in p["irs_disagreements"]],
    ]
    (RESULTS / f"{NAME}.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
