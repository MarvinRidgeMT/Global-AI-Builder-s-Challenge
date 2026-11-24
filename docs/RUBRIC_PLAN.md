# Rubric plan: are we at 95?

The team's single source of truth for the Global AI Builder's Challenge scorecard. Judges score **only the demo video
(2–4 min) and the Devpost write-up**, one box at a time; a box that isn't shown scores 0. This file lists every box, what
proves it today, the gap, who owns the gap, and when the video shows it. Updated at the end of every day.

- Freeze: **Wed Nov 25, 11:59pm ET**. Docs polish Fri. Submit **Sat Nov 28 by 1:00pm ET**.
- Owners: **A** = Anish (AI/backend), **B** = data/rules engine, **C** = front end/video, **R** = this Claude Code session
  (rubric evidence), **W2** = the week-2 Claude Code session (merges, messy bills, nationwide coverage).
- Every number below comes from `eval/results/*.json` via `docs/RESULTS.md`. Anything a person must do is `TODO(team, X)`.

## Base branch (read first)

PR #1 and PR #2 are merged into `main` (Nov 24). Every rubric PR now targets `main` directly; no more stacking on
another PR's branch (stacking is how #4 and #5 ended up merged into PR #1's branch instead of `main`; #7 fixes that).

## Planned video timeline (proposal for C; 3:55 total)

| Time | Segment | Boxes it earns |
|---|---|---|
| 0:00–0:15 | Hook (problem + one verified fact) | V1 |
| 0:15–0:45 | Run 1: English, sample bill → likely free → packet | R2 ordinary, A2, D1 |
| 0:45–1:10 | Run 2: Spanish, other hospital + household → likely discounted + slider → ES packet | R2 ordinary #2, D3, Accessibility |
| 1:10–1:40 | Live mode, unseen hospital + split-screen review | R2 demanding, A2, A3 |
| 1:40–1:55 | Insurance mode | Health & Wellness, Multimodal |
| 1:55–2:10 | Messy bill (W2) | R2 demanding, Multimodal |
| 2:10–2:30 | Blurry → manual entry; `ai_down` → retry | R3 (both failures) |
| 2:30–2:50 | Easy-read + "not listed" + nationwide search | V3, D2, Accessibility, Community Impact |
| 2:50–3:05 | Benchmark card (AI vs OCR, policy regex) | A1 |
| 3:05–3:20 | Results slide | A3, R2 repeat, V2 |
| 3:20–3:35 | A4 script (fail → fix → pass) | A4 |
| 3:35–3:55 | Limits + "saved results (demo mode)" disclosure | R1, A3 limits |

## Scorecard

Points are the rubric's where the brief gives them. Status: ✅ shown and proven · 🟡 proven but not easy to show yet ·
🔴 gap · ⏳ waiting on a person.

