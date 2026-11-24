"""G1b: does the hospital's IRS filing agree with its own policy (as BillBack read it)?

Two independent sources: the policy PDF read by BillBack (cache/policies/, plus G2's data/bulk_policies/ when present)
and what the hospital reported on Form 990 Schedule H (data/irs/). This eval never decides who is right: every
disagreement is listed with both sources and a plain reason category for B to review.

Policy -> IRS facility: (a) cached policies go through #17's `data/cms_policy_links.json` (policy slug -> CMS ids) and
`data/irs/irs_cms_links.json` (CMS id -> IRS facility); (b) bulk-read policies carry their IRS facility directly.

    .venv/bin/python -m eval.irs_vs_policy [--policy-links path/to/cms_policy_links.json]
Writes eval/results/irs_vs_policy.json + .md. Without a policy-links file it keeps the saved result and says so.
"""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any, Optional

from backend import irs_estimates
from eval.common import REPO, RESULTS, load_result, run_meta, save_result

NAME = "irs_vs_policy"
CACHE = REPO / "cache" / "policies"
BULK = REPO / "data" / "bulk_policies"
DEFAULT_POLICY_LINKS = REPO / "data" / "cms_policy_links.json"
KINDS = (("free_care", "free_care_fpl_percent", "free care"), ("discount", "discounted_care_fpl_percent", "discounted care"))


def _num(value: Any) -> Optional[int]:
    return int(round(value)) if isinstance(value, (int, float)) else None


def policy_values(rules: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"effective_date": rules.get("policy_effective_date")}
    for key, _, _ in KINDS:
        block = rules.get(key) or {}
        ev = block.get("evidence") or {}
        out[key] = {"percent": _num(block.get("fpl_max_percent")), "quote": ev.get("quote"), "page": ev.get("page"),
                    "confidence": ev.get("confidence")}
    return out


def _year(text: Optional[str]) -> Optional[int]:
    import re

    match = re.search(r"(19|20)\d{2}", text or "")
    return int(match.group(0)) if match else None


def reason_for(kind: str, policy: dict[str, Any], irs_rows: list[dict[str, Any]]) -> str:
    """A plain category to help a person review; not a verdict."""
    field = "free_care_fpl_percent" if kind == "free_care" else "discounted_care_fpl_percent"
    values = {r[field] for r in irs_rows if r[field] is not None}
    if any(r.get("other_text") for r in irs_rows) or any(r.get("value_level") in ("organization", "mixed") for r in irs_rows):
        return "other_criteria_or_org_level_answer"
    if len(values) > 1 or len({r["ein"] for r in irs_rows}) > 1:
        return "system_vs_facility"
    conf = policy[kind].get("confidence")
    if conf is not None and conf < 0.8:
        return "possible_parse_issue (policy value under 0.8 confidence)"
    policy_year, tax_years = _year(policy.get("effective_date")), {_year(r.get("tax_year")) for r in irs_rows}
    if policy_year and tax_years and all(t and t < policy_year for t in tax_years):
        return "different_year (filing older than the policy)"
    return "unexplained (needs a person)"


def compare(slug: str, rules: dict[str, Any], irs_rows: list[dict[str, Any]], source: str) -> dict[str, Any]:
    pol = policy_values(rules)
    row: dict[str, Any] = {"policy": slug, "source": source, "policy_effective_date": pol["effective_date"],
                           "irs_facilities": [{k: r.get(k) for k in ("cms_id", "facility_name", "org_name", "ein", "tax_year",
                                                                    "free_care_fpl_percent", "discounted_care_fpl_percent",
                                                                    "other_text", "value_level", "filing_view_url")}
                                              for r in irs_rows]}
    for key, field, _ in KINDS:
        irs_values = sorted({r[field] for r in irs_rows if r[field] is not None})
        p = pol[key]["percent"]
        if p is None or not irs_values:
            status = "not_comparable"
        elif irs_values == [p]:
            status = "agree"
        else:
            status = "disagree"
        row[key] = {"status": status, "policy_percent": p, "policy_quote": pol[key]["quote"], "policy_page": pol[key]["page"],
                    "irs_percents": irs_values,
                    "reason": reason_for(key, pol, irs_rows) if status == "disagree" else None}
    return row


def cached_pairs(policy_links: dict[str, Any]) -> list[tuple[str, dict[str, Any], list[dict[str, Any]], str]]:
    index = json.loads((CACHE / "index.json").read_text())["hospitals"]
    by_slug: dict[str, list[str]] = collections.defaultdict(list)
    for ccn, link in policy_links["links"].items():
        by_slug[link["slug"]].append(ccn)
    pairs = []
    for h in index:
        rules = json.loads((CACHE / h["file"]).read_text())
        rows = []
        for ccn in sorted(by_slug.get(h["slug"], [])):
            est = irs_estimates.estimate_for_cms(ccn)
            if est is not None:
                rows.append({**est, "cms_id": ccn})
        pairs.append((h["slug"], rules, rows, "cache/policies (via #17 cms_policy_links)"))
    return pairs


