"""Repeatability: the same input through the pipeline N times. Fresh model calls every time (no cache, nothing saved).

- 3 bills x N runs: are the 5 extracted values (code-normalized) identical? (confidence spread reported separately)
- 3 policies x N runs: are the rules identical? Checked two ways: the decision values the engine uses
  (free %, discount %, tiers, asset test, residency, window days, statuses) and the full rules JSON
- eligibility on each run's rules for 3 fixed households: identical results?
Anything that differs is listed field by field.

    .venv/bin/python -m eval.repeat_runs [--runs 5]     (live: ~$0.90 for 5 runs with Claude Sonnet 5.5)
Writes eval/results/repeat_runs.json.
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any, Optional

from backend import fpl, pricing
from backend.bill_reader.reader import read_bill
from backend.eligibility import load_fpl_table_from_json, run_eligibility
from backend.policy_reader.reader import read_policy, read_policy_text
from backend.policy_reader.schema import EVIDENCE_FIELDS, PolicyRules
from eval.common import REPO, content_type, load_bill_truths, load_result, run_meta, save_result

BILLS = ("bill_01_clean", "bill_05_crumpled", "bill_10_crumpled_dim")
POLICIES = {  # short, medium and table-heavy policies from data/policies
    "fort-healthcare-inc": "fort-healthcare-wi.pdf",
    "usa-health": "usa-health-al.pdf",
    "marshfield-clinic-health-system": "marshfield-clinic-wi.pdf",
}
HOUSEHOLDS = ({"size": 2, "income": 30000, "assets": 0}, {"size": 4, "income": 90000, "assets": 0},
              {"size": 3, "income": 150000, "assets": 0})
VOLATILE = ("source",)  # retrieval metadata, not extracted content


# Read by the rules engine or shown to the patient. income_basis is neither: backend/eligibility.py builds every tier as a
# percent of the poverty line and uses uses_income_table for the dollar-table case (test_repeat_values.py proves it).
ENGINE_KEYS = ("free_care.fpl_max_percent", "discount.fpl_max_percent", "discount.tiers", "asset_test.applies",
               "residency.required", "application_window.days", *(f"{f}.status" for f in EVIDENCE_FIELDS), "review_fields")
INFORMATIONAL_KEYS = ("income_basis",)


def engine_identical_runs(policy: dict[str, Any]) -> Optional[int]:
    """Runs whose engine-used values match run 1. Exact when saved; from a saved difference list otherwise
    (every key that changed is listed, so no engine key listed means all runs matched). None if not knowable."""
    if "engine_values_identical_runs" in policy:
        return policy["engine_values_identical_runs"]
    if not set(policy.get("decision_differences", {})) - set(INFORMATIONAL_KEYS):
        return policy["runs"]
    return None


def decision_values(rules: PolicyRules) -> dict[str, Any]:
    """What the rules engine uses (ENGINE_KEYS) plus informational fields (INFORMATIONAL_KEYS)."""
    return {
        "free_care.fpl_max_percent": rules.free_care.fpl_max_percent,
        "discount.fpl_max_percent": rules.discount.fpl_max_percent,
        "discount.tiers": [(t.fpl_min_percent, t.fpl_max_percent, t.discount_type, t.value) for t in rules.discount.tiers],
        "asset_test.applies": rules.asset_test.applies,
        "residency.required": rules.residency.required,
        "application_window.days": rules.application_window.days,
        **{f"{f}.status": getattr(rules, f).evidence.status for f in EVIDENCE_FIELDS},
        "review_fields": sorted(rules.review_fields),
        "income_basis": rules.income_basis,
    }


def _differences(runs: list[dict[str, Any]]) -> dict[str, list[Any]]:
    """key -> the distinct values seen across runs (only keys that changed)."""
    out = {}
    for key in runs[0]:
        seen = []
        for r in runs:
            if r.get(key) not in seen:
                seen.append(r.get(key))
        if len(seen) > 1:
            out[key] = seen
    return out


def repeat_bills(n: int) -> list[dict[str, Any]]:
    truths = {t["name"]: t for t in load_bill_truths()}
    out = []
    for name in BILLS:
        t = truths[name]
        data, ctype = t["path"].read_bytes(), content_type(t["path"])
        runs, confs, costs = [], [], []
        for _ in range(n):
            res = read_bill(data, ctype).to_dict()
            runs.append({f: (v["normalized"] if v.get("normalized") is not None else v["value"]) for f, v in res["fields"].items()})
            confs.append({f: v["confidence"] for f, v in res["fields"].items()})
        diffs = _differences(runs)
        spread = {f: [min(c[f] for c in confs), max(c[f] for c in confs)] for f in confs[0]}
        out.append({"bill": name, "runs": n, "identical_runs": sum(r == runs[0] for r in runs),
                    "all_identical": not diffs, "differences": diffs, "confidence_range": spread})
        print(f"bill {name}: {'identical' if not diffs else diffs}")
    return out


def _engine(values: dict[str, Any]) -> dict[str, Any]:
    return {k: values[k] for k in ENGINE_KEYS}


def _eligibility(rules: PolicyRules, state: str, resolver, year: int) -> list[str]:
    return [run_eligibility(rules, h["size"], h["income"], state, resolver, year, assets_usd=h["assets"]).status.value
            for h in HOUSEHOLDS]


def _repeat_one(label: str, read, state: Optional[str], n: int, resolver, year: int) -> dict[str, Any]:
    """`read()` makes one fresh model call (nothing cached or saved) and returns a ReadResult."""
    decisions, full, elig, secs, costs = [], [], [], [], []
    for _ in range(n):
        start = time.perf_counter()
        res = read()
        secs.append(time.perf_counter() - start)
        costs.append(res.estimated_cost_usd())
        decisions.append(decision_values(res.rules))
        full.append(json.dumps(res.rules.model_dump(mode="json", exclude=set(VOLATILE)), sort_keys=True))
        elig.append({f"household_{i + 1}": s for i, s in enumerate(_eligibility(res.rules, state or res.rules.hospital_state or "WI", resolver, year))})
    d_diff, e_diff = _differences(decisions), _differences(elig)
    out = {
        "policy": label, "runs": n,
        "decision_values_identical_runs": sum(d == decisions[0] for d in decisions),
        "engine_values_identical_runs": sum(_engine(d) == _engine(decisions[0]) for d in decisions),
        "decision_values_per_run": decisions,
        "full_json_identical_runs": sum(f == full[0] for f in full),
        "eligibility_identical_runs": sum(e == elig[0] for e in elig),
        "decision_differences": d_diff, "eligibility_differences": e_diff,
        "eligibility_first_run": elig[0],
        "avg_seconds": sum(secs) / len(secs), "avg_cost_usd": sum(c or 0 for c in costs) / len(costs),
    }
    print(f"policy {label}: engine values {out['engine_values_identical_runs']}/{n} same, full JSON "
          f"{out['full_json_identical_runs']}/{n}, eligibility {out['eligibility_identical_runs']}/{n}; {d_diff or ''}")
    return out


def _resolver() -> tuple[Any, int]:
    table = fpl.load_table()
    return load_fpl_table_from_json(table), int(table["year"])


def repeat_policies(n: int) -> list[dict[str, Any]]:
    resolver, year = _resolver()
    out = []
    for slug, pdf_name in POLICIES.items():
        pdf = (REPO / "data" / "policies" / pdf_name).read_bytes()
        out.append(_repeat_one(slug, lambda pdf=pdf: read_policy(pdf, use_cache=False, persist=False), None, n, resolver, year))
    return out


def repeat_unseen(n: int) -> list[dict[str, Any]]:
    """Live-mode hospitals we had never seen (eval/live_mode_check.py): fetched once, then read n times in memory."""
    from backend.policy_reader.fetch import FetchError, fetch_policy
    from eval.live_mode_check import UNSEEN_POLICY_URLS

    resolver, year = _resolver()
    out = []
    for url in UNSEEN_POLICY_URLS:
        try:
            got = fetch_policy(url)
        except FetchError as exc:
            out.append({"policy": url, "skipped": f"{exc.code}: {exc}"})
            print(f"skip {url}: {exc.code}")
            continue
        if got.kind == "pdf":
            read = lambda b=got.pdf_bytes, u=got.url: read_policy(b, url=u, use_cache=False, persist=False)  # noqa: E731
        else:
            read = lambda t=got.text, u=got.url: read_policy_text(t, url=u)  # noqa: E731
        out.append({**_repeat_one(url, read, None, n, resolver, year), "url": url})
    return out


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--only", choices=("bills", "policies", "unseen"),
                    help="run one part and keep the others from the last run (unseen = live-mode hospitals, ~$0.15/run)")
    args = ap.parse_args(argv)
    previous = load_result("repeat_runs") or {}
    now = run_meta()["generated_at"]
    out = dict(previous)  # keep parts (and their timestamps) that this run doesn't redo
    if args.only in (None, "bills"):
        out.update(bills=repeat_bills(args.runs), bills_generated_at=now)
    if args.only in (None, "policies"):
        out.update(policies=repeat_policies(args.runs), policies_generated_at=now)
    if args.only == "unseen":
        out.update(unseen_policies=repeat_unseen(args.runs), unseen_runs=args.runs, unseen_generated_at=now)
    if args.only != "unseen":
        out["runs"] = args.runs
    out.update(run_meta(), households=HOUSEHOLDS, pricing_source=pricing.PRICING_SOURCE,
               determinism_note="Claude Sonnet 5.5 rejects temperature/seed; JSON schema output on every call.")
    save_result("repeat_runs", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
