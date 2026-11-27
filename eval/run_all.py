"""One command for every number: runs each eval and writes docs/RESULTS.md + eval/results/*.json.

    python eval/run_all.py              # full run: live model calls (~$1.10 with Claude Sonnet 5.5) + free evals
    python eval/run_all.py --offline    # no model calls: re-scores saved runs, re-runs everything that is free
    python eval/run_all.py --runs 3     # fewer repeat runs

Needs ANTHROPIC_API_KEY in .env for live steps, and the `tesseract` binary for the OCR baseline
(brew install tesseract). A step that can't run is reported as "not run" with the reason; nothing is invented.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:  # allow `python eval/run_all.py` from a clean clone
    sys.path.insert(0, str(REPO))

from eval import compare  # noqa: E402
from eval.common import RESULTS, load_result, run_meta, save_result  # noqa: E402

RESULTS_MD = REPO / "docs" / "RESULTS.md"
MANUAL_TIMING = REPO / "eval" / "manual_timing.csv"
TODO = "TODO(team)"


# ---------------------------------------------------------------- running the steps

def _step(name: str, fn, *args) -> Optional[str]:
    print(f"\n=== {name} ===", flush=True)
    try:
        fn(*args)
        return None
    except Exception as exc:  # one broken step must not hide the others; it's reported in RESULTS.md
        print(f"{name} FAILED: {type(exc).__name__}: {exc}")
        return f"{type(exc).__name__}: {exc}"


def run_pytest() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=REPO,
                          capture_output=True, text=True)
    last = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    counts = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|skipped|errors?)", last)}
    summary = run_meta(line=last, returncode=proc.returncode, **counts)
    save_result("pytest", summary)
    print(last)
    return summary


def _main_of(module: str):
    """Import an eval module's main() lazily, so one broken import is reported as a failed step, not a crash."""
    def call(argv):
        import importlib

        return importlib.import_module(f"eval.{module}").main(argv)
    return call


def run_steps(offline: bool, runs: int) -> dict[str, Optional[str]]:
    errors: dict[str, Optional[str]] = {}
    errors["pytest"] = _step("pytest", run_pytest)
    if offline:
        errors["bench"] = _step("bill reader benchmark (Method B only; Method A kept from the last live run)",
                                _main_of("bench_bill_reader"), ["--only", "B"])
    else:
        errors["bench"] = _step("bill reader benchmark", _main_of("bench_bill_reader"), [])
        errors["repeat"] = _step("repeat runs", _main_of("repeat_runs"), ["--runs", str(runs)])
    errors["messy"] = _step("messy documents" + (" (re-scored, no model call)" if offline else ""),
                            _main_of("bench_messy_bills"), ["--rescore"] if offline else [])
    errors["match"] = _step("hospital matching (no model calls)", _main_of("match_rate"), [])
    errors["grounding"] = _step("policy grounding + accuracy", _main_of("policy_grounding"), [])
    errors["policy_bench"] = _step("policy reader vs regex baseline", _main_of("bench_policy_reader"), [])
    errors["households"] = _step("households end to end", _main_of("run_households"), [])
    errors["privacy_logs"] = _step("privacy: no patient values in logs (S5)", _main_of("privacy_logs"), [])
    errors["chatbot"] = _step("chatbot vs BillBack (saved transcripts, re-scored)", _main_of("chatbot_vs_billback"), ["--offline"])
    if load_result("live_mode_check") is None:
        errors["live_mode"] = _step("live mode check", _main_of("live_mode_check"), [])
    errors["irs_coverage"] = _step("IRS Schedule H coverage (committed data)", _main_of("irs_coverage"), [])
    errors["irs_link_check"] = _step("IRS -> CMS link checks", _main_of("irs_link_check"), [])
    errors["irs_vs_policy"] = _step("IRS filing vs read policy", _main_of("irs_vs_policy"), [])
    errors["bulk_policy_read"] = _step("bulk policy read (saved records)", _main_of("bulk_policy_read"), [])
    errors["citations_check"] = _step("Citations API second check (saved answers, re-scored)", _main_of("citations_check"), ["--offline"])
    return errors


# ---------------------------------------------------------------- formatting helpers

def pct(n: Optional[float], d: Optional[float]) -> str:
    return f"{100 * n / d:.0f}%" if n is not None and d else "—"


def frac(n: Optional[int], d: Optional[int]) -> str:
    return f"{n}/{d} ({pct(n, d)})" if d else "not run"


def money(x: Optional[float], places: int = 4) -> str:
    return f"${x:.{places}f}" if x is not None else "—"


def secs(x: Optional[float]) -> str:
    return f"{x:.1f} s" if x is not None else "—"


def stamp(res: Optional[dict[str, Any]]) -> str:
    if not res:
        return "_not run yet_"
    return f"_Run {res.get('generated_at', '?')}, model `{res.get('model', '?')}`, commit `{res.get('git_commit', '?')}`._"


# ---------------------------------------------------------------- sections

