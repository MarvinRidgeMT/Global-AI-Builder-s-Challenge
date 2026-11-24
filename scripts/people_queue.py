"""The people queue: every task only a person can do, how long it takes, and whether it's done (read from the files).

    python scripts/people_queue.py           # writes docs/PEOPLE_QUEUE.md and prints the open tasks
    python scripts/people_queue.py --check   # exit 1 if docs/PEOPLE_QUEUE.md is out of date

Progress is read from the CSVs and docs the tasks fill in; nothing here fills in an answer. Minutes are estimates
(the basis is printed next to each). A TODO(team…)/TODO(A|B|C) line in the repo that no task below covers is listed at
the bottom, so a new one can't slip through. Rerun-safe: the output depends only on the repo's files.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "PEOPLE_QUEUE.md"
TODO_RE = re.compile(r"TODO\((?:team|A|B|C)\b[^)]*\)")
# Generated or vendored text: a TODO there is a copy of one that lives in a source file.
SKIP_PREFIXES = ("data/", "eval/results/", "frontend/package-lock.json", "docs/PEOPLE_QUEUE.md", "docs/RESULTS.md",
                 "docs/CODEX_", "docs/UPGRADE_PLAN.md", "docs/superpowers/", "NOTES_FOR_TEAM.md", "SUBMIT_CHECKLIST.md",
                 "PERSON_B_HANDOFF.md", "scripts/people_queue.py",
                 # plans only describe tasks; each real one is a task below
                 "docs/RUBRIC_PLAN.md", "docs/SECURITY_PLAN.md", "docs/COVERAGE_PROOF_PLAN.md", "docs/ENGINEERING_PLAN.md")
START = ".venv/bin/python -m eval.verify_serve"
REVIEW = "`.venv/bin/python scripts/review_serve.py` →"


@dataclass(frozen=True)
class Progress:
    done: int
    total: int
    note: str = ""

    @property
    def finished(self) -> bool:
        return self.total > 0 and self.done >= self.total

    def text(self) -> str:
        if self.total == 0:
            return "not started" + (f" ({self.note})" if self.note else "")
        mark = "✅ done" if self.finished else f"{self.done}/{self.total}"
        return mark + (f" ({self.note})" if self.note else "")


@dataclass(frozen=True)
class Task:
    rank: int  # 1 = most points at stake
    who: str
    what: str
    why: str  # rubric box, points, and what stays "pending" without it
    how: str  # the exact command or link
    minutes: str  # estimate + basis
    files: tuple[str, ...]  # files whose TODO lines this task covers
    progress: Callable[[], Progress]


def _rows(rel: str) -> list[dict[str, str]]:
    path = REPO / rel
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _filled(value: Optional[str]) -> bool:
    return bool(value and value.strip() and not value.strip().startswith("TODO"))


def csv_progress(rel: str, *cols: str, missing_note: str = "") -> Callable[[], Progress]:
    def read() -> Progress:
        rows = _rows(rel)
        if not rows:
            return Progress(0, 0, missing_note or f"{rel} not on this branch")
        return Progress(sum(all(_filled(r.get(c)) for c in cols) for r in rows), len(rows))
    return read


def timing_progress() -> Progress:
    rows = _rows("eval/manual_timing.csv")
    done = sum(bool(re.fullmatch(r"\s*\d+(\.\d+)?\s*", r.get("minutes_to_find_6_fields") or "")) and _filled(r.get("reader"))
               for r in rows)
    return Progress(done, 9, "target: 3 people × 3 policies")


def households_progress() -> Progress:
    path = REPO / "eval" / "data" / "households.json"
    checked = json.loads(path.read_text()).get("checked_by", "") if path.exists() else ""
    return Progress(int(_filled(checked)), 1, "`checked_by` in eval/data/households.json")


def todo_count_progress(rel: str, needle: str = "TODO(team") -> Callable[[], Progress]:
    def read() -> Progress:
        path = REPO / rel
        left = path.read_text(encoding="utf-8").count(needle) if path.exists() else 0
        return Progress(0 if left else 1, 1, f"{left} TODO left in {rel}" if left else "")
    return read


def text_absent(rel: str, needle: str, note: str) -> Callable[[], Progress]:
    def read() -> Progress:
        path = REPO / rel
        present = path.exists() and needle in path.read_text(encoding="utf-8")
        return Progress(0 if present else 1, 1, note if present else "")
    return read


def not_tracked(note: str) -> Callable[[], Progress]:
    return lambda: Progress(0, 0, note)


TASKS: tuple[Task, ...] = (
    Task(1, "B", "Verify the policy answer key: Y/N per field against the hospital's PDF",
         "A3 accuracy (8 pts) + A1: 'Policy fields correct (of 120)' stays **pending**",
         f"`{START}` → http://127.0.0.1:8765/eval/verify/ → type your name → Y/N keys → Export CSV over "
         "`eval/verify/answer_key.csv` → `python eval/run_all.py --offline`",
         "≈ 26–34 min (102 fields × 15–20 s: the pack's own estimates; the page loads and boxes the quote in ~0.2 s on `main` 4ba42ff; not yet timed by a person)",
         ("eval/verify/answer_key.csv", "eval/verify/README.md", "eval/data/policies/README.md"),
         csv_progress("eval/verify/answer_key.csv", "is_correct", "verified_by")),
    Task(2, "B, A, C", "Stopwatch: minutes to find the 6 policy fields by hand (3 people × 3 policies)",
         "V2 supported advantage (5 pts): 'A person vs. BillBack: By hand' stays **pending**",
         f"{REVIEW} http://127.0.0.1:8766/timer (pick a PDF, Start, find the 6 fields, Stop, Save → `eval/manual_timing.csv`)",
         "≈ 10 min a person per policy (unknown until timed; that's the measurement)",
         ("eval/manual_timing.csv", "README.md"), timing_progress),
    Task(3, "B", "Re-check the 10 household expectations; decide E2E-10",
         "A3 (8 pts): 'Households correct end to end 9/10' rests on AI-worked expectations",
         "Read each `worked` line in `eval/data/households.json`, fix any that's wrong, put your name in `checked_by`; "
         "E2E-10 options in `docs/RUBRIC_PLAN.md`",
         "≈ 15 min (10 rows of arithmetic)",
         ("eval/data/households.json",), households_progress),
    Task(4, "Anish", "Person-score the chatbot head-to-head (G3)",
         "Pitch + A3: no G3 number may be shown or said until a person scores it",
         f"{REVIEW} http://127.0.0.1:8766/review/chatbot (transcript + criterion, Y/N; C6 is a count) → "
         "`eval/chatbot_person_scoring_TODO.csv` (lands with PR #39)",
         "≈ 30 min (rows × ~10 s; most are one-line excerpts)",
         ("eval/chatbot_person_scoring_TODO.csv",),
         csv_progress("eval/chatbot_person_scoring_TODO.csv", "person_score", "person_initials",
                      missing_note="lands with PR #39")),
    Task(5, "A", "Hand-check the live-mode reads of the unseen hospitals",
         "R2 'demanding' demo: the live-mode accuracy claim is unchecked",
         f"{REVIEW} http://127.0.0.1:8766/review/live-mode → `eval/results/live_mode_check.csv`",
         "≈ 10 min (16 fields × ~30 s)",
         ("eval/results/live_mode_check.csv", "eval/live_mode_check.py"),
         csv_progress("eval/results/live_mode_check.csv", "reader_right", "checked_by")),
    Task(6, "A, B", "Spot-check 30 IRS ↔ CMS hospital links",
         "Coverage claim (G1): '2,105 CMS hospitals linked' has no person check",
         f"{REVIEW} http://127.0.0.1:8766/review/irs-links (CMS and IRS name/address side by side) → "
         "`eval/irs_link_spotcheck_TODO.csv`",
         "≈ 10 min (30 rows × ~20 s)",
         ("eval/irs_link_spotcheck_TODO.csv", "eval/irs_link_check.py"),
         csv_progress("eval/irs_link_spotcheck_TODO.csv", "correct_Y_N", "checked_by")),
    Task(7, "B", "Spot-check 20 bulk-read policies",
         "Coverage claim (G2): bulk-read limits are unchecked by a person",
         f"{REVIEW} http://127.0.0.1:8766/review/bulk (quote + number, link to the PDF) → `eval/bulk_spotcheck_TODO.csv`",
         "≈ 20 min (20 policies × ~1 min)",
         ("eval/bulk_spotcheck_TODO.csv", "eval/bulk_policy_read.py"),
         csv_progress("eval/bulk_spotcheck_TODO.csv", "correct_Y_N", "checked_by")),
    Task(8, "B", "Older 6-policy key (36 fields), if the 102-row key doesn't replace it",
         "A3 cross-check only (the 102-row key above is the one RESULTS uses)",
         "`eval/answer_key_real_TODO.csv`: `correct_value`, `is_correct`; or say in SESSIONS.md it's superseded",
         "≈ 10 min, or 0 if superseded",
         ("eval/answer_key_real_TODO.csv", "eval/answer_key_real.py"),
         csv_progress("eval/answer_key_real_TODO.csv", "is_correct")),
    Task(9, "C", "Screen-reader pass (VoiceOver/Safari + NVDA/Chrome) on the new screens",
         "D2 consistent status pattern (4 pts) + accessibility award",
         "Follow the sample-bill flow with the screen reader on; note problems in `docs/ACCESSIBILITY.md`",
         "≈ 30 min",
         ("docs/ACCESSIBILITY.md",), todo_count_progress("docs/ACCESSIBILITY.md", "TODO(team C)")),
    Task(10, "A", "Approve the 'Why Claude Sonnet 5.5' wording",
         "A1 AI choice (6 pts)", "Read `docs/RESULTS.md` §1 'Why Claude Sonnet 5.5'; edit the text in the eval code "
         "that writes it, rerun `python eval/run_all.py --offline`",
         "≈ 5 min", ("eval/run_all.py",),
         text_absent("docs/RESULTS.md", "finalize the wording", "still marked TODO in RESULTS §1")),
    Task(11, "all", "The team's own build-weekend story", "A4 AI-assisted development",
         "`docs/AI_DEV_LOG.md` 'your entry' block + the DEVPOST story line",
         "≈ 10 min a person", ("docs/AI_DEV_LOG.md",), todo_count_progress("docs/AI_DEV_LOG.md")),
    Task(12, "A", "Security follow-ups after the deploy",
         "Trust page / SECURITY.md: header grade, private vulnerability reporting, Anthropic spend limit, client-IP check",
         "SECURITY.md lines marked `TODO(team, A)`; the client-IP check is in `docs/DEPLOY.md` (#48)",
         "≈ 15 min", ("SECURITY.md", "docs/THREAT_MODEL.md", "docs/SESSIONS.md"), todo_count_progress("SECURITY.md", "TODO(team, A)")),
    Task(13, "Anish", "Devpost: demo + video URLs, team sentences, roster, contact forms, categories, repo public",
         "Submission itself", "`docs/DEVPOST.md` TODO lines; `docs/SUBMIT_CHECKLIST.md`",
         "≈ 30 min on Fri/Sat", ("docs/DEVPOST.md", "docs/SUBMIT_CHECKLIST.md"),
         todo_count_progress("docs/DEVPOST.md")),
    Task(14, "A", "Contact address for the research bot's User-Agent", "Polite crawling (IRS + bulk policy downloads)",
         "Give session 7 an address to put in `scripts/irs/harvest.py` and `scripts/bulk/read_policies.py` "
         "(never invented)", "≈ 1 min", ("scripts/irs/harvest.py", "scripts/bulk/read_policies.py", "eval/citations_check.py"),
         todo_count_progress("scripts/irs/harvest.py", "TODO(A)")),
    Task(15, "A", "Confirm the Schedule H element names against the IRS XSD (needs IRS e-Services access)",
         "Coverage claim (G1): the parser's field names are checked against real returns, not the official schema",
         "Compare `elements_used` in `data/irs/schedule_h_facilities.meta.json` with `IRS990ScheduleH.xsd` "
         "(2024v5.x / 2025v4.x); then remove the TODO in `scripts/irs/parse_schedule_h.py`",
         "≈ 20 min if you have e-Services access", ("scripts/irs/parse_schedule_h.py",),
         todo_count_progress("scripts/irs/parse_schedule_h.py", "TODO(A)")),
    Task(16, "A or rubric-gaps", "Source the home page's \"$2.7B billed to patients\" line, or cut it",
         "Every user-facing claim needs a source that was opened (rule 3)",
         "`docs/research/week2-facts.md` line marked TODO(team); the text is `hero.side_right_1` in `frontend/messages/en.json`",
         "≈ 10 min", ("docs/research/week2-facts.md",), todo_count_progress("docs/research/week2-facts.md")),
    Task(17, "C", "Record the video shots (Fri)", "Every rubric box shown in the video",
         "`docs/VIDEO_SHOTS.md`; setup per shot in `docs/VIDEO_SETUP.md` (session 7, R5)", "≈ 2 h",
         ("docs/VIDEO_SHOTS.md",), not_tracked("Friday")),
)


def todo_lines() -> list[tuple[str, int, str]]:
    out = subprocess.run(["git", "grep", "-nI", "-E", r"TODO\((team|A|B|C)([,) ][^)]*)?\)"], cwd=REPO,
                         capture_output=True, text=True).stdout
    found = []
    for line in out.splitlines():
        path, lineno, text = line.split(":", 2)
        if path.startswith(SKIP_PREFIXES):
            continue
        found.append((path, int(lineno), text.strip()))
    return found


def render() -> str:
    tasks = sorted(TASKS, key=lambda t: t.rank)
    status = {t.rank: t.progress() for t in tasks}
    open_tasks = [t for t in tasks if not status[t.rank].finished]
    covered = {f for t in tasks for f in t.files}
    loose = [(p, n, txt) for p, n, txt in todo_lines() if p not in covered]
    lines = [
        "# People queue",
        "",
        "Generated by `python scripts/people_queue.py` (session 7). Don't edit by hand; rerun it after filling a file in.",
        "Sorted by points at stake. Nobody but a person fills these in: no AI pre-fills an answer.",
        "",
        f"**Start the biggest one (B, the policy answer key):** `{START}` then open http://127.0.0.1:8765/eval/verify/",
        "",
        "**Every other spot check and the stopwatch:** `.venv/bin/python scripts/review_serve.py` then open "
        "http://127.0.0.1:8766/ (one row at a time, Y/N keys, saves straight into the CSV, nothing pre-filled).",
        "",
        f"**Open: {len(open_tasks)} of {len(tasks)} tasks.**",
        "",
        "| # | Who | Task | Why it matters | Do it | Minutes | Done |",
        "|---|---|---|---|---|---|---|",
    ]
    for t in tasks:
        lines.append(f"| {t.rank} | {t.who} | {t.what} | {t.why} | {t.how} | {t.minutes} | {status[t.rank].text()} |")
    lines += ["", "After filling anything in: `python eval/run_all.py --offline && python scripts/check_numbers.py`, "
              "then tell session 7 (it opens the refreshed-results PR with rubric-gaps).", ""]
    lines += [f"## Other TODO lines in the repo ({len(loose)})", "",
              "Not covered by a task above (source files only; generated copies are skipped).", ""]
    lines += [f"- `{p}:{n}`: {TODO_RE.search(txt).group(0) if TODO_RE.search(txt) else 'TODO'} "
              f"{txt[:140].replace('|', '/')}" for p, n, txt in loose] or ["- none"]
    return "\n".join(lines) + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if docs/PEOPLE_QUEUE.md is stale")
    args = ap.parse_args(argv)
    text = render()
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        print("docs/PEOPLE_QUEUE.md is current" if current == text else "docs/PEOPLE_QUEUE.md is stale: rerun the script")
        return 0 if current == text else 1
    OUT.write_text(text, encoding="utf-8")
    for t in sorted(TASKS, key=lambda t: t.rank):
        p = t.progress()
        if not p.finished:
            print(f"{t.rank:>2}. [{t.who}] {t.what}: {p.text()} · {t.minutes}")
    print(f"wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
