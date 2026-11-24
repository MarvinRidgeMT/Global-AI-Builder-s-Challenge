"""Policy reader: the AI reader vs a plain-code regex baseline, on the two limits the answer hangs on (rubric A1).

Method A = the AI reader's saved rules for each cached real policy (cache/policies/, Claude Sonnet 5.5; no new call).
Method B = eval/baselines/policy_regex.py on the same PDF's text (no AI).
Fields: free-care limit and top discount limit, as % of the federal poverty line.

Until a person verifies the answer key (eval/verify/answer_key.csv, `verified_by` filled in), this reports how often
the two methods AGREE and lists every disagreement; agreement is not accuracy. Once rows are verified, both methods are
scored against the person's value on those rows.

    .venv/bin/python -m eval.bench_policy_reader   -> eval/results/bench_policy_reader.json
"""

from __future__ import annotations

import csv
import hashlib
import time
from pathlib import Path
from typing import Any, Optional

from eval.baselines import policy_regex
from eval.common import REPO, run_meta, save_result
from eval.policy_benchmark import NO, YES
from eval.policy_grounding import KEY, cached_policies

PDF_DIR = REPO / "data" / "policies"
FIELDS = {"free_care": "free_care %", "discount_max": "discount max %"}  # bench field -> answer-key field
TOLERANCE = 0.5  # percentage points; "200%" vs "200.0%"


def _pdfs_by_sha() -> dict[str, Path]:
    return {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in sorted(PDF_DIR.glob("*.pdf"))}


def reader_values(rules) -> dict[str, Optional[float]]:
    tiers = [t.fpl_max_percent for t in rules.discount.tiers if t.fpl_max_percent is not None]
    discount = rules.discount.fpl_max_percent if rules.discount.fpl_max_percent is not None else (max(tiers) if tiers else None)
    return {"free_care": rules.free_care.fpl_max_percent, "discount_max": discount}


def same(a: Optional[float], b: Optional[float]) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= TOLERANCE


def _parse_pct(text: str) -> Optional[float]:
    text = (text or "").strip().rstrip("%").strip()
    if not text or text.lower() in {"not stated", "none", "n/a"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def person_values(path: Path = KEY) -> dict[tuple[str, str], Optional[float]]:
    """(hospital, bench field) -> the person's value, only for rows a person verified."""
    if not path.exists():
        return {}
    out = {}
    reverse = {v: k for k, v in FIELDS.items()}
    for r in csv.DictReader(path.open(newline="")):
        mark, who, field = (r.get("is_correct") or "").strip().lower(), (r.get("verified_by") or "").strip(), r.get("field")
        if field not in reverse or not who or mark not in YES | NO:
            continue
        value = r.get("reader_value") if mark in YES else r.get("correct_value")
        out[(r["hospital"], reverse[field])] = _parse_pct(value or "")
    return out


def around(sentence: str, value: Optional[float], width: int = 120) -> str:
    """The part of the sentence around the number, so a reader sees where the baseline got it."""
    sentence = " ".join(sentence.split())
    if value is None:
        return sentence[:width * 2]
    i = sentence.find(f"{value:g}%")
    if i < 0:
        i = sentence.find(f"{value:g} %")
    start = max(0, i - width) if i >= 0 else 0
    return ("…" if start else "") + sentence[start:start + width * 2]


def compare_policies() -> list[dict[str, Any]]:
    pdfs = _pdfs_by_sha()
    rows = []
    for name, rules in cached_policies().items():
        pdf = pdfs.get(rules.source.sha256 if rules.source else "")
        row: dict[str, Any] = {"policy": name.split("__")[0], "hospital": rules.hospital_name,
                               "pdf": pdf.relative_to(REPO).as_posix() if pdf else None}
        if pdf is None:
            rows.append({**row, "skipped": "policy PDF not saved in the repo"})
            continue
        start = time.perf_counter()
        base = policy_regex.extract_pdf(pdf)
        row["baseline_seconds"] = round(time.perf_counter() - start, 3)
        ai = reader_values(rules)
        row["fields"] = {
            f: {"ai": ai[f], "baseline": getattr(base, f).value, "agree": same(ai[f], getattr(base, f).value),
                "baseline_sentence": around(getattr(base, f).sentence, getattr(base, f).value),
                "ai_quote": ((rules.free_care if f == "free_care" else rules.discount).evidence.quote or "")[:300]}
            for f in FIELDS}
        rows.append(row)
    return rows


def score(rows: list[dict[str, Any]], truth: dict[tuple[str, str], Optional[float]]) -> dict[str, Any]:
    scored = [(r, f) for r in rows if "fields" in r for f in FIELDS if (r["hospital"], f) in truth]
    if not scored:
        return {"status": "pending", "verified_fields": 0}
    a = sum(same(r["fields"][f]["ai"], truth[(r["hospital"], f)]) for r, f in scored)
    b = sum(same(r["fields"][f]["baseline"], truth[(r["hospital"], f)]) for r, f in scored)
    misses = [{"hospital": r["hospital"], "field": f, "person": truth[(r["hospital"], f)],
               "ai": r["fields"][f]["ai"], "baseline": r["fields"][f]["baseline"]}
              for r, f in scored if not (same(r["fields"][f]["ai"], truth[(r["hospital"], f)])
                                         and same(r["fields"][f]["baseline"], truth[(r["hospital"], f)]))]
    return {"status": "measured", "verified_fields": len(scored), "ai_correct": a, "baseline_correct": b, "misses": misses}


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    compared = [r for r in rows if "fields" in r]
    pairs = [(r, f) for r in compared for f in FIELDS]
    return {
        "policies": len(rows), "policies_compared": len(compared),
        "skipped": [{"policy": r["policy"], "reason": r["skipped"]} for r in rows if "skipped" in r],
        "fields_compared": len(pairs), "agree": sum(r["fields"][f]["agree"] for r, f in pairs),
        "by_field": {f: {"agree": sum(r["fields"][f]["agree"] for r in compared), "total": len(compared),
                         "baseline_found": sum(r["fields"][f]["baseline"] is not None for r in compared),
                         "ai_found": sum(r["fields"][f]["ai"] is not None for r in compared)} for f in FIELDS},
        "disagreements": [{"policy": r["policy"], "field": f, "ai": r["fields"][f]["ai"], "baseline": r["fields"][f]["baseline"],
                           "baseline_sentence": r["fields"][f].get("baseline_sentence", ""), "ai_quote": r["fields"][f].get("ai_quote", "")}
                          for r, f in pairs if not r["fields"][f]["agree"]],
    }


def main(argv: Optional[list[str]] = None) -> int:
    rows = compare_policies()
    summary = summarize(rows)
    accuracy = score(rows, person_values())
    save_result("bench_policy_reader", run_meta(
        method_a="AI policy reader (backend/policy_reader), saved reads in cache/policies/ (no new model call)",
        method_b="keyword + regex baseline (eval/baselines/policy_regex.py) on the same extracted text the AI reader gets",
        fields=list(FIELDS), summary=summary, accuracy=accuracy, rows=rows))
    print(f"compared {summary['policies_compared']}/{summary['policies']} policies: methods agree on "
          f"{summary['agree']}/{summary['fields_compared']} fields; accuracy vs person-verified key: {accuracy['status']}")
    for d in summary["disagreements"]:
        print(f"  {d['policy']} {d['field']}: AI {d['ai']} vs baseline {d['baseline']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