| Box | Pts | Status | Evidence today | Gap | Owner | Video |
|---|---|---|---|---|---|---|
| **R1** honest demo | 6 | 🔴 | None. Cached bill reads and policies are used silently. | API `source: live\|cache` on every response; demo-mode badge (EN/ES) on every screen fed by a cache; `/states` shows it; VIDEO_SHOTS live vs cached per segment. | R | 3:35 + every cached shot |
| **R2** ordinary example 1 | 3 | ✅ | Sample bill EN → likely free → packet (README "How it works") | none | C records | 0:15 |
| **R2** ordinary example 2 | (in 3) | 🔴 | ES UI and ES packet exist; no one-take fixture with another hospital/household ending "Likely discounted" | "Try sample 2" fixture + Playwright e2e (PDF has account number + Spanish) | R | 0:45 |
| **R2** demanding example | 6 | 🟡 | Live mode on Mad River (CA), `eval/results/live_mode_check.json` | 2 more unseen hospitals (one an HTML page, a new region); split-screen review view; "hand-checked x/6" chip from CSV; Playwright unseen URL → packet | R; ⏳ A hand check | 1:10 |
| **R2** repeat/check | 4 | 🟡 | `repeat_runs.json`: 3/3 bills, 2/3 policies (decision values), 3/3 eligibility | Marshfield `income_basis` is **not read by the engine** (see below): report engine-used values separately; add unseen policies × 3 runs (< $1) | R | 3:05 |
| **R3** failure: blurry photo | 4 | 🟡 | `backend/bill_reader/quality.py`, `bill_12_very_blurry` flagged unreadable | "Try a blurry photo" sample through the real check; Playwright EN+ES | R | 2:10 |
| **R3** failure: AI down | 4 | 🟡 | `backend/llm_retry.py` + `ai_unavailable` code + tests | `?simulate=ai_down` (demo/dev only, `NEXT_PUBLIC_DEMO_TRIGGERS=1`) running the real retry path; Playwright EN+ES; RESULTS failure table | R | 2:20 |
| **A1** justified AI choice | 6 | 🟡 | Bills: AI 57/60 vs Tesseract 37/60, 0 vs 15 wrong values | Policy regex baseline vs AI reader (agreement until B's key lands); Gemini: no key on this machine → note stays; benchmark card image; finalize "Why" (⏳ A approves wording) | R; ⏳ A | 2:50 |
| **A2** AI reads, code decides, confirm < 0.8 | keep | 🟡 | Bill fields < 0.8: 6/60; 0 wrong values not sent to the patient | RESULTS row incl. messy bills (W2) and policy "needs checking"; prove 0 wrong values would pass without the confirm step; README architecture Mermaid | R | 1:10, 3:05 |
| **A3** accuracy + limits | 8 | ⏳ | Bills 57/60; households 9/10; policy fields **pending** | Faster `eval/verify/index.html` (Y/N keys, quote boxed on page image, progress, CSV export, verified_by); `run_all.py` fills person-verified accuracy + grounding precision + every miss when B's CSV lands; E2E-10 options for B; Limits section from real misses | R; ⏳ B verifies key, decides E2E-10 | 3:05, 3:35 |
| **A4** human-checked AI dev | 6 | 🟡 | `docs/AI_DEV_LOG.md` 12 entries (**hashes point at the frozen EvoHacks repo**, see below) | Fix hashes to this repo's commits; `scripts/a4_demo.sh` (pre-fix fails → post-fix passes, 15 s); ⏳ team's own story | R; ⏳ all | 3:20 |
| **V1** problem + evidence | keep | 🟡 | README/DEVPOST cite KFF $2.7B, Urban 26.6% (unverified links) | Recheck each fact in primary sources → `docs/research/week2-facts.md`; drop what can't be verified | R | 0:00 |
| **V2** supported advantage | 5 | ⏳ | BillBack: 9.7 s/new policy, ~0 s cached, 2.8 s/bill | ⏳ `eval/manual_timing.csv` (3 people × 3 policies); auto table; per-step timings for every flow; cost per bill/policy (policy $0.047–0.053 vs $0.05 target, stated honestly); cite Dollar For reading by hand (verify) | R; ⏳ team stopwatch | 3:05 |
| **V3** usable by intended users | 4 | 🟡 | Search, "not listed", manual entry | "All you need" line in UI + README (EN/ES); Playwright: "not listed" always ends with phone/how-to/Dollar For | R | 2:30 |
| **D1** | keep | ✅ | Shared StatusBanner, `/states` | none | — | throughout |
| **D2** consistent status pattern | 4 | 🟡 | StatusBanner (PR #1); PR #2 screens not audited | After PR #2 merges: audit insurance, navigator, follow-up kit, language previews; `/states` shows every variant + failure + completion EN/ES at desktop + 390px; axe 0; `docs/ACCESSIBILITY.md` | R; ⏳ C screen reader | 2:30 montage |
| **D3** | keep | ✅ | EN/ES, read-aloud, easy-read (PR #2) | keep axe at 0 | — | 0:45 |
| **D4** | keep | ✅ | 390px layout, reduced motion | keep | — | — |
| Award: Health & Wellness | — | 🔴 | insurance mode (PR #2), Medicaid referral (Ohio, verified scope) | paragraph + evidence + timestamp in DEVPOST | R | 1:40 |
| Award: Multimodal | — | 🟡 | photos + PDFs + EOBs + read-aloud; A1 benchmark on photos | paragraph | R | 1:55, 2:50 |
| Award: Community Impact | — | 🔴 | EvoHacks 1st place, nonprofit plan, navigator mode | paragraph; nationwide counts from W2 | R; W2 numbers | 2:30 |
| Award: Accessibility | — | 🟡 | axe (PR #2), easy-read, glossary, EN/ES, read-aloud | paragraph with counts from `docs/ACCESSIBILITY.md` | R | 0:45, 2:30 |

## Findings so far (Nov 23)

1. **`income_basis` is not used to decide anything.** `backend/eligibility.py::_map_threshold_type` is never called;
   every tier is built with `ThresholdType.FPL_PERCENTAGE`, and the dollar-table case reads `uses_income_table`, not
   `income_basis`. So the Marshfield 3/5 is an informational field. Plan: report "values the engine uses" separately
   (5/5 for all three policies from the saved run's own difference lists), keep `income_basis` in a separate
   "informational fields" column, and add a test that flipping `income_basis` never changes eligibility.
2. **The AI dev log cites commit hashes from the frozen EvoHacks repo.** This repo's PR #1 is a re-grouped copy, so
   `bb0e0a0` → `b00d172`, `d72382e` → `5daf9f5`, `960fd30` → `d7522f6`, `79bbf02` → `fc709a3`, `2c2aa87` → `0dd2c62`,
   `a2c4d0d` → `07e6e2d`, `368bbb8` → `e07d318`, `537cd5d` → `761e8ac`, `01fc4b1` → `988c4be`. A judge clicking an
   old hash here gets a 404. Fix in the A4 branch (and RESULTS' run metadata keeps the commit it ran on, which is fine).
3. `docs/DEVPOST.md` links the code to `MarvinRidgeMT/BillBack` (the frozen repo). Should be
   `MarvinRidgeMT/Global-AI-Builder-s-Challenge`. Fix in the docs branch.
4. There is no Playwright or axe on PR #1; it arrives with PR #2 (`frontend/playwright.config.ts`,
   `frontend/tests/accessibility.spec.ts`). Front-end rubric tests are written against that setup.
5. Policy read cost: $0.047 average across the 3 repeat-run policies (Marshfield alone $0.053), against a $0.05 target.
   RESULTS will say so as it is.

## E2E-10: two options for B (B decides; the engine isn't edited here)

E2E-10 is a Texas household at Fort HealthCare (Wisconsin), whose policy limits assistance to its service area. Engine:
`cannot_determine` (residency unresolved). Hand answer: `probably_not_eligible`.

| | Option 1: change the engine | Option 2: change the expectation |
|---|---|---|
| What | When residency is stated, required, verified and the household's state differs from the hospital's, return `probably_not_eligible` with the residency quote as the reason. | Keep the engine. A service-area rule can't be checked from a state alone (a TX resident may live near the WI line, or the hospital may treat emergencies), so `cannot_determine` is the right answer and the expectation becomes `cannot_determine`. |
| Test | `test_out_of_state_household_with_stated_residency_is_probably_not_eligible` (rules engine) | `test_e2e10_out_of_state_is_cannot_determine` (households eval) |
| Risk | A wrong "not eligible" tells a patient not to apply (the worse error). | None for patients; the households score becomes 10/10 by changing the key, so RESULTS must say the expectation was changed and why. |
| Recommendation (for B to accept or not) | — | Option 2 is the safer product answer, but only if B agrees the hand answer was wrong. |

**What the code does today (checked Nov 24):** the household's state is already passed as its residency state
(`backend/eligibility.py::build_household_facts`, `residency_state or state`). Fort's residency rule is stated and
verified (confidence 0.85), so the adapter builds a residency condition with the hospital's state (WI). For a TX
household, B's engine returns `NEEDS_MORE_INFORMATION` (shown as "we can't tell"); for a WI household the same call is
`likely_free`. So option 1 is a change in `billback/eligibility.py` (how a *failed* required condition is reported),
not in the adapter.

Test for option 1 (B adds it next to the engine tests if B picks this):

```python
def test_out_of_state_household_with_stated_residency_is_probably_not_eligible():
    resp = client.post("/api/eligibility", json={"hospital_slug": "fort-healthcare-inc", "household_size": 2,
                                                 "annual_income": 30000, "state": "TX"})
    assert resp.json()["data"]["status"] == "probably_not_eligible"
```

Test for option 2 (the expectation changes; the engine stays):

```python
def test_e2e10_out_of_state_is_cannot_determine():
    hh = {h["id"]: h for h in json.loads((REPO / "eval/data/households.json").read_text())["households"]}
    assert hh["E2E-10"]["expected_status"] == "cannot_determine"  # changed by B, with the reason in "worked"
    resp = client.post("/api/eligibility", json={"hospital_slug": "fort-healthcare-inc", "household_size": 2,
                                                 "annual_income": 30000, "state": "TX"})
    assert resp.json()["data"]["status"] == "cannot_determine"
```

## Engine property 6: a flagged free-care limit still decides "likely free" (for B; from the engineering session)

Found by `backend/tests/test_engine_properties.py` (Hypothesis, 2,236 cases, 6 of 7 properties hold; saved in
`eval/results/engine_properties.json`). The engine is **not** edited; B decides.

- **What fails:** when the reader flags `free_care` (confidence < 0.8, quote not found in the PDF, or `status: unclear`),
  `backend/eligibility.py::policy_rules_to_hospital_policy` still builds the free tier from `free_care.fpl_max_percent`
  with no condition, so the engine returns `likely_free`. Residency and asset rules get an `unresolved_*` condition when
  flagged; the income limits don't. The answer does carry "Please double-check with the hospital: the free-care income
  limit" (a separate property checks that it always does), so it is not silent, but the status itself is confident.
- **Minimal example (Hypothesis shrank it):** 1 person in AL, income $0; policy free care ≤ 110% FPL with
  `free_care.evidence.status = "unclear"`, everything else clean → `likely_free`.
- **Real cached cases:** Mercy (free care ≤ 200%, confidence 0.5, quote not found), Novant (0.6), Baptist Memorial (0.7):
  a 2-person household at $1,000 gets `likely_free` on each.
- **Options for B:** (1) flagged income limit → add an `unresolved_income_limit` condition so the result is
  `cannot_determine` with the field named (mirrors residency/asset); (2) keep `likely_free` but return a separate
  `needs_checking: ["free_care"]` the UI shows next to the status; (3) accept as is and say so in Limits.
  Test that flips when fixed: `test_a_flagged_free_care_limit_never_gives_likely_free_by_itself` (xfail, strict).

## Requests to week-2 session

- When you merge PR #1 and PR #2, please keep PR #2's `frontend/playwright.config.ts` and `@axe-core/playwright`; the
  rubric front-end tests (`frontend/tests/rubric-*.spec.ts`) use them.
- Messy-bill results: please write them to `eval/results/messy_bills.json` with the same per-field `confidence` shape as
  `bench_bill_reader.json`, so the A2 "asked to confirm" row can include them. Needed by Wed.
- Nationwide counts (hospitals searchable, policies cached, Schedule H estimates): please put them in one results file
  (e.g. `eval/results/coverage.json`) so DEVPOST's Community Impact paragraph can quote them.
- Every API response that serves a cached bill read or a cached policy will carry `source: "live" | "cache"` (R1). If
  your new endpoints serve cached data, please add the same field; the badge reads it.

## TODO(team)

| Who | What | Where | Box |
|---|---|---|---|
| B | Verify the 102 policy answer-key rows (fast page: Y/N keys) | `eval/verify/index.html` → `eval/verify/answer_key.csv` | A3, A1 |
| B | Re-check the 10 household expectations; put your name in `checked_by` | `eval/data/households.json` | A3 |
| B | Decide E2E-10 (option 1 or 2 above) | this file | A3 |
| B, A, C | Stopwatch: 3 people × 3 policies, minutes to find the 6 fields | `eval/manual_timing.csv` | V2 |
| A | Hand-check the live-mode rules for the 3 unseen hospitals | `eval/results/live_mode_check.csv` `hand_check` column | R2 demanding |
| A | Approve the "Why Claude Sonnet 5.5" wording | `docs/RESULTS.md` §1 | A1 |
| all | The team's own AI-assisted story from the EvoHacks weekend | `docs/AI_DEV_LOG.md` | A4 |
| C | Screen-reader pass (VoiceOver/TalkBack) on the new screens | — | D2 |
| C | Capture `/states` montage and record the shots in `docs/VIDEO_SHOTS.md` | — | D2, all |
| Anish | Flip repo public, deploy, submit | — | checklist |

## At risk for the Wed freeze

- A3 (8 pts) and A1's policy comparison depend on B verifying the key. Without it we show "pending" honestly and keep
  the bill numbers; that likely costs points on "accuracy measured".
- V2 (5 pts) needs the stopwatch rows; without them the person-vs-BillBack row says "pending".
- Front-end items (R1 badge, R2 sample 2, R3 triggers, split screen, D2 audit) wait on the PR #1 + #2 merge.

## Daily log

### Mon Nov 23
- Read the repo, PR #1, PR #2. Wrote this plan. Findings 1–5 above.

### Tue Nov 24, 1am

**PR merge order:** #7 (lands #4 + #5, which merged into PR #1's branch after #1 merged, so they weren't on `main`)
→ #6 → #8 → #16 (docs, this file). #9, #10, #11 are independent and based on `main`. #2 merged at ~1am; front-end
rubric work starts now.

| Box | Pts | Status now | Evidence (PR) |
|---|---|---|---|
| R1 honest demo | 6 | 🟡 backend done | `source: live\|cache` + `cached` on every AI-backed response (#9). Badge UI next. |
| R2 ordinary #2 | 3 | 🔴 | sample-2 button + Playwright e2e next |
| R2 demanding | 6 | 🟡 | 3 unseen hospitals incl. 2 web pages (VT, OR) + 1 recorded failure (MT, JS-only page); fixed live mode picking the application form over the policy (#8). Split screen + chip next. ⏳ A hand check. |
| R2 repeat | 4 | ✅ | `income_basis` proven unused (test on 22 policies); 30/30 runs, eligibility 15/15; unseen hospitals 6/9, eligibility 9/9 (#7, #8) |
| R3 failures | 8 | 🟡 backend done | `?simulate=ai_down` (DEMO_TRIGGERS=1) through the real retry path (#10). Buttons + Playwright next. |
| A1 AI choice | 6 | 🟡 | policy regex baseline: agree 24/38, accuracy pending B; benchmark card `docs/img/benchmark.png` (#6). Gemini: no key. ⏳ A approves "why" wording. |
| A2 | keep | ✅ | RESULTS §6: 0 of 3 wrong bill fields got past the confirm step (#6); architecture Mermaid in README (#16) |
| A3 | 8 | ⏳ B | verify page: keys, quote boxed on the page, progress (#11); `run_all` fills accuracy, precision and baseline scores when B's CSV lands; Limits from real misses (#16) |
| A4 | 6 | ✅ | dev log hashes fixed, entries 13–14; `scripts/a4_demo.sh` (#7). ⏳ team story |
| V1 | keep | ✅ | 6 facts checked in primary sources; 4 reworded (`docs/research/week2-facts.md`, #16) |
| V2 | 5 | ⏳ team | stopwatch rows still TODO; per-step timings exist |
| V3 | 4 | 🟡 | README "What a patient needs" ✅; UI line + Playwright "not listed" next |
| D2 | 4 | 🔴 | audit of PR #2's screens next (now merged) |
| Docs | — | ✅ draft | DEVPOST (category paragraphs, AI disclosure, dated changes), VIDEO_SHOTS (3:55 shot list), SUBMIT_CHECKLIST, `scripts/check_numbers.py` (#16) |

Findings: live mode on hospital *web pages* had never been tested and failed on both first tries (one bug, fixed; one
real limit, a JavaScript-only page, kept as a recorded failure). The A4 demo script printed FAIL on an import error
until it required a real test failure (dev log entry 13). The verify page let a shortcut key type itself into the name
box (fixed). The pitch's KFF figure is mostly 2017 data, not "2019"; the Dollar For figures were out of date.

At risk for Wed: the front-end items (R1 badge, R2 sample 2 + split screen, R3 buttons, V3 line, D2 audit, axe) are
now unblocked but not started. A3 and V2 still need people (B's key, stopwatch rows).