def bill_section(bench: Optional[dict[str, Any]]) -> tuple[list[str], dict[str, Any]]:
    lines = ["## 1. Bill reader: AI vs. OCR baseline (rubric A1)", ""]
    if not bench:
        return lines + ["Not run yet: `python -m eval.bench_bill_reader`.", ""], {}
    a, b = bench["methods"]["A"]["summary"], bench["methods"]["B"]["summary"]
    b_rows = bench["methods"]["B"]["rows"]
    b_missing = sum(1 for r in b_rows if r.get("not_run"))
    meta_a, meta_b = bench["methods"]["A"].get("meta"), bench["methods"]["B"].get("meta")
    lines += [f"Method A read the bills: {stamp(meta_a or bench)[1:-1]}. Method B: {stamp(meta_b or bench)[1:-1]}. "
              "Scores below use today's comparison rules.", "",
              f"Method A: {bench['method_a']}. Method B: {bench['method_b']}. Same {a['bills_run'] or len(b_rows)} bills, "
              "same scoring rules (section 8).", ""]
    if b_missing:
        lines += [f"> **Method B ran on {b['bills_run']} of {len(b_rows)} bills**: the `tesseract` binary was not installed "
                  "on the machine that produced this file, so only the text PDFs (no OCR needed) were scored. "
                  f"{TODO}: install Tesseract (`brew install tesseract poppler`) and run `python eval/run_all.py` again.", ""]
    lines += ["| | Method A (AI) | Method B (Tesseract + regex) |", "|---|---|---|",
              f"| Bills scored | {a['bills_run']} | {b['bills_run']} |",
              f"| Fields correct, bills scored | **{frac(a['correct'], a['total'])}** | {frac(b['correct'], b['total'])} |"]
    for cond in ("clean", "angled", "crumpled", "dim", "blurry"):
        ca, cb = a["by_condition"].get(cond), b["by_condition"].get(cond)
        if ca or cb:
            lines.append(f"| {cond} | {frac(*(ca or [None, None]))} | {frac(*(cb or [None, None]))} |")
    lines += [f"| Average seconds per bill | {secs(a['avg_seconds'])} | {secs(b['avg_seconds'])} |",
              f"| Estimated cost per bill | {money(a['avg_cost_usd'])} | $0 (runs locally) |",
              "| (time and cost leave out bills that errored) | | |",
              f"| Bills that errored | {a['errors']} | {b['errors']} |",
              f"| Wrong values returned (a value, but the wrong one; blanks not counted) | {a.get('wrong_values_returned', '—')} | {b.get('wrong_values_returned', '—')} |",
              f"| Wrong values NOT sent to the patient to check | **{a.get('wrong_and_not_sent_to_patient', '—')}** | all of them (no confidence scores) |", "",
              f"Image-quality check (plain code): flagged as poor photos {', '.join(a.get('flagged_poor_photo') or []) or 'none'}; "
              f"flagged as unreadable (patient offered *Retake* or *Enter by hand*, pre-filled) {', '.join(a.get('flagged_unreadable') or []) or 'none'}.", "",
              "| Field | Method A | Method B |", "|---|---|---|",
              *[f"| {f} | {a['by_field'][f]}/{a['bills_run']} | {b['by_field'][f]}/{b['bills_run']} |" for f in compare.BILL_FIELDS], "",
              "Fairness: the baseline's text rules were improved twice after looking at its misses on these same bills "
              "(label priority, OCR money/dash cleanup, row-preserving OCR mode first): 32/60 → 37/60. That tuning favors "
              "the baseline, so the gap is, if anything, understated. Unit tests: `backend/tests/test_tesseract_baseline.py`.", "",
              f"Cost = tokens × the published price in `backend/pricing.py` ({bench.get('pricing_source', '')}). "
              "Condition = the hardest condition on the bill (blurry > dim > crumpled > angled > clean); text PDFs count as clean.", ""]
    misses = [(m, r["bill"], f) for m in ("A", "B") for r in bench["methods"][m]["rows"] if not r.get("not_run")
              for f, ok in r.get("checks", {}).items() if not ok]
    if misses:
        lines += ["Every miss: " + "; ".join(f"{m}: {bill} {field}" for m, bill, field in misses) + ".", ""]
    same = _same_bills(bench)
    if b_missing and same["bills"]:
        lines += [f"On the {same['bills']} bills both methods ran: AI {frac(same['a'], same['total'])}, "
                  f"baseline {frac(same['b'], same['total'])}.", ""]
    full = not b_missing
    gap = (a["correct"] / a["total"] - b["correct"] / b["total"]) * 100 if full and a["total"] and b["total"] else None
    lines += ["### Why Claude Sonnet 5.5 for reading bills (draft for the team to finalize)", "",
              f"> On our {a['bills_run']} test bills, the AI reader got {frac(a['correct'], a['total'])} of fields right"
              + (f", against {frac(b['correct'], b['total'])} for a Tesseract-plus-rules baseline ({gap:+.0f} points)" if gap is not None else "")
              + f", at about {money(a['avg_cost_usd'], 3)} and {secs(a['avg_seconds'])} per bill. "
              + (f"Both tie on clean bills; the gap is on the photos patients actually take (angled, crumpled, dim, blurry; "
                 f"condition table above), where OCR misreads digits. Worse, the baseline returned "
                 f"{b.get('wrong_values_returned', '—')} wrong values with nothing to flag them (for example an amount off by "
                 f"9 cents), while the AI returned {a.get('wrong_values_returned', '—')}: its misses were blanks marked low confidence. "
                 if gap is not None else
                 f"The OCR baseline hasn't been run on photos yet ({TODO}, see the note above), so we make no claim "
                 "about how much better the AI does on them until it has. ")
              + "The AI also returns a confidence for each field, which is what lets BillBack send unsure fields back "
              f"to the patient instead of guessing: wrong values not sent to the patient to check: "
              f"{a.get('wrong_and_not_sent_to_patient', '—')}. {TODO}: finalize the wording against the latest run.", ""]
    return lines, {"a": a, "b": b, "same": same, "b_complete": full}


def _same_bills(bench: dict[str, Any]) -> dict[str, int]:
    """Both methods scored only on bills both of them actually ran (fair comparison when OCR was missing)."""
    rows_a = {r["bill"]: r for r in bench["methods"]["A"]["rows"] if not r.get("not_run") and "checks" in r}
    rows_b = {r["bill"]: r for r in bench["methods"]["B"]["rows"] if not r.get("not_run") and "checks" in r}
    both = sorted(set(rows_a) & set(rows_b))
    return {"bills": len(both), "total": 5 * len(both),
            "a": sum(sum(rows_a[x]["checks"].values()) for x in both),
            "b": sum(sum(rows_b[x]["checks"].values()) for x in both)}


