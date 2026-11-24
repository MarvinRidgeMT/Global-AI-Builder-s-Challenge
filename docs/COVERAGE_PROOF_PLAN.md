# Coverage & proof plan (session 6)

Goal: close the three biggest gaps between BillBack and the field: **hospital coverage** (22 read policies today),
**proof that BillBack beats just asking a chatbot**, and **material for real testers and the pitch**.
Freeze: Wed Nov 25, 11:59pm ET. Target: every PR open by Wed 6pm ET.

Rules that bind every item: AI reads, plain code decides, < 0.8 confidence goes to the patient. An IRS estimate never
overrides a read policy and is always labeled "estimate" with the filing's tax year. Every number comes from a saved run in
`eval/results/` (timestamp, model, commit, inputs). Anything that needs a person stays `TODO(team)`.

## Items, order, branches

| # | Item | Branch | Order | Output |
|---|---|---|---|---|
| G1 | Nationwide IRS Schedule H facility dataset + CMS link + `estimate_for_cms()` | `cov/irs-bulk` | 1 (downloads in background) | `data/irs/`, `backend/irs_estimates.py`, `eval/irs_coverage.py`, `eval/irs_link_check.py` |
| G1b | IRS filing vs read policy agreement | `cov/irs-agreement` | 3 | `eval/irs_vs_policy.py` |
| G3 | "Why not just ask a chatbot?" head-to-head | `proof/chatbot` | 2 (while G1 downloads) | `eval/chatbot_rubric.md` (committed before any run), `eval/chatbot_vs_billback.py` |
| G2 | Bulk-read 100–200 more policies with live mode | `cov/bulk-read` | 4 | `data/bulk_policies/`, `eval/bulk_policy_read.py` |
| G4 | Second quote check with the Citations API | `proof/citations` | 5 | `eval/citations_check.py` |
| G5 | Real-world tester kit (we never contact anyone) | `docs/outreach` | any time | `docs/outreach/` |
| G6 | Pitch kit, numbers pulled from `eval/results/` | `docs/pitch` | Wed afternoon | `docs/pitch/additions.md` |

Cut order if late: G4 → G6 (rubric-gaps can write copy) → G2 (cap at 50 policies). **Never cut G1 or G3.**

## G1 design

1. `scripts/irs/harvest.py`: IRS TEOS index CSVs + zips for the latest two publication years (2026, 2025), listed on
   irs.gov's Form 990 series downloads page. Keep the **latest Form 990 per EIN** (max tax period, submission year,
   return id). One zip at a time under `/tmp/billback_irs`, deleted after scanning; `checkpoint.json` for resume; progress in
   `data/irs/run.log`. A return is kept when its bytes contain `IRS990ScheduleH`. That is a cheap superset; the parser keeps
   only real `<IRS990ScheduleH>` elements. Deflate64 members are decoded with the system `unzip` and CRC-checked.
   The EO BMF (eo1–eo4.csv) gives NTEE codes; hospital codes are used to **report** coverage gaps, never to drop a return.
2. `scripts/irs/parse_schedule_h.py`: the shared parsing moves into `scripts/irs/schedule_h_xml.py`, imported by both
   it and `scripts/schedule_h_crosscheck.py` (the existing tests stay green). Per Part V Section B group: facility names, line
   numbers, addresses (from Section A), free/discount FPG limits, "other" text (never turned into a number), FAP website URLs,
   plus org-level EIN, name, tax year, `object_id`, return version, source zip.
3. `scripts/irs/link_irs_to_cms.py`: same state → ZIP5 + `backend/hospital_names.py`'s distinctive-word rule → street
   number tiebreak. No cross-state links, no many-to-one guesses; ambiguous rows go to `data/irs/irs_unmatched.csv`.
   Stacked on #17 (needs `data/cms_hospitals.csv` and `backend/hospital_names.py`).
4. `backend/irs_estimates.py`: `estimate_for_cms(cms_id) -> dict | None`, read-only, cached, no network.
5. Evals: `irs_coverage`, `irs_link_check` (+ 30-link person spot-check CSV), `irs_vs_policy`; one `run_all.py` line each.

**Schema check limit:** the IRS distributes the e-file XSD packages only through the e-Services Secure Object Repository
(release memo, Dec 16 2024). We cannot open them. Element names are taken from accepted returns (which passed schema
validation) and every parsed return's `returnVersion` is recorded. `TODO(A)`: someone with e-Services access confirms the
names in `data/irs/schedule_h_facilities.meta.json` against the 2024v5.x / 2025v4.x `IRS990ScheduleH.xsd`.

## G3 design

Rubric first (`eval/chatbot_rubric.md`, committed before any run). 10 fictional scenarios tied to hospitals with a read
policy (free / discounted / not eligible / edge, 2 in Spanish). B1 = `claude-sonnet-5-5`, no system prompt, the same facts
minus the policy; B2 (stretch) = the same plus the policy PDF. 3 repeats each. BillBack side = the app's own engine path in
offline/cached mode. Code-scored criteria are scored by code; person-scored ones stay `TODO(team)` in a CSV for Anish.

## Cost budget (API spend, hard caps in code)

| Item | Env var | Default cap |
|---|---|---|
| G3 chatbot runs | `CHATBOT_EVAL_BUDGET_USD` | $5 |
| G2 bulk policy reads | `BULK_BUDGET_USD` | $15 |
| G4 citations check | `CITATIONS_BUDGET_USD` | $5 |
| **Total** | | **$25** |

G1 has no API cost (public downloads only).

## What needs a person

| Who | What | Where |
|---|---|---|
| A or B | Check 30 random IRS↔CMS links | `eval/irs_link_spotcheck_TODO.csv` |
| B | Review every IRS-vs-policy disagreement | `eval/results/irs_vs_policy.md` |
| B | Check 20 random bulk-read policies | `eval/bulk_spotcheck_TODO.csv` |
| Anish | Score the person-scored chatbot criteria (C2 confirm, C5, C6 confirm) | `eval/chatbot_person_scoring_TODO.csv` |
| A | Contact line in the research bot User-Agent | `scripts/irs/harvest.py`, `scripts/bulk/` |
| A | Confirm Schedule H element names against the IRS XSD (e-Services) | `data/irs/schedule_h_facilities.meta.json` |
| Anish, C | Send the tester messages; collect consent and quotes | `docs/outreach/` |
