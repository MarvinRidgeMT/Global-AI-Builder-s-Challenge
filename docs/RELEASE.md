# Release dashboard (session 7, release captain)

**Anish's one place to look.** Updated after every step. Freeze **Wed Nov 25, 11:59pm ET** · Thu fixes only ·
Fri video + write-up · submit **Sat Nov 28 by 1:00pm ET**. Claude Code doesn't merge, deploy, post or submit; you do.

_Last update: Tue Nov 24, 9:50am ET · `main` = `f5ecd27` (PR #47). My PRs: #48 deploy runbook (**merge first**), #49 this
dashboard, #50 people queue._

## 1. Merge queue (top = merge first)

Dry-run merge of each PR head onto `main` 4ba42ff (`git merge` in a throwaway worktree). The full check list per
merge (pytest, tsc, lint, node tests, build, Playwright + axe, `run_all --offline`, `check_numbers`) is in §3.

| # | PR | Owner (session) | Merges onto `main` | CI | Verdict | Unblocks it |
|---|---|---|---|---|---|---|
| 1 | #48 R2 deploy runbook + smoke test | 7 (me) | clean | 6/6 green | **merge now** (deploy is the top risk) | Anish |
| 2 | #50 R3 people queue + review pages | 7 (me) | clean | running | **merge after CI** (B can start the key without it) | CI |
| 3 | #40 G5 outreach kit (docs) | 6 | clean | 6/6 green | **merge now** | Anish |
| 4 | #44 G6 pitch kit (docs) | 6 | clean | 6/6 green | **merge now** | Anish |
| 5 | #35 L3 /navigators | 5 | clean | not reported yet | **merge after CI** | CI |
| 6 | #19 E4 OCR second opinion (rebased) | 4 | clean | 5/6 green | **merge after CI** | CI |
| 7 | #26 U7 batch mode (rebased) | 4 | clean | 3/6 green, 3 running | **merge after CI** | CI |
| 8 | #39 G3 chatbot vs BillBack (rebased) | 6 | clean | running | **merge after CI, before #45** | CI |
| 9 | #45 packet deadline line (rebased) | Anish's commit | clean | running | **merge right after #39** (§4) | CI |
| 10 | #33 L2 auto-screening | 5 | conflicts: `backend/app.py`, `backend/packet.py`, `StatesGallery.tsx` | security ✗ (old CI scanned all branches; a rebase fixes it) | **needs rebase by session 5**, after #45 | session 5 |
| 11 | #25 L1 Medicaid date | 5 | conflicts: `SESSIONS.md`, `globals.css`, `FollowUpKit.tsx`, `ResultStep.tsx`, `en.json`, `es.json` | none on the new base | **needs rebase by session 5** | session 5 |
| 12 | #14 messy bills (EvoHacks judges' ask) | week-2 | 14 files (below) | none on the new base | **needs rebase by week-2** | week-2 |
| 13 | #17 nationwide CMS (stacked on #14; judges' ask) | week-2 | same as #14 + `rate_limit.py`, `errors.ts` | 6/6 green on its old base | **after #14**, rebase by week-2 | week-2 |
| 14 | #32 Schedule H 8 states | week-2 | `backend/app.py` (2 hunks); base is `codex/expansion` | none | **don't merge as is** (§5): fold into #37's data | week-2 + Anish |

**Exact conflicts and the fix I recommend** (the owner rebases; I don't touch their branches):
- **Generated files** (`docs/RESULTS.md`, `eval/results/*.json`) in #14/#17: always take `main`'s version, then
  rerun `python eval/run_all.py --offline` and commit what it writes. Never hand-merge them.
- **#14 / #17** code conflicts with the merged S4/S5/R1 work: `backend/app.py` (bill_read: keep S5's upload check +
  S4's spend reservation + R1's `_photo_check_only`, add triage around them), `backend/bill_reader/image_prep.py` (2),
  `reader.py` (5), `UploadStep.tsx`, `StatesGallery.tsx`, `lib/api.ts`, `en.json`/`es.json` (keep both sides' keys),
  #17 also `rate_limit.py` (keep S4's limiter; add the match endpoint's key to `LIMITS`) and `lib/errors.ts`.
- **#33**: `app.py` / `packet.py` are the same kwarg-on-the-same-line shape as #45 (keep both arguments); rebase
  **after #45** lands so it's done once.
- **#25**: UI + messages only; keep both sides' keys in `en.json`/`es.json` (2 hunks each).

## 2. Decisions for Anish (blocking the deploy)

1. **Deploy path:** `docs/DEPLOY.md` (PR #48). Option A (connect the two existing Vercel projects to this repo) keeps
   `billback-ten.vercel.app`; needs the Vercel GitHub App on the `MarvinRidgeMT` org.
2. **Sample bill in production** calls the model on every click (≈ $0.01, no saved-result badge) unless
   `BILL_CACHE_ONLY=1`, which blocks real uploads. Recommendation: serve the known sample bills from the cache first in
   `bill_read` (backend, owner A = you; ~10 lines). Say the word and I'll open it as a small PR.
3. **Uploads over 4.5 MB fail on Vercel** (measured: 5 MB → Vercel's plain-text 413 before the app; the app allows
   15/25 MB). Phone photos are often 3–8 MB. Needs a front-end photo shrink before upload (owner: front end / C or
   rubric-gaps). Until then the README "Limits" should say 4 MB.
4. **`/states` in production:** recommend hidden (current). It shows "not found" with HTTP 200, not 404 (harmless).

## 3. Merge train (full check list after each merge)

Branch `release/train` in `/tmp/bb-train` (local only, never pushed), ports 8107/3107 so other sessions' dev servers
are never reused. Tesseract isn't installed on this Mac, so the OCR-baseline row of RESULTS reads "baseline
incomplete" locally (CI has it); the diff below compares like with like.

| Step | Merge | pytest | tsc / lint / build | Playwright + axe | run_all --offline | check_numbers | Headline diff |
|---|---|---|---|---|---|---|---|
| earlier run, `main` 5fac1c1 | – | 796 passed, 5 skipped | ✓ ✓ ✓ | 51 passed, 1 skipped | ✓ | ✓ | – |
| + #29 (merged since) | clean | 796 passed | ✓ ✓ ✓ | 51 passed | ✓ | ✓ | none |
| **`main` 4ba42ff** (base) | – | 904 passed, 5 skipped, 1 xfailed | ✓ ✓ ✓ | 78 passed, 1 failed*, 3 skipped; axe 0 serious/critical | ✓ | ✓ | – |
| + #46 (merged since) | clean | 904 passed | ✓ ✓ ✓ | 79 passed, 3 skipped | ✓ | ✓ | none |
| + #40 | clean | 904 passed | ✓ ✓ ✓ | 79 passed, 3 skipped | ✓ | ✓ | none |
| + #44, #35, #48, #39, #19, #26, then the conflicting ones | running | | | | | | |

\* a browser-launch flake (`browserType.launch: Target page… closed` after 1 ms, while a second build ran on the same
machine); the same specs passed on the next steps.

## 4. #45: does the packet state the application window?

Owner: Anish's commit (`fix/packet-240-days`), no session claims it in SESSIONS.md. Checked:
- `backend/packet.py` `WINDOW_TEXT` has EN and ES; the Deadline section uses the policy's own window only when it was
  read with a verified quote and confidence ≥ 0.8, else the federal 240-day line citing 26 CFR 1.501(r)-1(b)(3).
- **G3 C4 ("mentions the application window"), BillBack, offline re-score** (`python -m eval.chatbot_vs_billback
  --offline`, saved transcripts, no API call): **0/10 on #39 alone → 10/10 on `main` + #45 + #39** (trial merge;
  `main` + #45 conflicted only on two adjacent new keyword arguments, both kept). Chatbot arms unchanged: chatbot alone
  4/2/4, chatbot + policy PDF 10/10/10. pytest on that trial merge: 920 passed, 5 skipped, 1 xfailed.
- Both are code-scored; G3's person scoring is still `TODO` (Anish), so **no G3 number goes in the video yet**.

## 5. #32 vs #37: one IRS source of truth

**Recommendation: #37's `backend/irs_estimates.py` + `data/irs/` (merged) is the source of truth. Don't merge #32's
`schedule_h_batch.py` / `POST /api/policy/estimate` as a second path.** Evidence (`python scripts/irs_compare_pr32.py`,
output `eval/results/irs_compare_pr32.json`, on #32's own 8 states WI CO MN IA MT NE ND SD, 492 CMS non-profit hospitals):

| | #32 (ProPublica, 8 states) | #37 (IRS e-file, nationwide) |
|---|---|---|
| Hospitals with an estimate | 164 | **317** |
| Both have one | 144: **142 identical limits**, 2 differ | |
| Only this one has one | 20 | 173 |
| Coverage | 8 states | 3,772 facilities, 2,105 CMS hospitals linked |
| Wired | `POST /api/policy/estimate` behind `IRS_ESTIMATES=1` | `estimate_for_cms()` (read-only, no network) |

Keep from #32 as a cross-check only: its **20 hospitals #37 lacks** (all listed in the JSON) and the **2
disagreements** (MN: CCN 241301, #32 EIN 411842965 says 100/240 vs #37's Lakewood Health Center 200/400; CCN 241377,
#32 says 275/– vs #37's St Francis Medical Center 200/400; different EINs, so one side matched the wrong filer). Week-2
and B: check those 2 by hand; if #32's rule finds real extra filers, feed them to `scripts/irs/link_irs_to_cms.py`.

## 6. Deploy status

| | Status |
|---|---|
| Live site | `billback-ten.vercel.app` still serves the **old EvoHacks build** (cached ≈ 44 h; `/trust`, `/navigators` 404) |
| Baseline smoke test (old build) | 5 PASS · 5 FAIL · 4 WARN (`eval/results/smoke_live_baseline.json`, on #48) |
| Runbook | `docs/DEPLOY.md` on #48 |
| Production CSP check (local `next build` + `next start`) | 41 passed, **0 CSP violations**; only the 6 `/states` specs fail, as expected with `/states` hidden |
| Function size | ≈ 205 MB of the 500 MB Python limit |
| After the deploy | `make smoke URL=…`, header grade (S3 TODO), Lighthouse → `eval/results/lighthouse.json` |

## 7. People queue (R3: PR #50)

`python scripts/people_queue.py` → `docs/PEOPLE_QUEUE.md` (17 tasks; done/not done read from the files). The spot
checks and the stopwatch have keyboard pages: `.venv/bin/python scripts/review_serve.py` → http://127.0.0.1:8766/.
Top of the queue (minutes are estimates; basis in the doc):

| # | Who | Task | Rubric | Minutes | Done |
|---|---|---|---|---|---|
| 1 | B | Policy answer key: `.venv/bin/python -m eval.verify_serve` → http://127.0.0.1:8765/eval/verify/ | A3 (8 pts) | ≈ 26–34 | 0/102 |
| 2 | B, A, C | Stopwatch, 3 people × 3 policies (`/timer`) | V2 (5 pts) | ≈ 10 a policy | 0/9 |
| 3 | B | Re-check the 10 household expectations; decide E2E-10 | A3 | ≈ 15 | 0/1 |
| 4 | Anish | G3 chatbot person scoring (after #39) | pitch, A3 | ≈ 30 | not started |
| 5 | A | Live-mode hand check (16 fields) | R2 | ≈ 10 | 0/16 |
| 6 | A, B | IRS ↔ CMS link spot check (30) | G1 claim | ≈ 10 | 0/30 |
| 7 | B | Bulk-read spot check (20) | G2 claim | ≈ 20 | 0/20 |

## 8. Final checks (R4, Wed after the last merge, again Thu)

Not run yet.