def policy_section(g: Optional[dict[str, Any]]) -> list[str]:
    lines = ["## 2. Policy reader: accuracy and the grounding check (rubric A2, A3)", ""]
    if not g:
        return lines + ["Not run yet: `python -m eval.policy_grounding`.", ""]
    f, acc = g["flags"], g["accuracy"]
    lines += [stamp(g), ""]
    if acc["status"] == "pending":
        lines += [f"**Policy fields correct: pending, 0 of {acc['target_fields']} scored.** The answer key "
                  f"(`eval/verify/answer_key.csv`, {acc['key_rows']} rows for the 17 readable policies) has no rows verified by "
                  f"a person yet, and we don't fill it from model output. {TODO} (B): verify the rows, then re-run.", "",
                  "**Precision of the grounding check: pending** (needs the same verified rows).", ""]
    else:
        lines += [f"**Policy fields correct: {acc['correct']} of {acc['verified_rows']} verified fields** "
                  f"({pct(acc['correct'], acc['verified_rows'])}) across {acc['policies_scored']} policies "
                  f"(target set: {acc['target_fields']} fields).", "",
                  f"**Grounding check precision:** of {acc['flagged_rows']} verified fields the check flagged, "
                  f"{acc['flagged_and_wrong']} were actually wrong ({pct(acc['flagged_and_wrong'], acc['flagged_rows'])}). "
                  f"It caught {acc['wrong_and_flagged']} of {acc['wrong_rows']} wrong fields.", ""]
    reasons = f["flag_reasons"]
    lines += ["What the plain-code checks did on every cached real policy (no model call):", "",
              "| | Count |", "|---|---|",
              f"| Policies | {f['policies']} |",
              f"| Fields (5 rule groups per policy; the 6 answer-key fields fold discount limit + amount into one) | {f['fields']} |",
              f"| Stated fields whose quote was found word for word (normalized, or fuzzy ≥ 0.90) in the PDF | {f['quotes_verified']}/{f['stated']} |",
              f"| Fields flagged “needs checking” | {f['flagged']}/{f['fields']} |",
              *[f"| …because: {k.replace('_', ' ')} | {v} |" for k, v in sorted(reasons.items())], "",
              "A flagged field is never used silently: its confidence is capped, the patient sees “needs checking”, and "
              "an unclear residency or savings rule makes the result “we can't tell” instead of a pass.", ""]
    return lines


def policy_bench_row(pb: dict[str, Any]) -> tuple[str, str]:
    s, acc = pb["summary"], pb["accuracy"]
    measured = ("pending (no person-verified key yet)" if acc["status"] == "pending"
                else f"AI {acc['ai_correct']}/{acc['verified_fields']} vs. baseline {acc['baseline_correct']}/{acc['verified_fields']} (person-verified)")
    return ("Policy income limits, AI reader vs. regex baseline",
            f"agree on {s['agree']}/{s['fields_compared']} fields ({s['policies_compared']} policies); which is right: {measured}")


def policy_bench_section(pb: Optional[dict[str, Any]]) -> list[str]:
    lines = ["## 2b. Policy reader: AI vs. a regex baseline (rubric A1)", ""]
    if not pb:
        return lines + ["Not run yet: `python -m eval.bench_policy_reader`.", ""]
    s, acc = pb["summary"], pb["accuracy"]
    lines += [stamp(pb), "", f"Method A: {pb['method_a']}. Method B: {pb['method_b']}. Fields: the free-care income limit and "
              "the top discount income limit (% of the poverty line), the two numbers the answer hangs on.", ""]
    if acc["status"] == "pending":
        lines += ["**Which method is right: pending.** No answer-key row is verified by a person yet, so this section reports "
                  "only where the two methods **agree**. Agreement is not accuracy: both can be wrong the same way, and "
                  "where they disagree either one may be right. TODO(team, B): verify the key; this section then scores both.", ""]
    else:
        lines += [f"**Against the person-verified key ({acc['verified_fields']} fields):** AI {acc['ai_correct']}/"
                  f"{acc['verified_fields']}, baseline {acc['baseline_correct']}/{acc['verified_fields']}.", ""]
        lines += [f"- {m['hospital']} `{m['field']}`: person {m['person']}, AI {m['ai']}, baseline {m['baseline']}" for m in acc["misses"]]
        lines += [""]
    lines += ["| Field | Methods agree | Baseline found a number | AI found a number |", "|---|---|---|---|"]
    for f, v in s["by_field"].items():
        lines.append(f"| {f.replace('_', ' ')} | {v['agree']}/{v['total']} | {v['baseline_found']}/{v['total']} | {v['ai_found']}/{v['total']} |")
    lines += ["", f"Policies compared: {s['policies_compared']} of {s['policies']} cached (skipped, no PDF in the repo: "
              f"{', '.join(x['policy'] for x in s['skipped']) or 'none'}).", "",
              "Every disagreement (the AI's value, the baseline's value, and the sentence the baseline took it from):", ""]
    for d in s["disagreements"]:
        sent = " ".join((d["baseline_sentence"] or "").replace("|", "/").split())[:240]
        lines.append(f"- {d['policy']} `{d['field']}`: AI {d['ai']}, baseline {d['baseline']}"
                     + (f" (from: “{sent}”)" if sent else " (baseline found no number)"))
    lines += ["", "The baseline was tuned twice after reading its misses (sentences split at PDF line breaks; a program name "
              "between “100%” and “discount”), then given the AI reader's own text extraction; see the docstring of "
              "`eval/baselines/policy_regex.py`. Unit tests: `backend/tests/test_policy_regex_baseline.py`.", ""]
    return lines


def repeat_identical(rep: dict[str, Any]) -> tuple[int, int, int, int]:
    """(runs identical to run 1 on what the app uses, runs, eligibility runs identical, eligibility runs)."""
    from eval.repeat_runs import engine_identical_runs

    n = rep["runs"]
    same = sum(b["identical_runs"] for b in rep["bills"])
    same += sum(engine_identical_runs(p) or p["decision_values_identical_runs"] for p in rep["policies"])
    total = n * (len(rep["bills"]) + len(rep["policies"]))
    elig = sum(p["eligibility_identical_runs"] for p in rep["policies"])
    return same, total, elig, n * len(rep["policies"])


def unseen_identical(rep: dict[str, Any]) -> Optional[tuple[int, int, int, int]]:
    done = [p for p in rep.get("unseen_policies") or [] if "skipped" not in p]
    if not done:
        return None
    return (sum(p["engine_values_identical_runs"] for p in done), sum(p["runs"] for p in done),
            sum(p["eligibility_identical_runs"] for p in done), sum(p["runs"] for p in done))


def repeat_summary_row(rep: dict[str, Any]) -> tuple[str, str]:
    same, total, elig, elig_total = repeat_identical(rep)
    n = rep["runs"]
    text = f"{same}/{total} runs; eligibility {elig}/{elig_total}"
    unseen = unseen_identical(rep)
    if unseen:
        text += f". Unseen live-mode hospitals ({rep['unseen_runs']}× each): {unseen[0]}/{unseen[1]} runs; eligibility {unseen[2]}/{unseen[3]}"
    return (f"Repeat runs identical ({n}× each, {len(rep['bills'])} bills + {len(rep['policies'])} policies; values the app uses)", text)


