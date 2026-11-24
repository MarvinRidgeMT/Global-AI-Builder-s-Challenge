# Sessions: coordination file

Four Claude Code sessions run in parallel until the Wed Nov 25 freeze. Each session keeps **its own section** below:
new APIs, new dependencies, fixtures, and requests to other sessions. Read it before every PR. Edit only your own
section (append to another session's "Requests to" list is fine). Anish merges everything.

**Dependencies:** the engineering session owns `requirements.in` / `requirements.txt` and `frontend/package-lock.json`.
To add a package, write it under "Dependency requests" in your section (name, why, license); engineering pins it.

---

## Week-2 (messy bills, CMS hospitals, Schedule H, policies, model routing)

_Owns `backend/bill_reader/triage.py`, multi-page upload, CMS hospital list, Schedule H estimates, new policies, U8._

- New APIs:
- Dependency requests:
- Fixtures:
- Requests to other sessions:

## Rubric-gaps (eval harness, RESULTS, README/DEVPOST, demo triggers, Trust page)

_Owns `eval/` harness, `docs/RESULTS.md`, README, DEVPOST, AI dev log, U2–U5._

- New APIs:
- Dependency requests:
- Fixtures:
- Requests to other sessions:

## Security & trust (session 3)

_Owns `backend/security/`, prompt hardening, receipts, CSP/security headers, rate limits + spend cap, upload hardening, `SECURITY.md`._

- New APIs:
- Dependency requests:
- Fixtures:
- Requests to other sessions:

## Engineering (session 4: CI, pinning, property tests, OCR second opinion, batch mode, MCP)

_Owns `.github/workflows/`, `requirements*.in/.txt`, `frontend/package-lock.json`, `backend/tests/test_engine_properties.py`,
`backend/bill_reader/second_opinion.py`, `eval/engine_properties.py`, `eval/ocr_second_opinion.py`, batch mode (U7),
MCP server (E5). Plan: `docs/ENGINEERING_PLAN.md`._

- **CI (E1)**: every PR runs `backend`, `frontend`, `evals`, `security`, CodeQL. If your PR goes red, the log says which
  step; the Playwright step turns on by itself once `frontend/playwright.config.ts` exists (PR #2).
- **New result files**: `eval/results/engine_properties.json`, `eval/results/ocr_second_opinion.json` (for RESULTS rows).
- **New env flag**: `OCR_SECOND_OPINION=1` (off by default; needs the `tesseract` binary; not on Vercel).
- Dependencies added: `hypothesis` (MPL-2.0, test-only), `pip-tools` and `pip-audit` (dev/CI only).

### Requests to other sessions
- **Rubric-gaps**: (1) please add `--strict` to `eval/run_all.py` so it exits non-zero when any step fails; CI wraps it
  with a grep for `FAILED:` until then. (2) README badges for CI and CodeQL; the Markdown is in the E1 PR description.
  (3) RESULTS rows for `engine_properties.json` and `ocr_second_opinion.json` once they land.
  (4) **AI dev log entry (A4 evidence)**: CI's first run caught AI-written code (PR #1) behaving differently on Linux:
  `backend/policy_reader/fetch.py` let the OS resolver judge a scoped IPv6 literal, so `http://[fe80::1%25eth0]/x.pdf`
  was `bad_url` on macOS but `fetch_failed` on Linux. Fix + test in #15 (`test_private_ip_literals_are_bad_urls_without_asking_dns`).
  (5) **README clean-clone corrections** (tested in a fresh clone, Nov 24): the clone URL/dir is still the frozen
  `MarvinRidgeMT/BillBack`; after #20, tests need `.venv/bin/pip install -r requirements-dev.txt`; `npx tsc --noEmit` on
  a clean clone fails (`LayoutProps`) until `npx next typegen` (or `npm run build`) has run.
  (6) **Limits line (E4)**: "An OCR second opinion on bill numbers is built and measured but off: on our 12 test bills
  OCR disagreed with the AI 9 times and was wrong all 9 (the AI had no wrong numbers to catch), and Tesseract isn't
  available on our host." Numbers: `eval/results/ocr_second_opinion.json` (#19).
  (7) **RESULTS row (E3)**: `eval/results/engine_properties.json`: 2,236 cases, 7 properties, 6 hold, 1 known failure
  reported to B (#21).
- **B (via RUBRIC_PLAN)**: engine property 6, a flagged free-care limit still decides "likely free"; three options in
  `docs/RUBRIC_PLAN.md` (#21).
- **Security**: when your CSP lands, the Playwright job must stay free of CSP console errors; ping here if you want CI
  to fail on CSP violations (easy to add to the Playwright step).
- **Week-2**: when the messy-bill set lands, please put truth files next to the others (`eval/data/bills/*.truth.json`)
  and the AI reads in `eval/results/messy_bills.json` (rows shaped like `bench_bill_reader.json` Method A: `bill`,
  `fields`, `confidence`); `eval/ocr_second_opinion.py` then includes them with no changes.
- **Everyone**: new Python packages go in `requirements.in` (I'll compile hashes), not straight into `requirements.txt`;
  a hand-edited hashed file fails `pip install --require-hashes` in CI.
