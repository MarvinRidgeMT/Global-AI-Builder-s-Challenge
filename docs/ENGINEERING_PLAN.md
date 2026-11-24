# Engineering plan (session 4: CI, pinning, property tests, OCR second opinion, batch mode, MCP)

Written 2026-11-23 after reading `main` at `5942d24`. Feature freeze **Wed Nov 25, 11:59pm ET**. One branch per item
(`eng/<item>`), one PR each, rebased on `origin/main` before every PR. Anish merges. Order below is the cut order.

## What `main` looks like today (audit)

| Check | Today | Where it comes from |
|---|---|---|
| CI | none (PRs say "no checks reported") | no `.github/` |
| Python deps | 17 names in `requirements.txt`, no versions, no hashes; `pytest` mixed into runtime deps | `requirements.txt` |
| npm deps | exact versions + `package-lock.json`; `npm audit`: 4 moderate, 0 high/critical | `frontend/` |
| Tests | 415 passed, 5 skipped (pytest, 6 s); `tsc --noEmit` clean | `backend/tests`, `tests/` |
| Playwright + axe | **not on `main`**; arrives with PR #2 (`frontend/playwright.config.ts`) | PR #2 |
| `eval/run_all.py --offline` | always exits 0, even when a step fails | `eval/run_all.py::main` |

## Items → files → tests → proof → video shot