def repeat_section(rep: Optional[dict[str, Any]]) -> list[str]:
    lines = ["## 3. Repeatability (rubric R2)", ""]
    if not rep:
        return lines + ["Not run yet: `python -m eval.repeat_runs`.", ""]
    n = rep["runs"]
    lines += [stamp(rep), f"_Bills run {rep.get('bills_generated_at', '?')}; policies run {rep.get('policies_generated_at', '?')}._", "",
              f"Same input, {n} fresh model calls each (no cache). {rep['determinism_note']}", "",
              "| Input | Identical extracted values | Identical rule values the engine uses | Identical incl. informational fields | Identical full rules JSON | Identical eligibility (3 households) |",
              "|---|---|---|---|---|---|"]
    from eval.repeat_runs import INFORMATIONAL_KEYS, engine_identical_runs

    for b in rep["bills"]:
        lines.append(f"| Bill {b['bill']} | {b['identical_runs']}/{n} | — | — | — | — |")
    for p in rep["policies"]:
        eng = engine_identical_runs(p)
        lines.append(f"| Policy {p['policy']} | — | {f'{eng}/{n}' if eng is not None else 'not saved'} | "
                     f"{p['decision_values_identical_runs']}/{n} | {p['full_json_identical_runs']}/{n} | "
                     f"{p['eligibility_identical_runs']}/{n} |")
    lines += ["", f"Informational fields ({', '.join(f'`{k}`' for k in INFORMATIONAL_KEYS)}) are extracted and kept, but neither "
              "the rules engine nor the screens read them: every tier is checked as a percent of the poverty line, and the "
              "dollar-table case uses `uses_income_table`. `backend/tests/test_repeat_values.py` proves it: on all cached "
              "policies, changing `income_basis` to each of its 4 values never changes the answer for 5 households. A policy "
              "whose saved run lists only informational differences matched on every engine value in every run."]
    diffs = [(f"bill {b['bill']}", k, v) for b in rep["bills"] for k, v in b["differences"].items()] + \
            [(f"policy {p['policy']}", k, v) for p in rep["policies"] for k, v in {**p["decision_differences"], **p["eligibility_differences"]}.items()]
    lines += ["", "What differed between runs:" if diffs else "Nothing that the app uses differed between runs.", ""]
    lines += [f"- {where}: `{key}`{' (informational, not used to decide)' if key in INFORMATIONAL_KEYS else ''} took "
              f"{len(vals)} values: {', '.join(f'`{v}`' for v in vals)}" for where, key, vals in diffs]
    lines += ["", "Full-JSON differences are wording (quotes, tier descriptions, warnings); the table above separates them "
              "from the values the rules engine uses.", ""]
    unseen = rep.get("unseen_policies") or []
    if unseen:
        m = rep.get("unseen_runs", "?")
        lines += ["", f"### Hospitals live mode had never seen ({m} fresh reads each, run {rep.get('unseen_generated_at', '?')})", "",
                  "The same check on the live-mode hospitals from section 9 (policy fetched once, then read in memory each time).", "",
                  "| Policy | Identical rule values the engine uses | Identical full rules JSON | Identical eligibility (3 households) | Cost per read |",
                  "|---|---|---|---|---|"]
        for p in unseen:
            if "skipped" in p:
                lines.append(f"| {p['policy']} | not run ({p['skipped']}) | — | — | — |")
                continue
            lines.append(f"| {p['url']} | {p['engine_values_identical_runs']}/{m} | {p['full_json_identical_runs']}/{m} | "
                         f"{p['eligibility_identical_runs']}/{m} | {money(p['avg_cost_usd'])} |")
        lines += ["", "What differed:", ""]
        lines += [f"- {p['url']}: `{k}` took {len(v)} values: {', '.join(f'`{x}`' for x in v)}"
                  for p in unseen if "skipped" not in p for k, v in {**p["decision_differences"], **p["eligibility_differences"]}.items()]
        lines += ["", "A field that flips to “unclear” is flagged “needs checking” and shown to the patient, never used "
                  "silently; that is why eligibility can stay identical while a rule's status changes. These hospitals were "
                  "not used to tune the prompt.", ""]
    before = rep.get("policies_before_prompt_fix")
    if before:
        lines += ["### Before and after fixing the prompt", "",
                  f"The first policy run ({rep.get('policies_before_prompt_fix_generated_at', '?')}) disagreed with itself, so we fixed "
                  "the cause, not the number: the prompt had no rule for conditional requirements (Marshfield's residency rule is "
                  "waived for emergencies), for asset words outside an asset section, or for when to merge discount bands. Three "
                  "rules were added to `backend/prompts/policy_reader.md` and the policies were run again.", "",
                  "| Policy | Decision values identical, before → after | Eligibility identical, before → after |", "|---|---|---|"]
        after = {p["policy"]: p for p in rep["policies"]}
        for b in before:
            a = after.get(b["policy"], {})
            lines.append(f"| {b['policy']} | {b['decision_values_identical_runs']}/{n} → {a.get('decision_values_identical_runs', '—')}/{n} | "
                         f"{b['eligibility_identical_runs']}/{n} → {a.get('eligibility_identical_runs', '—')}/{n} |")
        lines += ["", "Before the fix: " + "; ".join(
            f"{b['policy']} `{k}` took values {', '.join(f'`{v}`' for v in vals)}"
            for b in before for k, vals in {**b["decision_differences"], **b["eligibility_differences"]}.items()) + ".", ""]
    return lines


def households_section(hh: Optional[dict[str, Any]]) -> list[str]:
    lines = ["## 4. End to end: 10 households (rubric R2, A3)", ""]
    if not hh:
        return lines + ["Not run yet: `python -m eval.run_households`.", ""]
    sources = hh.get("bill_sources") or {}
    how = ", ".join(f"{n} {k}" for k, n in sources.items()) or "saved reads"
    lines += [stamp(hh), "", f"**{hh['correct']}/{hh['total']} households correct** through the real pipeline: sample-bill "
              f"read ({how}) → hospital match → cached real policy → rules engine → application PDF. Expected results: "
              f"{hh['expectations_by']}; checked by: {hh['checked_by']}.", "",
              "| Household | Hospital | % of poverty line | Expected | Got | Correct |", "|---|---|---|---|---|---|"]
    for r in hh["rows"]:
        lines.append(f"| {r['id']} | {r['matched_slug']} | {r['percent_of_fpl']}% | {r['expected_status']} | {r['status']} | "
                     f"{'✅' if r['correct'] else '❌'} |")
    misses = [r for r in hh["rows"] if not r["correct"]]
    if misses:
        lines += ["", "Mismatches (kept, not hidden):", ""]
        lines += [f"- **{r['id']}**: expected `{r['expected_status']}`, engine said `{r['status']}`. {r['explanation']}" for r in misses]
    if hh.get("b_hand_key"):
        k = hh["b_hand_key"]
        lines += ["", f"B's hand-calculated key (10 households × 20 synthetic policies, 2026 table): "
                  f"{k['households_status_ok_2026']}/{k['households']} households and {k['status_ok_2026']}/{k['n']} results match on status."]
    return lines + [""]


