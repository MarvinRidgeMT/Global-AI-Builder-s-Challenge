# Security

BillBack reads a hospital bill and a hospital's financial assistance policy, then fills in an application. The bill,
the patient's income and household are sensitive, and every document we read is untrusted. This file says how to
report a problem, what we do about each risk, and where the code and tests are. The threat model is in
[`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md).

## Reporting a vulnerability

Please don't open a public issue with details. Use GitHub's **Security → Report a vulnerability** form on this
repository. We aim to reply within 3 days.

`TODO(team, A)`: GitHub's private vulnerability reporting is **not enabled yet** (Settings → Code security →
Private vulnerability reporting). Turn it on before the repo goes public; until then, open an issue titled "security
contact" with no details and a maintainer will reach out.

BillBack never holds real patient data: the demo uses fictional bills and public hospital policies. Please test with
fictional documents only.

## What we do about each risk

Each control has code and a test. "PR" means the control is in review and lands when that PR merges.

| Risk | Control | Code | Test / proof |
|---|---|---|---|
| A document tells the AI what to answer (prompt injection, hidden text) | Plain-code detector for instruction phrases (EN + ES), white/background-colour, tiny, off-page and invisible PDF text, JavaScript and text annotations; readers use **visible text only**, so a quote from hidden text fails grounding; document text goes to the model as a delimited untrusted data block; a flagged bill, policy or insurance statement goes to the patient field by field. **S1, PR #23 (merged)** | [`backend/security/injection.py`](backend/security/injection.py), [`backend/prompts/`](backend/prompts/) | [`test_injection.py`](backend/tests/test_injection.py), [`test_injection_effects.py`](backend/tests/test_injection_effects.py), [`security-injection.spec.ts`](frontend/tests/security-injection.spec.ts); `eval/results/injection_fixtures.json`: traps 6/6 flagged, real documents 0/21 |
| The AI decides eligibility | It doesn't: the AI only extracts; plain code decides; under 0.8 confidence the patient confirms | [`billback/eligibility.py`](billback/eligibility.py), [`backend/policy_reader/validate.py`](backend/policy_reader/validate.py) | `backend/tests/test_rules_edges.py`, `test_grounding.py` |
| Someone can't check how a result was reached | "How this was decided" block with policy SHA-256, QR code to the policy, engine version and FPL year on every PDF; a decision record built in the browser; `scripts/verify_decision.py` re-runs the engine and prints MATCH / MISMATCH. **S2, PR #24 (merged)** | `backend/decision.py`, `backend/packet_receipt.py`, `scripts/verify_decision.py` | `test_decision.py`, `test_packet_receipt.py`, `test_verify_decision.py` |
| Cross-site scripting, clickjacking, data sent to other sites | Nonce-based Content-Security-Policy (`default-src 'self'`, `connect-src 'self'`, `frame-ancestors 'none'`, `object-src 'none'`), `nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, COOP, HSTS in production; the API sends `default-src 'none'`; the public API docs at `/api/docs` get their own narrow CSP (jsDelivr only, `frame-ancestors 'none'`); unhandled 500s carry the headers too. **S3, PR #22 (merged)** | `frontend/proxy.ts`, `frontend/lib/securityHeaders.ts`, `backend/security/headers.py` | `test_security_headers.py`, `security-headers.spec.ts` (fails on any CSP violation) |
| Cost abuse of the public demo | Per-IP token bucket on every AI endpoint (bill, insurance statement, policy reads; 10 per 10 min) with 429 + `Retry-After`; a daily AI budget (`DAILY_AI_BUDGET_USD`, default $5, reserved before each call and settled from real token counts) and `AI_KILL_SWITCH=1` return `ai_paused` before any model call, while the sample bill, saved policies and typing the details in keep working. **S4, PR #28** | `backend/rate_limit.py`, `backend/spend.py` | `test_rate_limit.py`, `test_spend_cap.py`, `security-abuse.spec.ts` |
| Server-side request forgery through a policy link | Only `http`/`https` on ports 80/443; every resolved address must be public (`ip.is_global`); the connection goes to the IP that was checked (no DNS rebinding); redirects are followed by hand and every hop is re-checked; size and time caps | [`backend/policy_reader/fetch.py`](backend/policy_reader/fetch.py) | `test_fetch_and_api.py::test_fetch_blocks_private_and_non_http` (127.0.0.1, localhost, 169.254.169.254, `file://`, `ftp://`) |
| Malicious or oversized uploads | Type from the file's bytes, not its name; EXIF/GPS and PDF metadata stripped before anything goes to the model; decompression-bomb cap; 30-page cap; locked, JavaScript and (on bills) attachment PDFs refused; 25 MB request cap while streaming, never spooled to disk. **S5, PR #18** | `backend/security/uploads.py`, [`backend/body_limit.py`](backend/body_limit.py), [`backend/bill_reader/image_prep.py`](backend/bill_reader/image_prep.py) | `test_uploads.py` |
| Patient data in logs | No bill value, income or account number is logged; pdfminer/pdfplumber/pypdf debug logging is pinned off (it printed bill text at DEBUG). **S5, PR #18** | `backend/security/log_policy.py` | `test_privacy_logs.py`; `eval/results/privacy_logs.json`: 0 patient values in 33 log records at DEBUG |
| Tampered or stale policy data | Every cached policy keeps its source URL, retrieval date and SHA-256; every rule quotes the policy and the quote is checked against the PDF text | [`backend/policy_reader/grounding.py`](backend/policy_reader/grounding.py), [`backend/policy_reader/cache.py`](backend/policy_reader/cache.py) | `test_grounding.py`, `test_policy_reader.py` |
| Leaked API key | Keys live in `.env` (gitignored) and Vercel environment variables; `.env.example` has none | [`.env.example`](.env.example) | — |

## What we keep

Nothing about the patient. Requests are processed in memory; bills and answers are not saved or logged, and there is no
analytics. A policy read live from a link is kept in memory for the session only. The decision record is built in the
browser.

The bill image (or text) and the policy text are sent to Anthropic's API so Claude can read them. Under Anthropic's
commercial terms, API data is not used to train models without the customer's express permission, and Anthropic
says it will "automatically delete inputs and outputs on our backend within 30 days"
([Anthropic Privacy Center](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data),
checked Nov 24, 2026). Details and exceptions are in [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md#anthropic-api-data-handling).

## Dependencies

- Python and npm dependencies are pinned (hashed Python pins and exact npm versions, engineering PR #20); `pip-audit`
  and `npm audit` run in CI (PR #15) along with CodeQL.
- No GPL dependencies (the repo is MIT). New packages go through `requirements.in` / the lockfile, owned by the
  engineering session (`docs/SESSIONS.md`).

## Deployment checklist

- `TODO(team, A)`: check how the deployed API sees client IPs. If `/api` reaches FastAPI through the Next.js rewrite,
  every visitor may share one rate-limit bucket. On Vercel set `RATE_LIMIT_CLIENT_IP_HEADER=x-vercel-forwarded-for`
  (Vercel sets that header itself; see `.env.example`), then confirm two devices get separate limits.
- `TODO(team, A)`: set a monthly spend limit in the Anthropic console as well; the in-app budget is per server instance.
- Build the front end with `BACKEND_URL` set: the rewrite is fixed at build time.

## Live headers grade

`TODO(team, A)`: after deploying, run [securityheaders.com](https://securityheaders.com) or
[Mozilla Observatory](https://developer.mozilla.org/en-US/observatory) on the live URL and paste the grade here. Not
measured yet.