def bulk_pairs() -> list[tuple[str, dict[str, Any], list[dict[str, Any]], str]]:
    """G2 policies: each file names its IRS facilities (object_id + facility_index) and has the reader's rules."""
    if not BULK.exists():
        return []
    orgs, facilities, _ = irs_estimates._data()
    pairs = []
    for path in sorted(BULK.glob("*.json")):
        if path.name in ("targets.json",):
            continue
        record = json.loads(path.read_text())
        if record.get("status") != "read_ok" or not record.get("rules"):
            continue
        det = record.get("detector")
        if isinstance(det, dict) and det.get("flagged"):  # excluded: flagged by backend/security/injection.py
            continue
        rows = []
        for ref in record.get("irs_facilities") or []:
            f = facilities.get((ref["object_id"], int(ref["facility_index"])))
            org = orgs.get(ref["object_id"])
            if f is None or org is None:
                continue
            free, free_lvl = irs_estimates._value(f, org, "free_care")
            dscnt, dscnt_lvl = irs_estimates._value(f, org, "discounted_care")
            rows.append({"cms_id": ref.get("cms_id"), "facility_name": f["facility_name"], "org_name": org["org_name"],
                         "ein": org["ein"], "tax_year": org["tax_year"], "free_care_fpl_percent": free,
                         "discounted_care_fpl_percent": dscnt, "other_text": f.get("other_text"),
                         "value_level": "organization" if "organization" in (free_lvl, dscnt_lvl) else "facility",
                         "filing_view_url": org["filing_view_url"]})
        pairs.append((path.stem, record["rules"], rows, "data/bulk_policies (G2)"))
    return pairs


def tally(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    c = collections.Counter(r[key]["status"] for r in rows)
    return {"agree": c["agree"], "comparable": c["agree"] + c["disagree"], "disagree": c["disagree"],
            "not_comparable": c["not_comparable"]}


def write_md(payload: dict[str, Any]) -> None:
    f, d = payload["free_care"], payload["discount"]
    lines = ["# IRS filing vs the hospital's own policy (G1b)", "",
             f"Generated {payload['generated_at']} · commit {payload['git_commit']} · no AI in this comparison (plain code).",
             "", f"**IRS filing agrees with the hospital's own policy: {f['agree']}/{f['comparable']} (free care), "
                 f"{d['agree']}/{d['comparable']} (discounted care).**", "",
             f"Policies considered: {payload['policies']} ({payload['by_source']}). Not comparable (one side has no number): "
             f"free {f['not_comparable']}, discount {d['not_comparable']}.", "",
             "This does not say who is right. A filing covers a past tax year and may describe a system policy; the "
             "policy we read may be newer, or our reader may be wrong. Every disagreement is below for B to review.", "",
             "## Disagreements", ""]
    for row in payload["rows"]:
        for key, _, label in KINDS:
            r = row[key]
            if r["status"] != "disagree":
                continue
            years = sorted({x["tax_year"] for x in row["irs_facilities"] if x["tax_year"]})
            lines += [f"### {row['policy']}: {label}", "",
                      f"- Policy (read by BillBack): **{r['policy_percent']}%** · page {r['policy_page']} · "
                      f"\"{(r['policy_quote'] or '')[:200]}\" · policy date {row['policy_effective_date']}",
                      f"- IRS filing: **{', '.join(f'{v}%' for v in r['irs_percents'])}** · tax year {', '.join(years)} · "
                      + "; ".join(sorted({f"{x['org_name']} ({x['filing_view_url']})" for x in row['irs_facilities']}))[:600],
                      f"- Reason category (for review, not a verdict): {r['reason']}", ""]
    lines += ["## Every policy", "", "| Policy | Free: policy vs IRS | Discount: policy vs IRS | IRS facilities |",
              "|---|---|---|---|"]
    for row in payload["rows"]:
        cells = [f"{row[k]['policy_percent']} vs {row[k]['irs_percents'] or '—'} ({row[k]['status']})" for k, _, _ in KINDS]
        lines.append(f"| {row['policy']} | {cells[0]} | {cells[1]} | {len(row['irs_facilities'])} |")
    (RESULTS / f"{NAME}.md").write_text("\n".join(lines) + "\n")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--policy-links", type=Path, default=DEFAULT_POLICY_LINKS)
    args = ap.parse_args(argv)
    irs_estimates._data.cache_clear()
    if not args.policy_links.exists():
        saved = load_result(NAME)
        print(f"{args.policy_links} not on this branch (lands with #17); kept saved result"
              f"{' of ' + saved['generated_at'] if saved else ' (none yet)'}")
        return 0
    policy_links = json.loads(args.policy_links.read_text())
    pairs = cached_pairs(policy_links) + bulk_pairs()
    rows = [compare(slug, rules, irs_rows, source) for slug, rules, irs_rows, source in pairs]
    payload = run_meta(
        model="none (plain code; the policy values were read earlier by the policy reader)",
        policy_links_source=str(args.policy_links), policies=len(rows),
        by_source=dict(collections.Counter(r["source"] for r in rows)),
        policies_with_irs_match=sum(bool(r["irs_facilities"]) for r in rows),
        free_care=tally(rows, "free_care"), discount=tally(rows, "discount"),
        disagreement_reasons=dict(collections.Counter(r[k]["reason"] for r in rows for k, _, _ in KINDS if r[k]["reason"])),
        rows=rows,
    )
    save_result(NAME, payload)
    write_md(payload)
    f, d = payload["free_care"], payload["discount"]
    print(f"IRS filing agrees with the policy: {f['agree']}/{f['comparable']} (free), {d['agree']}/{d['comparable']} (discount)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