def _manual_rows() -> list[dict[str, str]]:
    if not MANUAL_TIMING.exists():
        return []
    return list(csv.DictReader(MANUAL_TIMING.open(newline="")))


BILL_COST_TARGET_USD = 0.05  # the brief's target: under $0.05 per bill


def _mean(xs: list[float]) -> Optional[float]:
    return sum(xs) / len(xs) if xs else None


def manual_vs_billback(rep: Optional[dict[str, Any]], pb_accuracy: Optional[dict[str, Any]] = None) -> str:
    """One line for the results slide: a person with a stopwatch vs BillBack on the same job."""
    rows = [r for r in _manual_rows() if r["minutes_to_find_6_fields"] and TODO not in r["minutes_to_find_6_fields"]]
    minutes = []
    for r in rows:
        try:
            minutes.append(float(r["minutes_to_find_6_fields"]))
        except ValueError:
            continue
    policy_secs = _mean([p["avg_seconds"] for p in (rep or {}).get("policies", [])])
    by_hand = f"avg {minutes and round(_mean(minutes), 1)} min per policy (n={len(minutes)})" if minutes else f"pending ({TODO}: stopwatch rows)"
    correct = ("pending (person-verified key)" if not pb_accuracy or pb_accuracy.get("status") == "pending"
               else f"{pb_accuracy['ai_correct']}/{pb_accuracy['verified_fields']} (person-verified)")
    return f"By hand: {by_hand} · BillBack: {secs(policy_secs)} per new policy (cached hospital ~0 s) · fields correct: {correct}"


def timing_section(bench_stats: dict[str, Any], rep: Optional[dict[str, Any]], hh: Optional[dict[str, Any]],
                   live: Optional[dict[str, Any]] = None, pb: Optional[dict[str, Any]] = None) -> list[str]:
    lines = ["## 5. Speed and cost (rubric V2)", ""]
    a = bench_stats.get("a") or {}
    policy_secs = _mean([p["avg_seconds"] for p in (rep or {}).get("policies", [])])
    policy_cost = _mean([p["avg_cost_usd"] for p in (rep or {}).get("policies", [])])
    live_ok = [r for r in (live or {}).get("rows", []) if "error" not in r]
    live_secs, live_cost = _mean([r["seconds"] for r in live_ok]), _mean([r["cost_usd"] for r in live_ok if r.get("cost_usd")])
    bill_cost = a.get("avg_cost_usd")
    lines += ["| Step | Average | Source |", "|---|---|---|",
              f"| Bill read (AI) | {secs(a.get('avg_seconds'))}, {money(bill_cost)} | bill benchmark, Method A ({a.get('bills_run', '—')} bills) |",
              f"| Policy read, first time a curated hospital is seen (AI) | {secs(policy_secs)}, {money(policy_cost)} | "
              f"repeat runs (3 policies × {(rep or {}).get('runs', '—')}) |",
              f"| Policy read, live mode, a hospital we'd never seen (fetch + AI) | {secs(live_secs)}, {money(live_cost)} | "
              f"live-mode check ({len(live_ok)} hospitals) |",
              "| Policy read, cached hospital | ~0 s, $0 | cache lookup, no model call |",
              f"| Rules engine + packet, per household | {secs(_mean([r['seconds'] for r in hh['rows']]) if hh else None)} (incl. match) | households end to end |",
              "", "The app also logs these per step in memory and shows them on the dev panel (`?dev=1`). Timings for the "
              "week-2 flows (multi-page and messy bills, insurance statements) are added when their evals write results.", ""]
    if bill_cost is not None and policy_cost is not None:
        first = bill_cost + policy_cost
        verdict = "under" if first < BILL_COST_TARGET_USD else "over"
        lines += [f"**Cost against the $0.05-per-bill target:** a bill at a hospital we've already read costs "
                  f"{money(bill_cost)} (under). The first bill at a new hospital also pays for reading its policy once: "
                  f"{money(bill_cost)} + {money(policy_cost)} = {money(first)}, which is **{verdict}** the target; every "
                  "later bill at that hospital uses the saved reading. Trimming pages with no financial-assistance words "
                  "before sending the policy is the planned fix.", ""]
    lines += ["### A person vs. BillBack, finding the 6 fields in a policy", "", manual_vs_billback(rep, (pb or {}).get("accuracy")), ""]
    rows = [r for r in _manual_rows() if r["minutes_to_find_6_fields"] and TODO not in r["minutes_to_find_6_fields"]]
    if not rows:
        lines += [f"{TODO}: fill in `eval/manual_timing.csv` (3 people × 3 policies, stopwatch minutes to find the 6 fields "
                  "by reading the PDF); this table fills itself in on the next run.", ""]
    else:
        lines += ["| Policy | Person | Person (minutes) | BillBack policy read (seconds) |", "|---|---|---|---|"]
        lines += [f"| {r['policy']} | {r['reader']} | {r['minutes_to_find_6_fields']} | {secs(policy_secs)} |" for r in rows]
        lines.append("")
    lines += ["Why manual reading matters: Dollar For's staff built their database by reading hospital policies by hand, "
              "two researchers per policy ([Health Affairs, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC12230784/)).", ""]
    return lines


