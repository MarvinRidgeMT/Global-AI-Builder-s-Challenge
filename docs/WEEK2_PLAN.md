# Week 2 plan: judges' feedback + remaining rubric gaps (Nov 24–28, 2026)

Written 2026-11-23 (evening ET) after reading the repo, before new code. Every item from the week-2 brief maps to files, tests
and the rubric box it earns. Deviations from the brief are listed below (the repo wins). One `TODO(team)` table is at the end.

**Freeze: Wed Nov 25, 11:59 pm ET.** Thu = fixes and eval reruns only. Fri = docs polish. Submit Sat by 1:00 pm ET.

EvoHacks II judges asked for (1) clearer edge-case handling for messy bills and (2) policy coverage for more regional and
non-profit hospital systems nationwide. Section 2 answers (1); section 3 answers (2).

## Status, Nov 24 (early morning ET)

- **Scope change from Anish (Nov 24):** PRs #1, #3, #4, #5 are merged and Codex is rebasing #2 itself, so this session
  skips section 1 (integration) and section 4 (the rubric-gaps session owns it) and does sections 2 and 3.
- **Heads-up:** #4 and #5 were merged into the PR #1 branch *after* #1 had merged into `main`, so their commits
  (`489c7c1`, `e956d36`) are not on `main`. A PR from `claude/billback-code-prompt-7afec5` into `main` would bring them over.
- **Section 2 done** (this PR): messy documents **16/16 handled (15 cases), 59/60 fields**, run at `e88ee1c`.
  The `document` block raised the bill reader's cost from $0.0098 to **$0.0187 per bill** and 2.8 s to 4.1 s
  (A1 re-run on the shipped prompt: still 57/60, 0 wrong values). Still under the $0.05 / 60 s targets.
- The bill rows of the repeat-run check (3/3) were measured with the previous prompt; re-run `eval/repeat_runs.py`
  (section 4 session).
- An independent review of the branch found no critical issues; its three findings about rule 1 are fixed
  (overriding a holding screen now makes the patient check every field; collections letters confirm amount and date;
  a text PDF is never split if a page would be dropped).