| # | Item | Files | Tests | Proof (saved) | Video shot |
|---|---|---|---|---|---|
| E1 | CI on every PR + push to `main` | `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, `.gitleaks.toml`, `scripts/ci_eval_offline.sh` | the CI run itself (backend, frontend, evals, security jobs) | green checks on the E1 PR; README badges (via rubric session) | PR page with every check green (3 s) |
| E2 | Reproducible deps | `requirements.in`, `requirements.txt` (hashed), `requirements-dev.in/.txt`, `frontend/package.json` overrides | CI installs with `--require-hashes`; `npm audit` | `docs/ENGINEERING_PLAN.md` §E2 notes; clean-clone log | — |
| E3 | Property tests on the engine | `backend/tests/test_engine_properties.py`, `eval/engine_properties.py` | 6 Hypothesis properties through `backend/eligibility.py` → `billback/eligibility.py` | `eval/results/engine_properties.json` (properties × cases, failures) | terminal: "property tests: N cases, 0 failures" (or the failure we report to B) |
| E4 | OCR second opinion | `backend/bill_reader/second_opinion.py`, `eval/ocr_second_opinion.py`, `backend/tests/test_second_opinion.py` | agreement / disagreement / confidence-override unit tests | `eval/results/ocr_second_opinion.json` | "two readers agree" chip next to a field (if UI lands) |
| U7 | Caseworker batch mode | `frontend/app/navigator/batch/*`, `frontend/lib/batch.ts`, `frontend/messages/{en,es}.json`, Playwright spec | Playwright journey + axe 0; unit test for the concurrency queue | Playwright report | batch table filling row by row |
| E5.1 | MCP server + public API | `backend/mcp_server.py`, `/api/docs` | tool-call tests | — | one tool call in Claude Desktop |
| E5.2 | In-browser blur check | `frontend/lib/blur.ts`, shared fixtures | same fixtures through server + browser | — | "Retake?" before upload |
| E5.3 | Weekly policy refresh | `.github/workflows/policy-refresh.yml`, `scripts/policy_refresh.py` | unit test on the diff | an issue listing changed policies | — |

U7 waits for PR #2 (`gh pr view 2 --json state`).

## E1 design

Four jobs in `ci.yml` (run in parallel, each cached), plus CodeQL in its own workflow:

1. **backend**: Python 3.12, `pip install --require-hashes -r requirements-dev.txt`, `pytest -q`.
2. **frontend**: Node 24, `npm ci`, `tsc --noEmit`, `npm run lint`, `npm run build`; then, **only if
   `frontend/playwright.config.ts` exists** (PR #2), install Chromium and run the Playwright + axe suites against the app
   started with `DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1`. The step skips cleanly until #2 lands, then turns on by itself.
3. **evals**: apt `tesseract-ocr poppler-utils`, `python eval/run_all.py --offline` with no API key. `run_all.py` exits 0
   even when a step fails, so `scripts/ci_eval_offline.sh` fails the job on any `FAILED:` line. (Asked the rubric session
   for a `--strict` flag in `docs/SESSIONS.md`; the wrapper goes away when it lands.)
4. **security**: gitleaks (full history, `fetch-depth: 0`), `npm audit --omit=dev --audit-level=high`,
   `pip-audit -r requirements.txt`.
5. **codeql.yml**: Python + JavaScript/TypeScript, on PRs, pushes to `main`, and weekly.

Target: under 10 minutes wall clock (jobs run in parallel; the slowest is the frontend build).

### Branch protection steps for Anish (don't let anyone else change settings)

After the E1 PR is merged and has run once on `main` (GitHub only lists checks it has seen):

1. GitHub → repo **Settings** → **Branches** (or **Rules → Rulesets**) → **Add branch ruleset**.
2. Name `main`, Enforcement **Active**, Target branches → **Include default branch**.
3. Tick **Require a pull request before merging** (approvals: 0 is fine for a 3-person team on a deadline).
4. Tick **Require status checks to pass** → **Add checks**: `backend`, `frontend`, `evals`, `security`,
   `Analyze (python)`, `Analyze (javascript-typescript)`. Tick **Require branches to be up to date before merging**.
5. Tick **Block force pushes**. Leave "Restrict deletions" on.
6. **Create**. Check: open any PR; the merge button says "Required statuses must pass".

If a check is flaky during the freeze, Anish can remove it from the ruleset for one merge instead of turning the rule off.

## E2 design

- `pip-tools`: `requirements.in` (runtime, lower bounds only where the code needs them) → `requirements.txt` with
  `--generate-hashes`; `requirements-dev.in` (`-c requirements.txt` + pytest, hypothesis, pip-audit) →
  `requirements-dev.txt`. Compiled for Python 3.12 (Vercel's default Python runtime and the team's venv).
- Vercel: its Python builder converts `requirements.txt` with `uv add --active -r requirements.txt`
  (`packages/python/src/uv.ts`, vercel/vercel). Running that command locally on the hashed file keeps all 51 exact pins
  (uv drops the hashes into its own lock, which re-records index hashes). So the hashed file ships as `requirements.txt`.
  Not verified on a real deploy: `TODO(team, A)` check the next deploy log. Fallback: unhashed exact pins for Vercel.
- npm: versions are already exact and the lockfile is committed; fix the 4 moderate findings with `overrides` or
  upgrades, or write down why one doesn't apply.
- Re-test the README's clean-clone setup in a temp dir; send corrections to the rubric session (README is theirs).

## E3 design

Hypothesis (MPL-2.0, test-only; file-level copyleft, fine for an MIT repo because we don't modify or ship it). Strategies
build random `PolicyRules` (free %, ordered discount tiers, residency/asset statuses and confidences) plus every cached
policy, random households (size 1–20, income $0–$500k, any state incl. AK/HI). Calls go through
`backend.eligibility.run_eligibility` with the real 2026 FPL table, the same path as `POST /api/eligibility`.

Properties: (1) monotonic in income over free > discounted > not eligible; (2) exact inclusive boundary and $1 over;
(3) free ≤ discount for every policy the engine is allowed to use unflagged; (4) households over 8 add the HHS increment;
(5) same input → same output; (6) a field flagged for checking never yields a "likely free" by itself.

A failing property is **not fixed here**: the minimal example goes to `docs/RUBRIC_PLAN.md` for B, and the test is
marked `xfail(strict=True)` with that reason so CI stays green and flips red the day B fixes it (so we remove the mark).

## E4 design

Pure function `second_opinion(ai_fields, ai_confidence, ocr_fields) -> per-field {agree, ocr_value, send_to_patient}`
using `eval/compare.py`'s normalizers for money, dates and account numbers (the same rules the benchmark scores with).
Eval script scores it against `eval/data/bills/*.truth.json` from the saved Method A and Method B rows. Server use only
behind `OCR_SECOND_OPINION=1` and only when `tesseract` is installed; Vercel has neither, so it is an evaluation and an
optional self-hosted feature, said plainly in the Limits line.

## Requests and dependencies

See `docs/SESSIONS.md` (engineering section). Daily report at the bottom of this file.

## Daily log

### Mon Nov 23 – Tue Nov 24 (overnight)
- Read `main`, PR list, RUBRIC_PLAN, UPGRADE_PLAN. Wrote this plan (#12).
- E1 #15: CI green in 3.6 min (Playwright 8/8, axe 0). First run caught an OS-dependent SSRF check (fixed + test),
  `tsc` failing on a clean clone (typegen step), and Playwright not installing on `ubuntu-latest` = 26.04 (pinned 24.04).
- E2 #20 (stacked on #15): 51 hashed pins; Vercel's `uv add -r` conversion accepts them (checked locally, not on a real
  deploy). npm audit 4 moderate → 0 (shadcn CLI's minimatch override). No GPL dependencies.
- E3 #21 (stacked on #20): 2,236 Hypothesis cases, 6/7 properties hold; property 6 reported to B.
- E4 #19: OCR second opinion built + measured; 0 AI errors to catch, 8 false alarms on 12 bills → off by default.
- PR #2 merged Nov 24 → U7 unblocked.

### Daily report to Anish (Tue Nov 24, early morning)
- **Open PRs, none merged:** #12 plan · #15 CI (green) · #20 pinning (green, on #15) · #21 properties (green, on #20) · #19 OCR second opinion · #26 U7 batch mode · #30 MCP + /api/docs (on #20) · #31 weekly policy refresh (on #20). Merge order: #15 → #20 → #21/#30/#31; #19 and #26 any time (CI runs on them once #15 is in).
- **Proof:** CI 3.6 min, Playwright 8/8 + axe 0; npm audit 4 → 0; 51 hashed pins; 2,236 property cases (6/7 hold); OCR 2nd opinion 0 AI errors caught, 8 false alarms (off by default); batch Playwright desktop + 390px, axe 0 EN/ES; MCP 10 tests incl. stdio; policy refresh 22/22 unchanged.
- **Branch protection:** steps above ("Branch protection steps for Anish"), after #15 merges.
- **TODO(team):** B: engine property 6 (RUBRIC_PLAN). A: confirm next Vercel deploy installs the hashed requirements.txt; record the Claude Desktop MCP shot. C: pick engineering shots in VIDEO_SHOTS.md.
- **Not done:** E5.2 in-browser blur check (not started). Stacked branches need `main` merged in before merging (force-push is blocked here, so I didn't rebase).
- **Risk to the freeze:** low; everything left is optional.
