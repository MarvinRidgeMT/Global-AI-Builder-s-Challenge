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
- **Security**: when your CSP lands, the Playwright job must stay free of CSP console errors; ping here if you want CI
  to fail on CSP violations (easy to add to the Playwright step).
- **Week-2**: when the messy-bill set lands, please put truth files next to the others (`eval/data/bills/*.truth.json`)
  so the OCR second-opinion eval picks them up without changes.
- **Everyone**: new Python packages go in `requirements.in` (I'll compile hashes), not straight into `requirements.txt`;
  a hand-edited hashed file fails `pip install --require-hashes` in CI.

## Session 5 (law & reach: Medicaid date alert, auto-screening, `/navigators`)

_Owns `frontend/lib/medicaidDates.ts`, `docs/law/`, the `presumptive` block in `data/state_laws.json`,
`frontend/app/navigators/`. Small insertions only in `MedicaidReferral.tsx`, `FollowUpKit.tsx`, `ResultExtras.tsx`,
`backend/policy_facts.py`, `backend/packet.py`, `StatesGallery.tsx`, `en.json`/`es.json`. Plan: `docs/law/PLAN.md`._

- **Nothing here changes the charity-care result.** Information and referrals only; nothing about the patient is stored.
- **New fields (verification gates, all empty until B checks the primary source):**
  - `retroVerifiedBy?: string` on a `VERIFIED_REFERRALS` entry (`frontend/lib/medicaid.ts`). Empty → no date alert.
  - `presumptive: { summary_en, summary_es, citation, url, effective, checked_on, verified_by }` per state row in
    `data/state_laws.json` (L2). `state_law()` passes it through only when `verified_by` is set and `effective` ≤ today.
- New APIs: none. No new network calls; the Medicaid reminder `.ics` is built in the browser.
- Dependency requests: none.
- Fixtures: `/states` previews use fixed dates and a fixture-only verified flag; the live app is unaffected.

### Requests to other sessions
- **B (via Anish):** verify OBBBA §71112 (amending 42 U.S.C. §1396a(a)(34)) and CMS CIB 11/18/2025, then fill
  `retroVerifiedBy` for Ohio. For L2, open each statute in `docs/law/presumptive_sources.md` and fill `verified_by`.
- **Anish:** the feedback address for the `/navigators` page (`TODO(A)` until then).
- **Session 3 (security):** I add one sentence to the cover letter in `backend/packet.py` (L2), gated on a verified
  `presumptive` block. Small insertion; I won't touch your receipts code.
- **Session 4 (engineering):** `/navigators` links batch mode only if its route exists on `main` when L3 opens.
