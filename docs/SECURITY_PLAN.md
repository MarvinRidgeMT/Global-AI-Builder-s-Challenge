# Security & trust plan (session 3: S1–S6 + U1)

Written Mon Nov 23, 2026 after reading `main` at `5942d24`. Freeze: **Wed Nov 25, 11:59pm ET**. One branch and one PR per
item (`sec/<item>`), each rebased on `origin/main`; Anish merges. The order below is the cut order.

Baseline on `main`: `pytest -q` 415 passed, 5 skipped. Playwright + axe are **not on `main`** (they arrive with PR #2,
which is open and conflicting); see "Playwright before PR #2" at the end.

## What `main` already has (extend, don't duplicate)

| Control | Where | Note |
|---|---|---|
| SSRF block on policy URLs | `backend/policy_reader/fetch.py` | non-global IPs refused |
| Request-size cap while streaming (413) | `backend/body_limit.py` | 25 MB + form overhead; uploads never spool to disk |
| Per-IP sliding-window limit | `backend/rate_limit.py` | only `policy_read` and `policy_manual`; **not** `/api/bill/read`; no `Retry-After` |
| Decompression-bomb cap | `backend/bill_reader/image_prep.py` | `Image.MAX_IMAGE_PIXELS = 60_000_000`; EXIF orientation applied, re-encoded to JPEG |
| Encrypted PDF refused | `backend/policy_reader/extract_text.py::_check_encryption` | live policy reads only; bills not checked |
| Bill values never logged | `backend/bill_reader/reader.py::_describe_invalid` | `from None` keeps values out of tracebacks |
| Model cost estimate | `backend/pricing.py` | the one price table |

## Items