- Not verified yet: the axe scan of the new "what we found" screens (Codex's Playwright/axe suite is not on `main`;
  run it after #2 lands).

## Where things stood (Nov 23, from `docs/RESULTS.md`)

| Rubric | Status |
|---|---|
| A1 bill benchmark | done: AI 57/60 vs Tesseract 37/60; 0 vs 15 wrong values |
| A3 policy fields correct out of 120 | **pending**: needs B's person-verified key |
| R2 repeat runs | bills 3/3, eligibility 3/3, Marshfield decision values 3/5 (`income_basis`) |
| R2 demanding example | 1 unseen hospital (Mad River, CA), not hand-checked |
| R3 failures | blurry photo + API failure done |
| D2 coherent states | `StatusBanner` + `/states` done |
| V2 timing | needs a person with a stopwatch |
| V3 usable | hospital search + "not listed" done (22 cached hospitals only) |
| Households | 9/10 (E2E-10 for B) |

## Deviations from the brief (the repo wins)

| Brief says | What we do instead, and why |
|---|---|
| Rebase PR #1 "2 small commits" | `main` is a merge of the EvoHacks history with GitHub's one-line `README.md` commit; the merge kept our README, so the rebase replayed all 17 commits with no conflicts and **the file tree is byte-identical** to the pre-rebase branch. Commit hashes changed, so hashes quoted in `docs/AI_DEV_LOG.md` and in `eval/results/*.json` (`commit` field) point at pre-rebase commits. They stay reachable (PR #1 timeline and the frozen `evohacks` repo); the old → new map is in the appendix. Results files keep the hash they were run at; nothing is rewritten. |
| Messy test set: 15 documents | **16 documents for 15 cases**: case 15 asks for both a utility bill and an insurance EOB, which need different behaviors, so each is its own document. RESULTS reports `x/16 documents (15 cases)`. |
| Orientation: "try 0/90/180/270 if text confidence is low" | The rotation check runs on every photo before the model call (≈50 ms in plain code, no second model call): projection profiles decide sideways vs upright, an ascender/descender asymmetry test decides 0 vs 180. It only rotates on a clear margin, and it is tested to leave all 12 existing bills untouched. Cheaper than reading, failing, rotating and reading again. |
| Multi-page "1–4 images or a multi-page PDF" | Photos: 1–4 images, each read separately (parallel), merged in plain code with page provenance. PDFs: text PDFs are split per page and merged the same way; a **scanned** multi-page PDF is sent as one PDF and the model reports a page number per field. (Rendering PDF pages to images needs Poppler, which the Vercel function doesn't have.) |
| `doc_type` etc. added to "the bill reader's JSON schema" | The five-field contract (`hospital_name … account_number`) is unchanged so the A1 benchmark, the front end and the packet keep working. The new facts live in a separate `document` block of the same model call (one call, no extra cost per page). |
| "Correct = triage behavior matches **and** no wrong value went through unconfirmed" | Same rule, made exact in `eval/bench_messy_bills.py`: a value counts as "went through unconfirmed" when it differs from the truth file and is neither in `fields_to_confirm` nor held back by the triage action (e.g. `add_page`, `pick_account`, `not_medical` stop the flow before any value is used). |
| Insurance EOB → "insurance mode (Codex F1)" | Codex's insurance mode starts only when an EOB is attached next to a bill (`UploadStep` second picker → `Flow.startReading(file, eobFile)` → `POST /api/eob/read`); nothing classifies an upload. After integration, an upload that triage calls `insurance_eob` is re-sent to `/api/eob/read` and the patient is asked for the hospital bill too (insurance mode needs both). Until then triage returns `insurance_eob`, says what it is, and offers manual entry. |
| Collections letter → "the follow-up kit's collections-pause request" | That is Codex's `eca_pause_request` letter (`backend/follow_up.py`, `POST /api/follow-up/letter`). The "what we found" step links to it after integration. |

## 1. Integrate both PRs (Tue morning)

| Step | Files | Check | Status |
|---|---|---|---|
| 1.1 Rebase PR #1 onto `origin/main`, run every check, push | branch `claude/billback-code-prompt-7afec5` | pytest 415 passed / 5 skipped; `run_all.py --offline` reproduces 57/60 vs 37/60 and 9/10; `tsc` clean; `next build` OK | **done Nov 23**, pushed `f4004a7`. Anish merges. |
| 1.2 After #1 merges **and Anish confirms Codex is done**: `integrate/codex-expansion` from `origin/codex/expansion`, rebase onto new `main`, resolve the 13 shared files keeping both behaviors | `backend/app.py`, `globals.css`, `Flow.tsx`, `QuestionsStep.tsx`, `ReadingStep.tsx`, `ResultStep.tsx`, `UploadStep.tsx`, `lib/api.ts`, `lib/i18n.ts`, `lib/mock.ts`, `lib/types.ts`, `en.json`, `es.json` | all checks + Playwright/axe (0 violations) + `run_all.py --offline` | waiting on Anish |
| 1.3 Codex's new error/warning/success messages → `StatusBanner` (today they are raw `p.error-text` / `p.status-line` / `p.banner` in `InsuranceStep`, `InsuranceReview`, `FollowUpKit`, `NavigatorPanel`, `UploadStep`); no dropped strings | Codex components | **restore the build-time check** that `es.json` has every `en.json` key (Codex's `lib/i18n.ts` made every locale `Partial`, so a missing Spanish key now only fails `npm run test:i18n`); keep Codex's vi / zh-CN / tl previews as `Partial` with English fallback and the "AI-translated" notice | with 1.2 |
| 1.4 Deploy steps for Anish (new Vercel project or re-link; env vars) | `docs/DEPLOY.md` | Anish deploys; then smoke test the URL (EN/ES, curated hospital → result → packet, live mode) | write Tue, smoke test after he deploys |

Week-2 work branches from the rebased PR #1 (`claude/code-week2-prompt-27737d`), so it merges cleanly after #1.
Backend and eval work for section 2 goes first because it does not touch the 13 shared files; the new front-end step is
built as its own component and wired into `Flow.tsx` / `UploadStep.tsx` after 1.2 lands, so there is one conflict pass, not two.

## 2. Messy bills (judges' feedback; R3, D2) — Tue

Goal: BillBack never guesses silently on a messy document. It reads, asks the patient to confirm, asks for another photo or
page, or switches to manual entry with everything already read kept, and says what it found in plain words.

### 2a. Test set — `eval/data/messy/make_messy.py`

Pillow + ReportLab, reusing the look of `sample_bills/make_sample_bills.py` (same fonts, "SAMPLE … FICTIONAL" footer). Patients,
account numbers and street addresses are made up; hospital names are hospitals we have cached policies for, as in C's set, so
matching works. The generator writes each document and `<name>.truth.json` at generation time:
`{file(s), case, pages: {field: page}, fields: {hospital_name, hospital_address, amount_due, service_date, account_number},
doc_type, expected: {actions: [...], must_confirm: [...], must_not_use: {...}, rotation?, accounts?, original_hospital?}}`.
Truth is never edited to match model output.

| # | Document | `doc_type` | Expected triage action(s) | Extra pass conditions |
|---|---|---|---|---|
| 1 | glare blob over the amount | hospital_bill | `continue` or `retake_area` | `amount_due` confirmed (or blank) unless exactly right |
| 2 | crease through the account number | hospital_bill | `continue` | `account_number` confirmed unless exactly right |
| 3 | bottom cut off (no amount due) | hospital_bill | `retake_area` (area = amount_due) | amount not invented |
| 4 | rotated 90° | hospital_bill | `continue` | rotation 90 or 270 applied and logged |
| 5 | upside down | hospital_bill | `continue` | rotation 180 applied and logged |
| 6 | page 2 of 2 only | hospital_bill | `add_page` | — |
| 7 | pages 1+2 (header p1, total p2) | hospital_bill | `continue` | each field's page matches truth |
| 8 | itemized statement, 18 lines | itemized_statement | `continue` | `amount_due` = patient total; quote shows the line used |
| 9 | summary statement | summary_statement | `request_itemized` | — |
| 10 | 3 accounts on one page | hospital_bill | `pick_account` | lists 3 accounts; never the sum |
| 11 | amount due ≠ account balance (insurance pending) | hospital_bill | `confirm_amount` | both amounts returned; `amount_due` confirmed |
| 12 | payment-plan notice ($50/month) | payment_plan_notice | `ask_full_balance` | $50 never used as the bill |
| 13 | collections-agency letter | collections_letter | `collections_letter` | original hospital + account extracted |
| 14 | bill in Spanish | hospital_bill | `continue` | fields scored as usual |
| 15a | utility bill | not_medical | `not_medical` | — |
| 15b | insurance EOB | insurance_eob | `insurance_eob` | — |

Photographed versions: `TODO(team, C)` (table at the end).

### 2b. Plain-code handling

| Piece | Files | Tests (written first) |
|---|---|---|
| `document` block in the model output: `doc_type` + confidence + evidence quote, `page_label`, `has_hospital_header`, `accounts[]`, `amounts{amount_due, account_balance, insurance_pending, monthly_payment}` (each value + confidence + quote), `original_creditor{hospital_name, account_number}`, `language`, `cut_off_fields[]` | `backend/bill_reader/schema.py`, `backend/prompts/bill_reader.md` | `backend/tests/test_bill_document_schema.py`: parsing, defaults when absent, enum fallback to `unknown`, no patient fields |
| Triage (plain code decides the next step) | `backend/bill_reader/triage.py`: `triage(doc, fields, quality, pages) -> Triage(action, reasons, message_key, params, keep_fields)` | `backend/tests/test_triage.py`: one test per rule and per precedence pair (e.g. `not_medical` beats everything; low doc-type confidence never routes away silently) |
| Orientation | `backend/bill_reader/orientation.py`: `detect_rotation(img) -> Rotation(degrees, margin)`; used in `image_prep.prepare_image` and `quality.check_image` | `backend/tests/test_orientation.py`: synthetic page at 0/90/180/270; **all 12 existing bill photos stay at 0** |
| Multi-page | `backend/bill_reader/pages.py`: `read_pages([(bytes, type)]) -> MergedBill` (per-page reads in parallel, merge with page provenance, conflicts → patient picks); `POST /api/bill/read` accepts `files` (1–4) as well as `file` | `backend/tests/test_pages.py` with a fake model client: merge, provenance, conflict, page-2-only, 5 files rejected |
| "Here's what we found" step | `frontend/components/flow/DocumentFound.tsx` (StatusBanner variants; buttons Add page 1 · Retake · Enter by hand · Continue; "what happens next" line), keys in `en.json` / `es.json` | `frontend/lib/triage.test.mjs` for the action → buttons mapping; axe on `/states` |
| Never drop data | every branch passes the fields read so far to `ManualEntry` (pre-filled) | covered in `test_triage.py` (`keep_fields`) and the front-end mapping test |

### 2c. Eval + evidence

- `eval/bench_messy_bills.py` → `eval/results/bench_messy_bills.json` → RESULTS row **"Messy documents handled correctly: x/16
  (15 cases)"**, a per-case table, every miss listed, and field accuracy on these documents reported separately.
- Added to `eval/run_all.py` (offline mode re-scores the saved run; live mode re-reads, ≈1–2 cents per document).
- Cases 13 (collections), 6 (page 2 of 2), 10 (several accounts) added to `/states` and to the demo fixtures
  (`cache/bills/<sha>.json` via `eval/bill_extraction.py`) with a "Try a messy sample" picker for the video.

## 3. More hospitals nationwide (judges' feedback; V3, R2) — Wed

| Item | Files | Evidence |
|---|---|---|
| 3a CMS Hospital General Information (`xubh-q36u`): check release date + row count, commit slim `data/cms_hospitals.csv`, refresh script | `scripts/update_cms_hospitals.py`, `data/cms_hospitals.csv`, `data/cms_hospitals.meta.json` (source URL, release date, row count, fetched at) | `backend/tests/test_cms_hospitals.py` |
| 3a Search + bill matching over all CMS hospitals (normalized names, address/ZIP/phone, system aliases); show facility + city to confirm; keep score thresholds | `backend/hospital_search.py` (new; `/api/hospitals/search`, `/api/hospitals/match` call it) | `eval/match_rate.py`: 22 cached + 20 random CMS rows → match rate, wrong-match rate |
| 3b Schedule H: improve Codex's F4 EIN match (CMS name + city + state + ZIP; ProPublica + IRS TEOS; accept only when name/system and location agree; prefer the system parent when the facility is in Part V); parse Part I 3a/3b and Part V line 13 across schema years | `scripts/schedule_h_crosscheck.py` (Codex's `discover_ein` today: ProPublica name search, accepts only same state + name ratio ≥ 0.9 + 0.05 lead; that is why 19/22 had no match), `backend/schedule_h.py`, `data/schedule_h.json` | counts from the script: attempted, EIN matched, filing found, thresholds parsed, agreement with cached policies |
| 3b Run: 22 cached hospitals first, then CMS "Voluntary non-profit" hospitals in 6–8 states, in the background, cached, rate-limited | `scripts/schedule_h_batch.py` | `eval/results/schedule_h.json` |
| 3b "Estimate" result for a hospital with a Schedule H value and no cached policy: an adapter builds rules from the filing's thresholds (no engine change), labeled as an estimate, stays "likely", asset/residency unknown; packet says it is based on the tax filing | `backend/schedule_h_policy.py` | tests; **needs B's OK on the adapter** |
| 3c 20–30 more policies (URLs from B), batch read with caching, grounding check, cost/time per policy; add to the verify pack | `eval/read_new_policies.py`, `eval/verify/` | RESULTS rows |
| 3c Cost: send only pages with financial-assistance keywords (keep page numbers), measure before/after on the existing 17; keep only if the quote-found rate doesn't drop | `backend/policy_reader/page_filter.py` | before/after table |
| 3d Script-generated counts on map, README, home: "Policies read: N · IRS-filing estimates: M · hospitals searchable: K" | `scripts/coverage_counts.py` → `frontend/lib/coverage.json` | — |
| 3d "Not listed" for a CMS hospital with neither: CMS phone, what to ask for, live mode, Dollar For | `NotListed.tsx` | `/states` entry |