# Rubric R3: each failure the app handles, how plain code detects it, what the patient sees, and the test that covers it.
# run_all checks every test listed here still exists, so the table can't silently point at a deleted test.
FAILURES = [
    ("Blurry, dark or tiny photo",
     "plain code: sharpness (variance of the Laplacian) < 150, short side < 500 px, or mean brightness < 40; unreadable "
     "if > 2 fields are missing or under 0.5 confidence", "warning: the photo is hard to read → *Retake* or *Enter by hand*, "
     "pre-filled with what was read",
     ["backend/tests/test_failures.py::test_blurred_copy_is_detected_as_blurry",
      "backend/tests/test_failures.py::test_blurry_photo_with_shaky_fields_is_unreadable_but_keeps_what_was_read",
      "backend/tests/test_failures.py::test_tiny_photo_is_too_small"]),
    ("AI service down, slow or rate-limited",
     "transient error → 3 tries with backoff, each try capped (12 s bills), 30 s total; then `ai_unavailable` (503)",
     "error: the reader is busy → *Try again* or *Enter by hand*; curated hospitals don't need the AI after the bill",
     ["backend/tests/test_failures.py::test_three_failures_raise_model_unavailable",
      "backend/tests/test_failures.py::test_one_hung_call_cannot_use_the_whole_budget",
      "backend/tests/test_failures.py::test_api_returns_clean_503_with_code_and_no_stack_trace",
      "backend/tests/test_demo_triggers.py::test_ai_down_runs_every_retry_then_says_ai_unavailable"]),
    ("A bill field the AI isn't sure of",
     "confidence < 0.8 or a failed code check → `fields_to_confirm`", "the field is highlighted for the patient to confirm",
     ["backend/tests/test_failures.py::test_fields_under_point_eight_must_be_confirmed"]),
    ("Policy link that isn't a policy",
     "typed codes: `not_pdf`, `no_pdf_link`, `not_policy`, `pdf_encrypted`, `pdf_empty`, `too_short`, `fetch_timeout`, `bad_url`",
     "a plain message for each, plus *upload the PDF* or *type the two limits yourself*",
     ["backend/tests/test_live_mode.py::test_unreadable_documents_get_a_clear_code",
      "backend/tests/test_live_mode.py::test_fetch_failures_map_to_codes",
      "backend/tests/test_live_mode.py::test_html_page_without_a_policy",
      "backend/tests/test_live_mode.py::test_download_timeout"]),
    ("A policy quote that isn't in the document",
     "code checks every quote against the PDF text (normalized, fuzzy ≥ 0.90); not found → confidence capped",
     "the rule shows “needs checking” and is never used as a pass (“we can't tell” instead)",
     ["backend/tests/test_live_mode.py::test_quote_missing_from_the_pdf_needs_checking_and_is_never_a_pass"]),
    ("Invalid household answers",
     "size 1–20, income 0–10,000,000, state code; checked in the API and the form",
     "an inline message on the field, in English or Spanish",
     ["backend/tests/test_failures.py::test_invalid_household_input_is_rejected_with_the_field_named"]),
    ("Hospital not in our list",
     "fuzzy search must match every word of the query; no confident wrong match",
     "how to find the policy, paste a link or upload it, type the limits, or Dollar For: never a dead end",
     ["backend/tests/test_live_mode.py::test_search_does_not_match_a_different_hospital_on_a_shared_word",
      "backend/tests/test_live_mode.py::test_unknown_hospital_is_not_matched"]),
]


def _test_exists(node: str) -> bool:
    path, _, name = node.partition("::")
    file = REPO / path
    return file.exists() and re.search(rf"^def {re.escape(name)}\(", file.read_text(), re.M) is not None


def failures_section() -> list[str]:
    lines = ["## 10. Failures the app handles (rubric R3)", "",
             "| Failure | How plain code detects it | What the patient sees | Tests |", "|---|---|---|---|"]
    missing = []
    for what, detect, message, tests in FAILURES:
        missing += [t for t in tests if not _test_exists(t)]
        names = "<br>".join(f"`{t.split('::')[1]}`" for t in tests)
        lines.append(f"| {what} | {detect} | {message} | {names} |")
    lines += ["", ("All listed tests exist and run in `pytest` (section 7)." if not missing else
                   "**Listed tests that no longer exist:** " + ", ".join(f"`{t}`" for t in missing)),
              "Both failures shown in the video use the shipping code: the blurry-photo sample is a real fixture "
              "(`eval/data/bills/bill_12_very_blurry.jpg`) through the real check, and `?simulate=ai_down` (only with "
              "`DEMO_TRIGGERS=1`) swaps in a model client that times out, so the real retry path runs.", ""]
    return lines


def confirm_stats(a: dict[str, Any]) -> dict[str, int]:
    """Wrong bill fields, how many the confirm step sent back to the patient, and how many got past it."""
    wrong = a["total"] - a["correct"]
    missed = a.get("wrong_and_not_sent_to_patient", 0) or 0
    return {"wrong": wrong, "caught": wrong - missed, "got_past": missed}


def confirm_row(a: dict[str, Any], g: Optional[dict[str, Any]]) -> tuple[str, str]:
    c = confirm_stats(a)
    policy = f"; policy fields flagged “needs checking”: {g['flags']['flagged']}/{g['flags']['fields']}" if g else ""
    return ("Patient asked to confirm (AI reads, code checks, patient confirms)",
            f"bill fields {a['fields_to_confirm']}/{a['total']}{policy}; wrong bill fields that got past the confirm step: "
            f"**{c['got_past']}** of {c['wrong']}")


def low_conf_section(bench_stats: dict[str, Any], g: Optional[dict[str, Any]] = None) -> list[str]:
    a = bench_stats.get("a")
    if not a:
        return []
    total, c = a["total"], confirm_stats(a)
    lines = ["## 6. Fields sent back to the patient (rubric A2)", "",
             "AI reads; plain code checks (quote found in the document, sanity ranges, image quality); anything under 0.8 "
             "confidence or failing a check goes to the patient to confirm; plain code decides.", "",
             "| | Count |", "|---|---|",
             f"| Bill fields under 0.8 confidence | {a['low_confidence_fields']}/{total} |",
             f"| Bill fields the app asked the patient to confirm (low confidence or failed a code check) | {a['fields_to_confirm']}/{total} |",
             f"| Bill fields the AI got wrong (a wrong value or a blank) | {c['wrong']}/{total} |",
             f"| …of those, sent to the patient to confirm | {c['caught']}/{c['wrong']} |",
             f"| …of those, that would have gone through without the confirm step | {c['caught']} |",
             f"| …of those, that got past the confirm step | **{c['got_past']}** |"]
    if g:
        f = g["flags"]
        lines.append(f"| Policy rule fields flagged “needs checking” (shown to the patient, never used silently) | {f['flagged']}/{f['fields']} |")
    lines += ["", "This table covers the 12 benchmark bills. Messy documents (multi-page, collections letters, payment "
              "plans, EOBs, ...) are scored in section 10 (`eval/results/bench_messy_bills.json`). The app counts "
              "confirmations per session in memory (dev panel) and stores nothing.", ""]
    return lines


