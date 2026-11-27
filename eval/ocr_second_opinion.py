"""Would OCR as a second opinion have caught the AI's wrong numbers? Saves eval/results/ocr_second_opinion.json.

    python eval/ocr_second_opinion.py              # fresh Tesseract reads when installed, else the saved Method B reads
    python eval/ocr_second_opinion.py --saved-ocr  # always use the saved Method B reads (bench_bill_reader.json)

No model calls. The AI's reads are the saved Method A rows from the last live benchmark run (bench_bill_reader.json);
the messy-bill set is added automatically once eval/results/messy_bills.json exists (same row shape). Scoring uses
eval/compare.py against eval/data/bills/*.truth.json, a different code path from the one that decides agreement
(backend/bill_reader/second_opinion.py), so the check isn't grading itself.

Per field (money, date, account number) and bill:
  agree + AI right            -> confirmed ("two readers agree")
  agree + AI wrong            -> missed (both readers wrong the same way)
  disagree + AI wrong         -> AI error caught (newly, if the AI was confident; otherwise it was already sent)
  disagree + AI right         -> false alarm (OCR wrong; a correct field sent to the patient if the AI was confident)
  one reader found nothing    -> no opinion
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.bill_reader import second_opinion  # noqa: E402
from eval import compare  # noqa: E402
from eval.common import load_bill_truths, load_result, run_meta, save_result  # noqa: E402

OUTCOMES = ("confirmed", "missed_both_wrong", "ai_error_caught_new", "ai_error_caught_already_sent",
            "false_alarm_new", "false_alarm_already_sent", "no_opinion_ocr_blank", "no_opinion_ai_blank")


def _ocr_rows(saved: dict[str, dict[str, Any]], truths: list[dict[str, Any]], use_saved: bool) -> tuple[dict, str]:
    if use_saved or not second_opinion.ocr_available():
        return {name: row.get("fields") for name, row in saved.items()}, "saved Method B reads (bench_bill_reader.json)"
    from eval.baselines import tesseract_extract

    fresh = {}
    for truth in truths:
        try:
            fresh[truth["name"]] = dict(tesseract_extract.read_bill(truth["path"].read_bytes()).fields)
        except Exception as exc:  # one unreadable file is reported, not fatal
            print(f"{truth['name']}: OCR failed: {type(exc).__name__}: {exc}")
            fresh[truth["name"]] = None
    return fresh, "fresh Tesseract reads (this run)"


def classify(check: dict[str, Any], ai_right: bool, confidence: float) -> str:
    confident = confidence >= second_opinion.CONFIDENT
    if check["reason"] == "ai_found_nothing":
        return "no_opinion_ai_blank"
    if check["reason"] == "ocr_found_nothing":
        return "no_opinion_ocr_blank"
    if check["agree"]:
        return "confirmed" if ai_right else "missed_both_wrong"
    if not ai_right:
        return "ai_error_caught_new" if confident else "ai_error_caught_already_sent"
    return "false_alarm_new" if confident else "false_alarm_already_sent"


def score_bill(name: str, ai_row: dict[str, Any], ocr_fields: Optional[dict[str, Any]],
               truth: dict[str, Any]) -> list[dict[str, Any]]:
    if ocr_fields is None or "fields" not in ai_row:
        return []
    checks = second_opinion.compare(ai_row["fields"], ai_row.get("confidence", {}), ocr_fields)
    rows = []
    for field, check in checks.items():
        ai_right = compare.compare_bill_field(field, check["ai"], truth.get(field))
        ocr_right = compare.compare_bill_field(field, check["ocr"], truth.get(field))
        confidence = float(ai_row.get("confidence", {}).get(field) or 0.0)
        rows.append({"bill": name, "field": field, "ai": check["ai"], "ocr": check["ocr"], "truth": truth.get(field),
                     "ai_confidence": confidence, "ai_right": ai_right, "ocr_right": ocr_right,
                     "agree": check["agree"], "outcome": classify(check, ai_right, confidence)})
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts = {k: sum(r["outcome"] == k for r in rows) for k in OUTCOMES}
    disagreements = [r for r in rows if r["agree"] is False]
    ai_wrong_values = [r for r in rows if not r["ai_right"] and r["ai"] is not None]
    return {
        "fields_checked": len(rows),
        "two_readers_agree": sum(r["agree"] is True for r in rows),
        "disagreements": len(disagreements),
        "disagreements_ai_was_wrong": sum(not r["ai_right"] for r in disagreements),
        "disagreements_ocr_was_wrong": sum(not r["ocr_right"] for r in disagreements),
        "disagreements_both_wrong": sum(not r["ai_right"] and not r["ocr_right"] for r in disagreements),
        "ai_wrong_values": len(ai_wrong_values),
        "ai_wrong_values_caught_that_were_not_already_sent": counts["ai_error_caught_new"],
        "correct_fields_newly_sent_to_patient": counts["false_alarm_new"],
        "agreed_but_both_wrong": counts["missed_both_wrong"],
        "by_outcome": counts,
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--saved-ocr", action="store_true", help="use the saved Method B reads instead of running Tesseract")
    args = ap.parse_args(argv)

    bench = load_result("bench_bill_reader")
    if not bench:
        print("no eval/results/bench_bill_reader.json; run python -m eval.bench_bill_reader first")
        return 1
    truths = {t["name"]: t for t in load_bill_truths()}
    ai_rows = {r["bill"]: r for r in bench["methods"]["A"]["rows"]}
    saved_ocr = {r["bill"]: r for r in bench["methods"]["B"]["rows"] if not r.get("not_run")}
    sets = {"sample_bills": sorted(set(ai_rows) & set(truths))}
    messy = load_result("messy_bills")
    if messy:
        for r in messy.get("rows", []):
            ai_rows.setdefault(r["bill"], r)
        sets["messy_bills"] = sorted({r["bill"] for r in messy.get("rows", [])} & set(truths))

    names = [n for group in sets.values() for n in group]
    ocr, ocr_source = _ocr_rows({n: saved_ocr.get(n, {}) for n in names}, [truths[n] for n in names], args.saved_ocr)
    by_set = {}
    all_rows: list[dict[str, Any]] = []
    for set_name, group in sets.items():
        rows = [row for n in group for row in score_bill(n, ai_rows[n], ocr.get(n), truths[n])]
        by_set[set_name] = {"bills": len(group), **summarize(rows)}
        all_rows += rows

    total = summarize(all_rows)
    result = run_meta(
        ai_reads=f"saved Method A rows, {bench['methods']['A'].get('meta', {}).get('generated_at', bench.get('generated_at'))}",
        ocr_reads=ocr_source,
        fields=list(second_opinion.CHECKED_FIELDS),
        confident_threshold=second_opinion.CONFIDENT,
        messy_bills="included" if messy else "pending: eval/results/messy_bills.json not there yet (week-2 session)",
        summary=total, by_set=by_set, rows=all_rows,
        limits=("Tesseract isn't on Vercel, so the deployed app doesn't run this check (OCR_SECOND_OPINION is off); "
                "it is an evaluation and an optional self-hosted feature."),
    )
    path = save_result("ocr_second_opinion", result)
    s = total
    print(f"{s['fields_checked']} fields: {s['two_readers_agree']} agree, {s['disagreements']} disagree "
          f"(AI wrong in {s['disagreements_ai_was_wrong']}, OCR wrong in {s['disagreements_ocr_was_wrong']}). "
          f"AI wrong values: {s['ai_wrong_values']}; caught that weren't already sent: "
          f"{s['ai_wrong_values_caught_that_were_not_already_sent']}; correct fields newly sent: "
          f"{s['correct_fields_newly_sent_to_patient']}; agreed but both wrong: {s['agreed_but_both_wrong']}.")
    print(f"OCR: {ocr_source}. Wrote {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