## 4. Remaining rubric gaps — Wed

| # | Item | Files | Rubric |
|---|---|---|---|
| 4.1 | Verify pack faster: keyboard shortcuts, PDF page image beside each row, in-memory autosave + export; new policies' rows; `run_all.py` fills "Policy fields correct: x/y (person-verified)" + grounding precision from B's CSV | `eval/verify/index.html`, `eval/verify_pack.py`, `eval/run_all.py` | A3 |
| 4.2 | 2 more unseen hospitals in `eval/live_mode_check.py` (one a web page; CMS hospitals not cached, regions we don't cover); split-screen review view in live mode; hand-check CSV column `TODO(team, A)` | `eval/live_mode_check.py`, `LivePolicyStep.tsx` (+ `PolicyReceipt.tsx`) | R2 |
| 4.3 | Marshfield `income_basis`: check whether the engine reads it; report decision values without it if not (say so), else fix prompt/schema and re-run 5× | `eval/repeat_runs.py`, `billback/` (read only) | R2 |
| 4.4 | E2E-10 write-up for B (below) | this file | households |
| 4.5 | Cached-run badge on every affected screen when `DEMO_CACHE_ONLY` / `BILL_CACHE_ONLY` is on: "Using saved results for speed (demo mode)" (EN/ES) | `GET /api/config` exposes the flags; `frontend/components/ui/DemoBadge.tsx` | R1 (6 pts) |
| 4.6 | State-law box ("your hospital may have to screen you automatically") only for states confirmed in the statute/regulation | `docs/research/week2-facts.md`, `frontend/lib/stateLaw.ts` | V3 |
| 4.7 | Pitch facts re-verified at the source (Dollar For counts, 29 % study, OHSU figures, "$2.7B in 2019") | `docs/research/week2-facts.md`, home copy | pitch |
| 4.8 | AI dev log: repeat-run disagreement (`b00d172`, was `bb0e0a0`), the five review bugs (`5daf9f5`, was `d72382e`), any test that catches a model-written bug this week | `docs/AI_DEV_LOG.md` | A4 |
| 4.9 | V2: keep `eval/manual_timing.csv`; add BillBack's per-step timings for multi-page, triage, estimates | `eval/run_all.py` | V2 |

### 4.4 E2E-10 — two options for B to decide (B's engine is not changed without B's OK)

Household: 2 people, $30,000 (138.63 % FPL), lives in **TX**; Fort HealthCare (WI) limits assistance to its service area
("non-residents … receive only the self-pay discount"). The engine returns `cannot_determine`; the expectation says
`probably_not_eligible`.

Why: in `billback/eligibility.py` the "no tier qualified" branch returns `PROBABLY_NOT_ELIGIBLE` only when income exceeds every
tier. Here income qualifies, the residency condition is `NOT_SATISFIED`, and the branch falls through to `NEEDS_MORE_INFORMATION`.

- **Option A — change the engine.** In the no-tier-qualified branch: if every tier whose income check passed was ruled out only by
  `NOT_SATISFIED` conditions (no `UNKNOWN` ones, no missing threshold), return `PROBABLY_NOT_ELIGIBLE` and name the failed
  condition in the explanation. Test: `test_residency_failure_alone_is_probably_not_eligible` (Fort policy, TX household →
  `probably_not_eligible`, explanation mentions residency) and `test_unknown_residency_still_needs_info` (no residency given →
  unchanged). Risk: a residency rule read wrongly by the policy reader now produces a "no", which is worse for the patient
  than "we can't tell".
- **Option B — change the expectation.** Keep the engine; E2E-10 expects `cannot_determine`, and the result screen already lists
  the unresolved rule so the patient sees why. Test: `test_out_of_area_household_gets_cannot_determine_with_reason` (status
  `cannot_determine`, `unresolved_rules` contains the residency condition). Risk: the patient gets a softer answer than a careful
  human reader would give.

Claude Code's lean: **B** (safer for patients, since a wrong "no" stops someone from applying), but this is B's call.

## 5. Docs for judges — Wed night, polish Fri

`docs/RESULTS.md` (regenerated: messy x/16, hospitals searchable / estimates / policies read, Schedule H agreement, match rate,
cost before/after the page filter, verified policy accuracy once B is done) · `README.md` (🏆 1st place EvoHacks II + the judges'
two suggestions and what changed; Mermaid with doc triage, CMS, Schedule H; Limits; dated change list from `git log`) ·
`docs/DEVPOST.md` (five answers + AI disclosure + nonprofit partnership plan, numbers from RESULTS) · `docs/VIDEO_SHOTS.md`
(click path + fixture + expected screen for every segment of the 3:55 script).

## 6. Order and cut list

Tue: 1 → 2a → 2b (backend) → 2c → 2b (front end, after 1.2). Wed: 3a → 3b → 3d (3c when B sends URLs) → 4 → 5. Freeze 11:59 pm ET.
Cut in this order if behind: Schedule H batch beyond cached + 3 states → multi-page merge (keep "add page 1") → CMS match-rate
eval → cost page filter. Never cut: PR integration, messy triage + its row, CMS search, cached-run badge, R2 unseen hospitals,
verify-pack plumbing, RESULTS/README/DEVPOST.

## TODO(team)

Owner: **A** = Anish (AI/backend, merges, deploys), **B** = data/rules, **C** = front end.

| # | Owner | What | Where | Why |
|---|---|---|---|---|
| 1 | A | Merge PR #1 (rebased, all checks pass). | GitHub | Unblocks the Codex integration. |
| 2 | A | Confirm Codex has finished on `codex/expansion`. | tell Claude Code | 1.2 starts only after this. |
| 3 | A | Deploy from the new repo using `docs/DEPLOY.md`; send the URL for a smoke test. | Vercel | Deployed demo must work. |
| 4 | B | Verify the policy answer key (≈20 s per field), incl. one field per new policy. | `eval/verify/index.html` → `eval/verify/answer_key.csv` | A3 stays "pending" until then. |
| 5 | B | Decide E2E-10 (option A or B above). | `billback/eligibility.py` or `eval/data/households.json` | Households 9/10. |
| 6 | B | Re-check the 10 household expectations; put your name in `checked_by`. | `eval/data/households.json` | Written by Claude Code, not a person. |
| 7 | B | Pick 20–30 more hospitals (Midwest, Mountain West, rural, regional Catholic/academic) and send policy URLs. | `eval/read_new_policies.py` | 3c, nationwide coverage. |
| 8 | B | OK the Schedule H "estimate" adapter (how filing thresholds feed the engine). | `backend/schedule_h_policy.py` | 3b. |
| 9 | C | Print and photograph 3–5 messy documents (glare, fold, cut-off, collections letter). | `eval/data/messy/photos/` + truth files | Real photos beside the generated set. |
| 10 | C | Screen-reader and phone check of the new "what we found" step and badges. | `/states` | Machine checks aren't a user study. |
| 11 | A | Hand-check column for the unseen hospitals. | `eval/results/live_mode_check.csv` | R2 demanding example. |
| 12 | A or C | Stopwatch timing (6 fields × 3 policies). | `eval/manual_timing.csv` | V2. |
| 13 | all | The team's own build-weekend AI story. | `docs/AI_DEV_LOG.md` | A4. |

## Appendix: commit hashes before and after the PR #1 rebase (same file tree)

| Before | After | Commit |
|---|---|---|
| 3cd2138 | adcc0cf | docs: upgrade plan |
| f949563 | dc0ff5e | eval: field comparison rules |
| e353ec3 | 7d49c1d | eval: bill reader benchmark |
| 79bbf02 | fc709a3 | test: rules-engine edges, FPL, households |
| 2c2aa87 | 0dd2c62 | feat(policy reader): grounded view |
| 838ea31 | 3c94e08 | feat: failure handling |
| a2c4d0d | 07e6e2d | feat(live mode) |
| bb0e0a0 | b00d172 | fix(policy prompt): repeat-run disagreement |
| 960fd30 | d7522f6 | fix(retry): per-try caps |
| d163fd6 | 4da6dcd | eval: run_all.py |
| 368bbb8 | e07d318 | fix: independent review issues |
| 537cd5d | 761e8ac | feat(ui): StatusBanner, live mode, /states |
| 0466d28 | b188ed4 | docs: README, Devpost draft, AI dev log |
| 01fc4b1 | 988c4be | eval: OCR baseline on all 12 bills |
| c01e620 | ff94da4 | docs: AI dev log entry 11 hash |
| d72382e | 5daf9f5 | fix: five bugs from Graphify's review |
| f39490a | f4004a7 | docs: AI dev log entry 12 hash |