def tests_section(pt: Optional[dict[str, Any]]) -> list[str]:
    if not pt:
        return []
    return ["## 7. Tests", "", f"`pytest`: {pt.get('line', '')} ({stamp(pt)[1:-1]}).", ""]


MESSY_ACTION_WORDS = {
    "continue": "read, then confirm anything under 0.8", "retake_area": "asks to retake that part or type it",
    "add_page": "asks for the missing page", "pick_account": "patient picks the account",
    "confirm_amount": "shows both amounts; patient confirms", "ask_full_balance": "asks for the full balance",
    "collections_letter": "names the original hospital; patient confirms", "request_itemized": "suggests asking for the itemized bill",
    "not_medical": "says it isn't a hospital bill", "insurance_eob": "says it's an insurance statement, not the bill", "unreadable": "retake or type it",
}


def _rule_lines(rule: str) -> list[str]:
    """The bench's rule text (from its docstring) as a lead-in line plus one numbered line per condition."""
    head, *items = re.split(r"\n\s*(?=\d\.\s)", rule.strip())
    return [" ".join(head.split()), *[" ".join(i.split()) for i in items]]


def messy_section(m: Optional[dict[str, Any]]) -> list[str]:
    lines = ["## 10. Messy documents (EvoHacks II judges' feedback)", ""]
    if not m or not m.get("rows"):
        return lines + [f"Not run yet: `python -m eval.bench_messy_bills` ({TODO} needs an API key).", ""]
    s = m["summary"]
    lines += [stamp(m.get("meta") or m), "",
              "16 fictional documents for the brief's 15 cases (`eval/data/messy/make_messy.py`; truth written when each "
              "document was drawn). Each goes through the app's own path: orientation check, per-page read, merge, then "
              "plain-code triage (`backend/bill_reader/triage.py`). A document counts as handled correctly "
              + _rule_lines(m["rule"])[0], "", *_rule_lines(m["rule"])[1:], "",
              f"**Handled correctly: {s['handled']}/{s['documents']} documents ({s['cases']} cases).** "
              f"Fields printed on the documents read correctly: {frac(s['fields_correct'], s['fields_scored'])}. "
              f"Average {secs(s['avg_seconds'])} and {money(s['avg_cost_usd'])} per document.", "",
              "| # | Document | What BillBack did | Expected | Handled | Fields right |", "|---|---|---|---|---|---|"]
    for r in m["rows"]:
        did = MESSY_ACTION_WORDS.get(r["action"] or "", r["action"] or "error")
        lines.append(f"| {r['case']} | {r['title']} | `{r['action']}`: {did} | {', '.join(r['expected_actions'])} | "
                     f"{'yes' if r['handled'] else '**no**'} | {r['fields_correct']}/{r['fields_scored']} |")
    lines.append("")
    misses = s.get("misses") or {}
    lines += ["Every miss:", "", *([f"- {k}: {'; '.join(v)}" for k, v in misses.items()] or ["- none on this run"]), ""]
    wrong_fields = [f"{r['name']} `{f}`" for r in m["rows"] for f, ok in r["field_checks"].items() if not ok]
    if wrong_fields:
        lines += ["Fields not read correctly (each was blank or sent to the patient to confirm unless listed as a miss "
                  "above): " + ", ".join(wrong_fields) + ".", ""]
    return lines


def coverage_section(match: Optional[dict[str, Any]]) -> list[str]:
    """Section 11: hospitals searchable nationwide, policy links, and how well bills are matched."""
    import json as _json

    lines = ["## 11. Every US hospital (EvoHacks II judges' feedback)", ""]
    meta_path = REPO / "data" / "cms_hospitals.meta.json"
    if meta_path.exists():
        meta = _json.loads(meta_path.read_text())
        links = _json.loads((REPO / "data" / "cms_policy_links.json").read_text())["links"]
        named = sum(1 for v in links.values() if v["evidence"] == "named_in_policy")
        lines += [f"Hospitals searchable: **{meta['rows']:,}**, every hospital registered with Medicare "
                  f"([CMS Hospital General Information]({meta['source_page']}), released {meta['cms_released']}). "
                  f"{len(links)} of them are covered by a policy we read: {named} named in the policy itself and "
                  f"{len(links) - named} by the system's name in the policy's states "
                  "(`scripts/link_cms_to_policies.py`; no fuzzy links). Every other hospital gets the "
                  "\"not listed\" path with its phone number from CMS.", ""]
    if not match:
        return lines + ["Matching not measured yet: `python -m eval.match_rate`.", ""]
    s = match["summary"]
    lines += [stamp(match), "", "A bill's hospital name + address through `POST /api/hospitals/match` (no model calls). "
              "\"Wrong\" is the dangerous case (another hospital's policy or facility); \"no match\" is safe (the "
              "patient picks from search).", "",
              "| Set | What it is | Right | Wrong | No match |", "|---|---|---|---|---|"]
    about = {"A": "bills and linked facilities of hospitals we have a policy for",
             "B": "20 random CMS hospitals with no policy, with their street address",
             "B-hard": "the same 20 with only a PO box and state",
             "N": "15 made-up hospital names (must match nothing)"}
    for k, t in s.items():
        lines.append(f"| {k} | {about.get(k, '')} | {t['right']}/{t['cases']} | {t['wrong']} | {t['no_match']} |")
    lines += ["", "The first run of the harder sets found two wrong policy matches in the existing matcher (generic "
              "words only: \"St Luke's Miners Memorial Hospital\" -> Fort HealthCare's alias \"Fort Memorial "
              "Hospital\"); names now need their distinctive words (`backend/hospital_names.py`).", ""]
    return lines


