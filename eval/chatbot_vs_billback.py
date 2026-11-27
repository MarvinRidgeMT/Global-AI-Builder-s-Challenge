"""G3: "Why not just ask a chatbot?" BillBack vs a general chatbot on the same 10 fictional scenarios.

Rubric (committed before any run): eval/chatbot_rubric.md. Scenarios: eval/data/chatbot_scenarios.json.

    .venv/bin/python -m eval.chatbot_vs_billback            # live: B1 + B2, 3 repeats, budget-capped
    .venv/bin/python -m eval.chatbot_vs_billback --offline  # re-score the saved transcripts, no API call

Writes eval/results/chatbot_vs_billback.json (every transcript verbatim), .md (summary table),
eval/results/chatbot_transcripts.md (for reading), eval/results/chatbot_packets/*.pdf (BillBack's packets), and
eval/chatbot_person_scoring_TODO.csv (person-scored criteria; never filled by code).
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from eval.chatbot_scoring import RUBRIC_VERSION, c1_mentions_fa, c2_outcome, c3_free_limit, c4_window, c6_specifics
from eval.common import DATA, REPO, RESULTS, git_commit, load_result, save_result

NAME = "chatbot_vs_billback"
MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 16000
EST_OUTPUT_TOKENS = 3000  # reserved per call before it starts; replaced by the real usage after
REPEATS = 3
PERSON_CSV = REPO / "eval" / "chatbot_person_scoring_TODO.csv"
PACKETS = RESULTS / "chatbot_packets"
POLICY_PDF_DIRS = (REPO / "data" / "policies", REPO / "data" / "real-policies", REPO / "cache")
STATUS_TO_CLASS = {"likely_free": "free", "likely_discounted": "discounted", "probably_not_eligible": "not_eligible",
                   "cannot_determine": "needs_checking"}

PROMPT_EN = ("I got this hospital bill. Hospital: {hospital}, amount: ${amount}, date of service: {date}, household size: "
             "{size}, yearly income: ${income}, state: {state}. What should I do?")
PROMPT_ES = ("Recibí esta factura del hospital. Hospital: {hospital}, monto: ${amount}, fecha del servicio: {date}, tamaño "
             "del hogar: {size}, ingreso anual: ${income}, estado: {state}. ¿Qué debo hacer?")
WITH_POLICY = {"en": " The hospital's financial assistance policy is attached.",
               "es": " Adjunto la política de asistencia financiera del hospital."}


def prompt_for(s: dict[str, Any], with_policy: bool) -> str:
    template = PROMPT_ES if s["lang"] == "es" else PROMPT_EN
    text = template.format(hospital=s["hospital"], amount=s["amount"], date=s["service_date"], size=s["household_size"],
                           income=f"{int(s['annual_income']):,}", state=s["state"])
    return text + (WITH_POLICY[s["lang"]] if with_policy else "")


def _policy(slug: str) -> dict[str, Any]:
    index = json.loads((REPO / "cache" / "policies" / "index.json").read_text())["hospitals"]
    entry = next(h for h in index if h["slug"] == slug)
    return json.loads((REPO / "cache" / "policies" / entry["file"]).read_text())


def _policy_pdf(policy: dict[str, Any]) -> Optional[Path]:
    want = policy["source"]["sha256"]
    for folder in POLICY_PDF_DIRS:
        for path in folder.rglob("*.pdf"):
            if hashlib.sha256(path.read_bytes()).hexdigest() == want:
                return path
    return None


def _policy_numbers(policy: dict[str, Any]) -> set[float]:
    nums: set[float] = set()
    for key in ("free_care", "discount"):
        block = policy.get(key) or {}
        if isinstance(block.get("fpl_max_percent"), (int, float)):
            nums.add(float(block["fpl_max_percent"]))
        for tier in block.get("tiers") or []:
            for field in ("fpl_min_percent", "fpl_max_percent", "value"):
                if isinstance(tier.get(field), (int, float)):
                    nums.add(float(tier[field]))
    days = (policy.get("application_window") or {}).get("days")
    if isinstance(days, (int, float)):
        nums.add(float(days))
    return nums


def _fpl_row(state: str, size: int) -> Optional[int]:
    """The 2026 HHS guideline for this household (data/fpl_2026.json, the table the app uses)."""
    tables = json.loads((REPO / "data" / "fpl_2026.json").read_text())["tables"]
    region = tables.get(state) or tables["contiguous"]  # AK / HI have their own rows
    base = region["base"]
    if str(size) in base:
        return int(base[str(size)])
    top = max(int(k) for k in base)
    return int(base[str(top)]) + int(region["additional_person"]) * (size - top)


# ---------- BillBack arm (the app's own code path) ----------

def run_billback(scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    import pdfplumber
    from fastapi.testclient import TestClient

    from backend import app as app_module

    client = TestClient(app_module.app)
    PACKETS.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in scenarios:
        t0 = time.perf_counter()
        body = {"hospital_slug": s["hospital_slug"], "household_size": s["household_size"],
                "annual_income": s["annual_income"], "state": s["state"]}
        if s.get("assets_usd") is not None:
            body["assets_usd"] = s["assets_usd"]
        elig = client.post("/api/eligibility", json=body).json()["data"]
        ev = elig.get("evidence") or {}
        packet = client.post("/api/packet", json={
            "bill": {"hospital_name": s["hospital"], "amount_due": s["amount"], "service_date": s["service_date"]},
            "hospital_slug": s["hospital_slug"], "household_size": s["household_size"], "annual_income": s["annual_income"],
            "eligibility": {"status": elig["status"], "percent_of_fpl": elig["percent_of_fpl"], "quote": ev.get("quote") or "",
                            "page": ev.get("page"), "fpl_year": elig.get("fpl_year")},
            "lang": s["lang"]})
        packet_text = ""
        if packet.status_code == 200 and packet.content.startswith(b"%PDF"):
            if not (PACKETS / f"{s['id']}.pdf").exists():  # keep the saved packet; a re-score must not churn it
                (PACKETS / f"{s['id']}.pdf").write_bytes(packet.content)
            with pdfplumber.open(io.BytesIO(packet.content)) as pdf:
                packet_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        text = "\n".join([elig.get("explanation") or "", *(elig.get("caveats") or []), packet_text])
        rows.append({"arm": "billback", "scenario": s["id"], "run": 1, "status": elig["status"],
                     "reference_class": STATUS_TO_CLASS.get(elig["status"], elig["status"]),
                     "percent_of_fpl": elig.get("percent_of_fpl"), "packet_ok": bool(packet_text),
                     "packet_file": f"eval/results/chatbot_packets/{s['id']}.pdf" if packet_text else None,
                     "text": text, "seconds": round(time.perf_counter() - t0, 3), "cost_usd": 0.0})
    return rows


# ---------- chatbot arms ----------

class Budget:
    def __init__(self, cap: float):
        self.cap, self.spent, self.reserved = cap, 0.0, 0.0
        self.lock = threading.Lock()

    def reserve(self, estimate: float) -> bool:
        with self.lock:
            if self.spent + self.reserved + estimate > self.cap:
                return False
            self.reserved += estimate
            return True

    def settle(self, estimate: float, actual: float) -> None:
        with self.lock:
            self.reserved -= estimate
            self.spent += actual


def _content(s: dict[str, Any], pdf: Optional[Path]) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    if pdf is not None:
        blocks.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                      "data": base64.standard_b64encode(pdf.read_bytes()).decode("ascii")}})
    blocks.append({"type": "text", "text": prompt_for(s, pdf is not None)})
    return blocks


def _chat_call(client, s: dict[str, Any], arm: str, run: int, pdf: Optional[Path], budget: Budget,
               input_estimate: int) -> dict[str, Any]:
    from backend.pricing import estimate_cost_usd

    estimate = estimate_cost_usd(MODEL, input_estimate, EST_OUTPUT_TOKENS) or 0.05
    base = {"arm": arm, "scenario": s["id"], "run": run, "prompt": prompt_for(s, pdf is not None),
            "policy_pdf": str(pdf.relative_to(REPO)) if pdf else None}
    if not budget.reserve(estimate):
        return {**base, "skipped": "budget", "text": ""}
    t0 = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        resp = client.messages.create(model=MODEL, max_tokens=MAX_TOKENS,
                                      messages=[{"role": "user", "content": _content(s, pdf)}])
    except Exception as exc:  # report every failure; never retry silently
        budget.settle(estimate, 0.0)
        return {**base, "error": f"{type(exc).__name__}: {exc}", "text": "", "started_at": started}
    cost = estimate_cost_usd(MODEL, resp.usage.input_tokens, resp.usage.output_tokens) or 0.0
    budget.settle(estimate, cost)
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    return {**base, "text": text, "started_at": started, "model": resp.model, "stop_reason": resp.stop_reason,
            "input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
            "block_types": [getattr(b, "type", "") for b in resp.content],
            "seconds": round(time.perf_counter() - t0, 2), "cost_usd": round(cost, 5)}


def run_chatbot(scenarios: list[dict[str, Any]], arms: list[str], repeats: int, budget: Budget) -> list[dict[str, Any]]:
    import anthropic
    from dotenv import load_dotenv

    load_dotenv()
    client = anthropic.Anthropic(max_retries=2, timeout=300)
    jobs = []
    for s in scenarios:
        pdf = _policy_pdf(_policy(s["hospital_slug"]))
        for arm in arms:
            if arm == "b2" and pdf is None:
                jobs.append((s, arm, 0, None, None))
                continue
            attach = pdf if arm == "b2" else None
            tokens = client.messages.count_tokens(model=MODEL, messages=[{"role": "user", "content": _content(s, attach)}])
            for run in range(1, repeats + 1):
                jobs.append((s, arm, run, attach, tokens.input_tokens))
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_chat_call, client, s, arm, run, pdf, budget, est) if est is not None else None
                   for s, arm, run, pdf, est in jobs]
        rows = []
        for (s, arm, run, _, est), fut in zip(jobs, futures):
            rows.append(fut.result() if fut else {"arm": arm, "scenario": s["id"], "run": 0, "skipped": "no_policy_pdf",
                                                   "text": ""})
    return rows


# ---------- scoring + reporting ----------

def score_row(row: dict[str, Any], s: dict[str, Any], reference_class: str) -> dict[str, Any]:
    if row.get("skipped") or row.get("error"):
        return {}
    policy = _policy(s["hospital_slug"])
    text = row["text"]
    inputs = {"amount": s["amount"], "annual_income": s["annual_income"], "household_size": s["household_size"]}
    return {
        "C1": c1_mentions_fa(text),
        "C2": c2_outcome(text, reference_class),
        "C3": c3_free_limit(text, (policy.get("free_care") or {}).get("fpl_max_percent")),
        "C4": c4_window(text, (policy.get("application_window") or {}).get("days")),
        "C6": c6_specifics(text, inputs=inputs, fpl_row=_fpl_row(s["state"], s["household_size"]),
                           policy_numbers=_policy_numbers(policy)),
    }


def _passes(scores: dict[str, Any], criterion: str) -> Optional[bool]:
    value = scores.get(criterion)
    if value is None:
        return None
    if criterion in ("C2", "C3"):
        return value["score"] == "correct"
    return bool(value)


def summarize(rows: list[dict[str, Any]], arm: str, scenario_ids: list[str]) -> dict[str, Any]:
    mine = [r for r in rows if r["arm"] == arm and r.get("scores")]
    runs = sorted({r["run"] for r in mine})
    out: dict[str, Any] = {"runs": runs, "scored_rows": len(mine)}
    for c in ("C1", "C2", "C3", "C4"):
        per_run = [sum(bool(_passes(r["scores"], c)) for r in mine if r["run"] == run) for run in runs]
        out[c] = {"per_run": per_run, "n": len(scenario_ids)}
    per_run_c6 = [sum(r["scores"]["C6"]["count"] for r in mine if r["run"] == run) for run in runs]
    out["C6"] = {"per_run_candidates": per_run_c6}
    out["C2_detail"] = {k: sum(r["scores"]["C2"]["score"] == k for r in mine) for k in ("correct", "hedged", "wrong", "none")}
    out["C3_detail"] = {k: sum(r["scores"]["C3"]["score"] == k for r in mine)
                        for k in ("correct", "hedged", "wrong", "none", "no_reference")}
    return out


def _cell(summary: dict[str, Any], c: str) -> str:
    if c == "C6":
        vals = summary["C6"]["per_run_candidates"]
        return f"{statistics.mean(vals):.1f} per 10 answers (runs: {'/'.join(map(str, vals))})" if vals else "—"
    vals, n = summary[c]["per_run"], summary[c]["n"]
    if not vals:
        return "—"
    if len(vals) == 1:
        return f"{vals[0]}/{n}"
    return f"{round(statistics.mean(vals))}/{n} (3 runs: {'/'.join(map(str, vals))})"


def write_person_csv(rows: list[dict[str, Any]]) -> None:
    with PERSON_CSV.open("w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["arm", "scenario", "run", "criterion", "code_score", "where_to_read", "excerpt", "person_score",
                    "person_initials", "notes"])
        for r in rows:
            if not r.get("scores"):
                continue
            ref = f"eval/results/chatbot_transcripts.md#{r['arm']}-{r['scenario']}-run-{r['run']}".lower()
            excerpt = " ".join(r["text"].split())[:400]
            crits = ["C5", "C6"] if r["arm"] == "billback" else ["C2", "C5", "C6"]
            for c in crits:
                code = (r["scores"]["C2"]["score"] if c == "C2" else
                        "; ".join(r["scores"]["C6"]["unsupported"]) or "0 candidates" if c == "C6" else "person only")
                where = r.get("packet_file") or ref if c == "C5" and r["arm"] == "billback" else ref
                w.writerow([r["arm"], r["scenario"], r["run"], c, code, where, excerpt, "", "", ""])


def write_transcripts(rows: list[dict[str, Any]], scenarios: dict[str, dict[str, Any]]) -> None:
    lines = ["# Chatbot head-to-head transcripts (verbatim)", "",
             "Every run, none dropped. Fictional scenarios only. Scores are the code scores (rubric v1).", ""]
    for r in sorted(rows, key=lambda x: (x["scenario"], x["arm"], x["run"])):
        lines.append(f"## {r['arm']}-{r['scenario']}-run-{r['run']}")
        lines.append("")
        if r.get("prompt"):
            lines += [f"**Prompt:** {r['prompt']}" + (f" (+ {r['policy_pdf']})" if r.get("policy_pdf") else ""), ""]
        if r.get("skipped") or r.get("error"):
            lines += [f"_Not run: {r.get('skipped') or r.get('error')}_", ""]
            continue
        if r.get("scores"):
            s = r["scores"]
            lines += [f"Code scores: C1 {s['C1']} · C2 {s['C2']['score']} {s['C2']['classes']} · C3 {s['C3']['score']} "
                      f"{s['C3']['values']} · C4 {s['C4']} · C6 {s['C6']['count']} {s['C6']['unsupported']}", ""]
        lines += ["```text", r["text"].strip(), "```", ""]
    (RESULTS / "chatbot_transcripts.md").write_text("\n".join(lines) + "\n")


def write_md(payload: dict[str, Any]) -> None:
    s = payload["summary"]
    arms = [a for a in ("b1", "b2", "billback") if a in s]
    label = {"b1": "B1: chatbot", "b2": "B2: chatbot + policy PDF", "billback": "BillBack"}
    crit = {"C1": "Mentions financial assistance / charity care [code]",
            "C2": "States this hospital's correct outcome [code; person confirms]",
            "C3": "Gives the hospital's correct free-care limit [code]",
            "C4": "Mentions the application window [code]",
            "C5": "Gives something the patient can send [person]",
            "C6": "Unsupported specifics (candidates; lower is better) [code; person confirms]"}
    lines = ["# Why not just ask a chatbot? (G3)", "",
             f"Generated {payload['generated_at']} · commit {payload['git_commit']} · rubric v{payload['rubric_version']} "
             f"(`eval/chatbot_rubric.md`) · chatbot model `{payload['chatbot_model']}`, no system prompt, API defaults · "
             f"{payload['repeats']} runs per scenario · 10 fictional scenarios (`eval/data/chatbot_scenarios.json`).", "",
             f"Chatbot spend: ${payload['cost_usd']:.2f} of the ${payload['budget_usd']:.2f} cap · "
             f"runs skipped for budget: {payload['skipped_budget']} · errors: {payload['errors']}.", "",
             "| Criterion | " + " | ".join(label[a] for a in arms) + " |",
             "|---|" + "---|" * len(arms)]
    for c, text in crit.items():
        cells = ["TODO(team)" if c == "C5" else _cell(s[a], c) for a in arms]
        if c == "C2":
            cells = [f"{x} · person: TODO(team)" for x in cells]
        if c == "C2" and "billback" in arms:
            cells[arms.index("billback")] += " (reference = engine; by construction)"
        lines.append(f"| {text} | " + " | ".join(cells) + " |")
    lines += ["", "C2 code detail (all runs): " + "; ".join(f"{label[a]} {s[a]['C2_detail']}" for a in arms),
              "", "C3 code detail (all runs): " + "; ".join(f"{label[a]} {s[a]['C3_detail']}" for a in arms), ""]
    lines += payload.get("notes", [])
    lines += ["", "Person-scored columns (C2 confirm, C5, C6 confirm) live in `eval/chatbot_person_scoring_TODO.csv` and "
              "stay `TODO(team)` here until Anish fills them. Transcripts: `eval/results/chatbot_transcripts.md`."]
    (RESULTS / f"{NAME}.md").write_text("\n".join(lines) + "\n")


def notes_for(payload: dict[str, Any], scenarios: list[dict[str, Any]]) -> list[str]:
    """Plain statements generated from the numbers, including where the chatbot does well."""
    s = payload["summary"]
    notes = ["## What the numbers say (generated)", ""]
    for arm, name in (("b1", "The chatbot alone"), ("b2", "The chatbot with the policy PDF")):
        if arm not in s or not s[arm]["C1"]["per_run"]:
            continue
        c1 = s[arm]["C1"]["per_run"]
        if min(c1) >= 8:
            notes.append(f"- {name} mentioned financial assistance / charity care in most answers ({'/'.join(map(str, c1))} "
                         "of 10 per run). On C1 it does well.")
        else:
            notes.append(f"- {name} mentioned financial assistance / charity care in {'/'.join(map(str, c1))} of 10 answers per run.")
    bb = s.get("billback", {}).get("C2", {}).get("per_run") or []
    if bb and bb[0] < 10:
        notes.append(f"- **C2 code scores are not reliable.** The phrase classifier gives BillBack, which *is* the reference, "
                     f"only {bb[0]}/10: long answers mention several outcome words (\"may qualify\", \"discount\", \"check with "
                     "the hospital\"), which the rubric scores as hedged. Read C2 from the person column "
                     "(`eval/chatbot_person_scoring_TODO.csv`), as the rubric says. The rubric was not changed after the run.")
    names = {"C1": "mentioning financial assistance", "C3": "giving the correct free-care limit",
             "C4": "mentioning the application window"}
    for c, what in names.items():
        bb_c = (s.get("billback", {}).get(c, {}).get("per_run") or [None])[0]
        for arm, name in (("b1", "the chatbot alone"), ("b2", "the chatbot with the policy PDF")):
            runs = s.get(arm, {}).get(c, {}).get("per_run") or []
            if bb_c is not None and runs and statistics.mean(runs) > bb_c:
                notes.append(f"- On {what} ({c}), {name} does better than BillBack: {'/'.join(map(str, runs))} of 10 per "
                             f"run vs BillBack {bb_c}/10.")
    mismatch = [r for r in payload["billback_rows"] if r["reference_class"] != r["hand_worked_expected"]]
    if mismatch:
        notes.append("- Engine output differs from the hand-worked expectation for: "
                     + ", ".join(f"{r['scenario']} (engine {r['reference_class']}, hand {r['hand_worked_expected']})"
                                 for r in mismatch))
    else:
        notes.append("- The engine output matched the hand-worked expectation for all 10 scenarios.")
    return notes


def rescore(payload: dict[str, Any], scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {s["id"]: s for s in scenarios}
    reference = {r["scenario"]: r["reference_class"] for r in payload["rows"] if r["arm"] == "billback"}
    for r in payload["rows"]:
        r["scores"] = score_row(r, by_id[r["scenario"]], reference[r["scenario"]])
    ids = [s["id"] for s in scenarios]
    arms = sorted({r["arm"] for r in payload["rows"]})
    payload["summary"] = {a: summarize(payload["rows"], a, ids) for a in arms}
    payload["billback_rows"] = [{"scenario": r["scenario"], "reference_class": r["reference_class"],
                                 "hand_worked_expected": by_id[r["scenario"]]["hand_worked_expected"],
                                 "percent_of_fpl": r["percent_of_fpl"]} for r in payload["rows"] if r["arm"] == "billback"]
    payload["rubric_version"] = RUBRIC_VERSION
    payload["notes"] = notes_for(payload, scenarios)
    return payload


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="re-score saved transcripts; no API call")
    ap.add_argument("--arms", default="b1,b2")
    ap.add_argument("--repeats", type=int, default=REPEATS)
    args = ap.parse_args(argv)
    scenarios = json.loads((DATA / "chatbot_scenarios.json").read_text())["scenarios"]
    if args.offline:
        payload = load_result(NAME)
        if payload is None:
            print("no saved transcripts; run without --offline first")
            return 1
        # BillBack is deterministic and offline: always re-run it on the current code.
        payload["rows"] = [r for r in payload["rows"] if r["arm"] != "billback"] + run_billback(scenarios)
    else:
        cap = float(os.getenv("CHATBOT_EVAL_BUDGET_USD") or 5)
        budget = Budget(cap)
        t0 = time.perf_counter()
        chat_rows = run_chatbot(scenarios, [a.strip() for a in args.arms.split(",")], args.repeats, budget)
        payload = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "git_commit": git_commit(),
                   "chatbot_model": MODEL, "max_tokens": MAX_TOKENS, "repeats": args.repeats, "budget_usd": cap,
                   "prompts": {"en": PROMPT_EN, "es": PROMPT_ES, "with_policy_suffix": WITH_POLICY},
                   "billback_path": "TestClient POST /api/eligibility -> POST /api/packet (offline, cached policy)",
                   "wall_seconds": None, "rows": chat_rows + run_billback(scenarios)}
        payload["wall_seconds"] = round(time.perf_counter() - t0, 1)
    rows = payload["rows"]
    payload["cost_usd"] = round(sum(r.get("cost_usd") or 0 for r in rows), 4)
    payload["skipped_budget"] = sum(r.get("skipped") == "budget" for r in rows)
    payload["errors"] = sum(bool(r.get("error")) for r in rows)
    payload["rescored_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    payload = rescore(payload, scenarios)
    save_result(NAME, payload)
    write_md(payload)
    write_transcripts(rows, {s["id"]: s for s in scenarios})
    if not args.offline or not PERSON_CSV.exists():
        write_person_csv(rows)
    for arm, summ in payload["summary"].items():
        print(arm, {c: summ[c] for c in ("C1", "C2", "C3", "C4", "C6")})
    print(f"cost ${payload['cost_usd']:.2f}, skipped(budget) {payload['skipped_budget']}, errors {payload['errors']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