| # | Item | Files | Tests | Proof | Video shot |
|---|---|---|---|---|---|
| **S1** | Hidden-instruction (prompt-injection) defenses | `backend/security/injection.py` (new: `scan_text`, `scan_pdf`, `visible_page_map`); `backend/prompts/policy_reader.md`, `bill_reader.md` (data-not-instructions rule); `backend/policy_reader/llm_clients.py` (document content wrapped in `<document>` data blocks); `backend/policy_reader/extract_text.py` (visible text only for the prompt and for quote grounding); `backend/policy_reader/grounding.py` + `backend/app.py` (`injection` in policy/bill responses; flagged fields → `needs_checking`, confidence capped); `frontend/components/flow/*` + `messages/{en,es}.json` (StatusBanner warning); `/states` entry | `backend/tests/test_injection.py` (one test per rule, EN + ES), `test_injection_effects.py` (flagged policy → every field needs checking; hidden-text quote fails grounding; flagged bill → every field to confirm) | 6 fictional trap PDFs in `backend/tests/fixtures/injection/` + `eval/results/injection_fixtures.json` (6/6 flagged, 0/N clean policies flagged) | upload the white-text trap → yellow warning, fields marked "please check" |
| **S2** | Verifiable receipts + decision record | `backend/decision.py` (new: rule that fired, versions, hashes); `backend/packet.py` ("How this was decided" block EN/ES, QR via ReportLab's built-in `reportlab.graphics.barcode.qr`, no new dependency; full SHA-256 in PDF metadata); `backend/app.py` (`decision` in `/api/eligibility`); `frontend/lib/decisionRecord.ts` + result screen link (JSON built in the browser, account number → last 4); `scripts/verify_decision.py` | `backend/tests/test_decision.py`, `test_packet_receipt.py` (block text + metadata hash + QR present, EN/ES), `test_verify_decision.py` (MATCH on a real record; MISMATCH when one input or the policy hash is changed); `frontend/lib/decisionRecord.test.mjs` (redaction) | a downloaded record → `python scripts/verify_decision.py record.json` prints **MATCH** | terminal: `verify_decision.py` → MATCH; PDF zoom on the QR block |
| **U1** | Evidence map | `frontend/components/flow/EvidenceMap.tsx` (ordered list, each node a disclosure button), result screen, `messages/{en,es}.json`, `/states` entry, reuses `/api/policy/page` (receipt) and S2's `decision.rule` | `frontend/tests/security-evidence-map.spec.ts` (Playwright: keyboard opens each node, 390px vertical, labels say "checked by code" / "you confirmed", never "verified" for a patient value; axe 0) | screenshot desktop + 390px | Run 1 "Likely free" → evidence map |
| **S3** | Security headers | `backend/security/headers.py` (FastAPI middleware), `frontend/next.config.ts` (`headers()`), `frontend/proxy.ts` (per-request CSP nonce for Next's inline scripts) | `backend/tests/test_security_headers.py` (`/api/health`), `frontend/tests/security-headers.spec.ts` (`/` headers, 0 CSP violations across the flow, PDF download, read-aloud) | header dump in the PR; `TODO(team, A)`: securityheaders.com / Mozilla Observatory grade on the live URL | — (write-up line) |
| **S4** | Abuse + cost protection | `backend/rate_limit.py` (extend: token bucket per IP, `Retry-After`, reusable `Depends(rate_limited("bill_read"))`); `backend/spend.py` (new: daily budget from token counts × `pricing.py`, `AI_KILL_SWITCH`); `backend/app.py` (`ai_paused` code → cached demo results + manual entry); `.env.example`; front-end StatusBanner text EN/ES | `backend/tests/test_rate_limit.py` (bucket, refill, `Retry-After`, per-IP), `test_spend_cap.py` (budget trips, kill switch, fallback to cached sample) | `/states` shows rate-limited + AI-paused banners | `/states` montage |
| **S5** | Upload hardening + data minimization | `backend/security/uploads.py` (new: magic-byte sniffing, metadata strip, page cap 30, encrypted / JavaScript / embedded-file PDFs refused); `backend/bill_reader/image_prep.py`, `reader.py`, `backend/app.py` | `backend/tests/test_uploads.py` (GPS-tagged fixture photo → bytes sent to the model have no EXIF/GPS; bomb refused; wrong magic refused; 31-page PDF refused; JS PDF refused), `test_privacy_logs.py` (full flow on fixtures at DEBUG, no extracted value/income/account/name/address in the log) | `eval/results/privacy_logs.json` | — (write-up line; Trust page via rubric session) |
| **S6** | `SECURITY.md`, threat model, privacy facts | `SECURITY.md`, `docs/THREAT_MODEL.md` (STRIDE table + Mermaid data flow), Anthropic API data-handling wording (official source, date checked, one short quote) | link check: every control in the table points at a file and a test that exist | — | write-up "Security" section |

## Decisions (and why)

- **Hidden text is removed before the model sees it, not just flagged.** The detector builds a visible-text page map from
  pdfplumber's characters (drops white/background-colored, < 3 pt, off-page and invisible-render-mode characters). That map
  feeds both the prompt and quote grounding, so a quote taken from hidden text cannot pass grounding. Scanned pages sent
  as a raw PDF can't be filtered; those still get the prompt hardening and the visible-text pattern scan.
- **A flag never changes a number on its own.** Flagged policy fields go to `needs_checking` with confidence capped at the
  existing review cap; a flagged bill sends every field to the patient. The rules engine is not touched.
- **QR codes use ReportLab's own barcode module** (already a dependency, BSD) instead of adding `segno`.
- **Decision record is built in the browser.** The server returns only what the result screen already has plus versions
  and hashes; nothing about the patient is stored or logged.
- **Rate limits are per instance** (in memory). On Vercel each warm instance has its own bucket; stated in code and docs.

## Coordination

- **PR #2 dependency:** the insurance-statement reader (S1, S5) and follow-up letters (S2) are done after PR #2 merges.
- **U5 (rubric session)** uses `backend.security.injection.scan_pdf / scan_text` and the six fixtures; the API is in
  `docs/SESSIONS.md` and is stable.
- **Engineering session** owns `requirements.in`; this plan adds no Python dependency. CSP and the reusable rate-limit
  dependency are documented in `docs/SESSIONS.md` for its CI and MCP/API work.

## Playwright before PR #2

`main` has no Playwright or axe. Front-end specs here use the same layout as PR #2 (`frontend/tests/*.spec.ts`,
`frontend/playwright.config.ts`, port 3002, projects `desktop` + `phone-390`). If PR #2 is still open when a front-end
PR is ready, that PR adds `@playwright/test` and `@axe-core/playwright` at PR #2's versions and a `playwright.config.ts`
identical to PR #2's, so whoever merges second keeps PR #2's copy of those files.

## TODO(team)

| Owner | What | Where |
|---|---|---|
| A | After deploying, run securityheaders.com or Mozilla Observatory on the live URL and paste the grade (don't invent one) | `SECURITY.md` |
| A | Confirm the Anthropic API data-handling wording before it goes into the README / Trust page | `docs/THREAT_MODEL.md` |