def summary_table(bench_stats, g, rep, hh, pt, pb=None, messy=None, match=None) -> list[str]:
    a, b = bench_stats.get("a"), bench_stats.get("b")
    rows = []
    if a and b and bench_stats.get("b_complete"):
        rows.append(("Bill fields correct, AI vs. Tesseract baseline", f"{frac(a['correct'], a['total'])} vs. {frac(b['correct'], b['total'])}"))
    elif a and b:
        same = bench_stats["same"]
        rows.append(("Bill fields correct (AI), all bills", frac(a["correct"], a["total"])))
        rows.append(("AI vs. Tesseract baseline", f"baseline incomplete (Tesseract not installed): on the {same['bills']} text-PDF "
                     f"bills both ran, {frac(same['a'], same['total'])} vs. {frac(same['b'], same['total'])}"))

    if a:
        rows.append(("Wrong bill values returned, AI vs. baseline (blanks not counted)",
                     f"{a.get('wrong_values_returned', '—')} vs. {b.get('wrong_values_returned', '—') if b else '—'}"))
        rows.append(("Time and cost per bill (AI)", f"{secs(a['avg_seconds'])}, {money(a['avg_cost_usd'])}"))
    if g:
        acc = g["accuracy"]
        rows.append(("Policy fields correct (of 120)", "pending (no person-verified key yet)" if acc["status"] == "pending"
                     else f"{acc['correct']}/{acc['verified_rows']} verified"))
        rows.append(("Policy quotes found word for word in the PDF", f"{g['flags']['quotes_verified']}/{g['flags']['stated']}"))
        rows.append(("Policy fields flagged “needs checking”", f"{g['flags']['flagged']}/{g['flags']['fields']} (precision: "
                     + ("pending" if acc["status"] == "pending" else pct(acc["flagged_and_wrong"], acc["flagged_rows"])) + ")"))
    if a:
        rows.append(confirm_row(a, g))
    rows.append(("A person vs. BillBack (finding the 6 policy fields)", manual_vs_billback(rep, (pb or {}).get("accuracy"))))
    if pb:
        rows.append(policy_bench_row(pb))
    if rep:
        rows.append(repeat_summary_row(rep))
    if hh:
        rows.append(("Households correct end to end", f"{hh['correct']}/{hh['total']}"))
    if messy and messy.get("summary"):
        ms = messy["summary"]
        rows.append(("Messy documents handled correctly", f"{ms['handled']}/{ms['documents']} ({ms['cases']} cases); "
                     f"fields {frac(ms['fields_correct'], ms['fields_scored'])}"))
    if match and match.get("summary"):
        s = match["summary"]
        right = sum(t["right"] for t in s.values())
        total = sum(t["cases"] for t in s.values())
        wrong = sum(t["wrong"] for t in s.values())
        rows.append(("Hospital matching: right / wrong (all sets)", f"{right}/{total} right, {wrong} wrong"))
    if pt:
        rows.append(("Tests", pt.get("line", "")))
    return ["| Measure | Result |", "|---|---|", *[f"| {k} | {v} |" for k, v in rows], ""]


def live_section(live: Optional[dict[str, Any]]) -> list[str]:
    if not (live and live.get("rows")):
        return [f"Pending: {TODO} add 2–3 policy links for hospitals not in our set to `eval/live_mode_check.py`, run it, "
                "and fill in the hand-check column.", ""]
    from eval.live_mode_check import hand_check_status

    hc = hand_check_status()
    ok = [r for r in live["rows"] if "error" not in r]
    lines = [stamp(live), "", f"Read in memory only (nothing cached), the way the app does it: {len(ok)} of {len(live['rows'])} "
             "links worked. Extracted rules for a person to check: `eval/results/live_mode_check.csv` (columns "
             "`hand_check_value`, `reader_right`, `checked_by`).", "",
             "**Hand-checked by the team: " + (f"{hc['right']}/{hc['checked']} fields right ✓ ({hc['checked']} of {hc['fields']} checked)**"
                                               if hc["checked"] else f"not yet checked** ({TODO}, A)"), ""]
    for r in live["rows"]:
        if "error" in r:
            lines += [f"- **Did not work:** {r['url']}: `{r.get('code', '')}`: {r['error']}", ""]
            continue
        mine = (hc.get("by_url") or {}).get(r["url"], {})
        check = f"{mine['right']}/{mine['checked']} right" if mine.get("checked") else "not yet checked"
        lines += [f"**{r['hospital']}** ({r.get('state') or '?'}), {'a hospital web page; the reader found the policy PDF on it' if r.get('kind') == 'pdf' and not r['url'].lower().split('?')[0].endswith('.pdf') else 'a direct PDF link' if r.get('kind') == 'pdf' else 'policy text on a web page'}, "
                  f"read in {secs(r.get('seconds'))} for {money(r.get('cost_usd'))} from {r['url']}. Hand check: {check}.", "",
                  "| Rule | What the reader found | Page | Quote found in the document | Needs checking |",
                  "|---|---|---|---|---|",
                  *[f"| {k} | {f['value']} | {f['page'] or '—'} | {f['verified'] if f['verified'] is not None else '—'} | "
                    f"{'yes' if f['needs_checking'] else 'no'} |" for k, f in r["fields"].items()], ""]
    return lines


def write_results(step_errors: dict[str, Optional[str]]) -> str:
    bench, g, rep = load_result("bench_bill_reader"), load_result("policy_grounding"), load_result("repeat_runs")
    hh, pt, live = load_result("households_e2e"), load_result("pytest"), load_result("live_mode_check")
    pb = load_result("bench_policy_reader")
    messy = load_result("bench_messy_bills")
    match = load_result("match_rate")
    bill_lines, bench_stats = bill_section(bench)
    lines = ["# BillBack results", "",
             "Generated by `python eval/run_all.py` (do not edit by hand; edit the scripts in `eval/`). Every number comes "
             "from a script run recorded in `eval/results/*.json` with its time, model and commit. Bills and households are fictional.", "",
             *summary_table(bench_stats, g, rep, hh, pt, pb, messy, match),
             *bill_lines, *policy_section(g), *policy_bench_section(pb), *repeat_section(rep), *households_section(hh),
             *timing_section(bench_stats, rep, hh, live, pb), *low_conf_section(bench_stats, g), *tests_section(pt),
             "## 8. How fields are compared", "", compare.RULES_TEXT + " (Code: `eval/compare.py`, tests: `backend/tests/test_compare.py`.)", "",
             "## 9. Live mode on hospitals we hadn't seen", ""]
    lines += live_section(live)
    lines += messy_section(messy)
    lines += coverage_section(match)
    lines += failures_section()
    failed = {k: v for k, v in step_errors.items() if v}
    if failed:
        lines += ["", "## Steps that failed on the last run", "", *[f"- {k}: {v}" for k, v in failed.items()]]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    return RESULTS_MD.as_posix()


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="no model calls; reuse saved live runs")
    ap.add_argument("--runs", type=int, default=5, help="repeat runs per input")
    ap.add_argument("--report-only", action="store_true", help="only rebuild docs/RESULTS.md from saved results")
    args = ap.parse_args(argv)
    errors = {} if args.report_only else run_steps(args.offline, args.runs)
    print(f"\nwrote {write_results(errors)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
