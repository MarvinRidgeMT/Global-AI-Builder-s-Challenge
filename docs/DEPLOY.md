# Deploy runbook: the new repo on Vercel

**For:** Anish (deploys are a person's job; Claude Code never deploys to production).
**Goal:** `MarvinRidgeMT/Global-AI-Builder-s-Challenge` live in under 15 minutes, behaving like local.
**Written:** Tue Nov 24, 2026 by session 7 (release captain). Every Vercel step below was checked against the docs
linked next to it on that date. Owner of this file: session 7; living status is in [RELEASE.md](RELEASE.md).

## How BillBack is deployed (two Vercel projects)

```
browser ──> FRONT END project (root: frontend/, Next.js)      e.g. billback-ten.vercel.app
              │  pages + proxy.ts (per-request CSP nonce)
              └─ /api/* rewrite (next.config.ts, BACKEND_URL) ──> BACKEND project (root: repo root, Python)
                                                                   api/index.py = backend.app (FastAPI)
                                                                   vercel.json: maxDuration, includeFiles
```

This is how the EvoHacks build was deployed (commit `2e66259`: `vercel.json`, `api/index.py`, `.vercelignore`,
`frontend/vercel.json`, both projects created with the Vercel CLI, not connected to Git). The live site today
(`billback-ten.vercel.app`) still serves that build; baseline: [`eval/results/smoke_live_baseline.json`](../eval/results/smoke_live_baseline.json).

## Before you start (2 min)

1. You need: owner access to the **Vercel account that holds the two projects** (whoever ran `vercel` on Nov 22),
   and owner (or Write+) access to the `MarvinRidgeMT` GitHub org.
2. Merge everything you want live first; the deploy builds `main`.
3. Decide two things (recommendations in bold):
   - **Sample bill in production:** today, without `BILL_CACHE_ONLY=1`, the sample bill is sent to the model on
     every click (≈ $0.01, and no "saved result" badge). `BILL_CACHE_ONLY=1` makes it free and badged but then
     **only** the sample bills can be read. **Recommendation: leave it `0` and have the backend serve the known
     sample bills from the cache first (a ~10-line change in `bill_read`, owner A); until then the spend cap holds
     the cost.** See RELEASE.md → Decisions.
   - **`/states` in production:** **hidden** (leave `NEXT_PUBLIC_SHOW_STATES` unset). Note: it shows the
     "not found" page but answers HTTP 200 (streamed render), not 404. Harmless; it is `noindex`.

## Option A (recommended): connect the existing projects to the new repo, keep `billback-ten.vercel.app`

Do this once per project: first the **backend**, then the **front end**.

1. Vercel → the project → **Settings → Git** → connect `MarvinRidgeMT/Global-AI-Builder-s-Challenge`.
   If the repo isn't listed, the Vercel GitHub App isn't installed on the org: install it there; a non-owner's
   request goes to the org owners for approval ([docs](https://vercel.com/docs/git/vercel-for-github)).
2. **Settings → Build and Deployment** ([docs](https://vercel.com/docs/builds/configure-a-build)):
   | | Backend project | Front-end project |
   |---|---|---|
   | Framework Preset | Other | Next.js |
   | Root Directory | (empty: repo root) | `frontend` |
   | Build / Install command | default | default (`npm install`, `next build`) |
   | Include files outside the root directory | n/a | off (the front end needs nothing outside `frontend/`) |
3. **Settings → Environments → Production → Branch Tracking:** `main`
   ([docs](https://vercel.com/docs/git#customizing-the-production-branch)).
4. **Settings → Functions → Fluid Compute: on** (backend project). Needed for `maxDuration: 180`; without it Hobby
   caps functions at 60 s and the build is refused. On by default only for projects created after Apr 23, 2025
   ([docs](https://vercel.com/docs/fluid-compute)), so check it on these.
5. **Settings → Environment Variables:** the table below. Names only here; values come from `.env` / the
   Anthropic console. Set them **before** the first Git deploy (`BACKEND_URL` is baked into the front-end build).
6. **Settings → Deployment Protection → Standard Protection** on both projects (all plans; protects preview URLs,
   not production; [docs](https://vercel.com/docs/deployment-protection)). Then `BACKEND_URL` must be the backend's
   **production** domain (e.g. `https://billback-api.vercel.app`), never a `-<hash>.vercel.app` deployment URL.
7. **Deployments → Redeploy** the latest `main` (backend first, then front end), or push any commit to `main`.
8. Run the checks under "After the deploy".

## Option B: two new projects (new URLs)

Vercel → **Add New… → Project** → import `MarvinRidgeMT/Global-AI-Builder-s-Challenge` twice
([docs](https://vercel.com/docs/git)): once with Root Directory empty and preset Other (name it `billback-api`),
once with Root Directory `frontend` and preset Next.js. Then steps 3–8 of option A. Put the new front-end URL in
`docs/DEVPOST.md` and the README.

## Option C (fallback if the GitHub App approval is slow): CLI deploy of a clean `main`

No Git connection needed; same two projects. The Vercel CLI isn't installed on Anish's Mac, so use `npx`:

```bash
git clone https://github.com/MarvinRidgeMT/Global-AI-Builder-s-Challenge /tmp/bb-deploy-clean
```
```bash
cd /tmp/bb-deploy-clean && npx vercel@latest link && npx vercel@latest --prod
```
```bash
cd /tmp/bb-deploy-clean/frontend && npx vercel@latest link && npx vercel@latest --prod
```

`link` asks which project; pick the backend for the repo root and the front end for `frontend/`. `.vercelignore`
keeps `frontend/`, `docs/`, `sample_bills/` and `.env*` out of the backend upload. A CLI deploy has no Git SHA, so
the smoke test's "version / commit" check says WARN (the decision record shows the fixed engine version instead).

## Environment variables

Generated from the code by `python scripts/env_audit.py --markdown` (it fails CI if the code reads a variable
that isn't in `.env.example` / `frontend/.env.example`). "decide" = the choice above; "unset" = must not be set.

| Variable | Project | Production | Preview | Local | Secret | Note |
|---|---|---|---|---|---|---|
| `AI_KILL_SWITCH` | backend | unset | optional | optional | no | 1 = AI reads off now |
| `ANTHROPIC_API_KEY` | backend | set | set (or unset: cache only) | optional | **yes** | backend project only |
| `ANTHROPIC_EFFORT` | backend | optional | optional | optional | no | default medium |
| `ANTHROPIC_MODEL` | backend | optional | optional | optional | no | default claude-sonnet-5-5 |
| `BACKEND_URL` | frontend | set | set | optional | no | front-end project; baked in at build time |
| `BILLBACK_ENV` | backend | unset | unset | optional | no | production headers off Vercel; Vercel uses VERCEL_ENV |
| `BILL_CACHE_ONLY` | backend | decide | 1 | optional | no | 1 = only the sample bills (no model call at all) |
| `BULK_BUDGET_USD` | backend | unset | unset | optional | no | local eval script only (scripts/bulk), default 15 |
| `CITATIONS_BUDGET_USD` | backend | unset | unset | optional | no | local eval script only (eval/citations_check), default 5 |
| `DAILY_AI_BUDGET_USD` | backend | set | set | optional | no | default 5.00 per instance per UTC day |
| `DEMO_CACHE_ONLY` | backend | decide | 1 | optional | no | 1 = policies only from cache |
| `DEMO_TRIGGERS` | backend | unset | unset | optional | no | must be unset in production |
| `GEMINI_API_KEY` | backend | unset | unset | optional | **yes** | only with LLM_PROVIDER=gemini |
| `GEMINI_MODEL` | backend | unset | unset | optional | no | only with LLM_PROVIDER=gemini |
| `LIVE_MODE` | backend | optional | optional | optional | no | 0 = no reading a policy from a URL |
| `LLM_PROVIDER` | backend | optional | optional | optional | no | default anthropic |
| `NEXT_PUBLIC_DEMO_MODE` | frontend | decide | optional | optional | no | front end; 1 = labeled sample if the API is down |
| `NEXT_PUBLIC_DEMO_TRIGGERS` | frontend | unset | unset | optional | no | front end; must be unset in production |
| `NEXT_PUBLIC_SHOW_STATES` | frontend | unset | optional | optional | no | front end; must be unset in production |
| `OCR_SECOND_OPINION` | backend | unset | unset | optional | no | needs the tesseract binary: off on Vercel |
| `PRICE_IN_PER_M` | backend | unset | unset | optional | no | cost-estimate override |
| `PRICE_OUT_PER_M` | backend | unset | unset | optional | no | cost-estimate override |
| `RATE_LIMIT_CLIENT_IP_HEADER` | backend | set | set | unset | no | x-vercel-forwarded-for on Vercel |

Platform-set, never by hand: `VERCEL_ENV`, `VERCEL_GIT_COMMIT_SHA`, `NODE_ENV`.

**Previews:** every PR push builds a preview of both projects. Give the **Preview** environment no
`ANTHROPIC_API_KEY` and `BILL_CACHE_ONLY=1`, `DEMO_CACHE_ONLY=1`, so previews never spend. A preview front end
calls the backend named in its `BACKEND_URL` (the production API unless you set a Preview value).

**Anthropic console:** set a monthly spend limit (S4's `TODO(team, A)`): `DAILY_AI_BUDGET_USD` is per warm
instance, so it is not a hard total.

## Limits checked (Vercel docs, Nov 24, 2026)

| What | Ours | Vercel limit | Source |
|---|---|---|---|
| Python function bundle | ≈ 205 MB: 193 MB of pinned packages (measured: `pip install --target` of `requirements.txt` for Linux x86-64, Python 3.12) + ≈ 10 MB `cache/`, `data/`, `backend/prompts` (all open PRs merged) | 500 MB uncompressed (Python) | [functions/runtimes/python](https://vercel.com/docs/functions/runtimes/python) |
| Max duration | live policy read worst case: 45 s fetch (`FETCH_DEADLINE_S`) + 120 s model budget (`POLICY_TOTAL_TIMEOUT_S`) = 165 s, so `maxDuration` **60 → 180** (this PR; a test keeps it above the worst case) | Hobby 300 s, Pro 800 s with Fluid compute | [functions/limitations](https://vercel.com/docs/functions/limitations) |
| Memory | live-PDF store capped at 150 MB (PR #41) + app | 2 GB default | same |
| Request body | the app accepts bills ≤ 15 MB (`MAX_BILL_BYTES`), policies ≤ 25 MB; **anything over 4.5 MB never reaches it** (measured on the live site: 4 MB → the app's own 400, 5 MB → Vercel's plain-text `413 FUNCTION_PAYLOAD_TOO_LARGE`). Phone photos are often 3–8 MB: the front end should shrink photos before upload. Request in RELEASE.md. | 4.5 MB (20 MiB beta needs Pro + 4 GB) | same |
| Response body | packet PDFs ≈ 4–10 KB, navigator ZIP small | 4.5 MB | same |
| Python version | CI uses 3.12 | 3.12 default (3.13, 3.14 available) | runtimes/python |

Not verified from the docs: the timeout of the front end's **external rewrite** to the backend (the rewrites page
gives none). A live policy read (8–40 s measured, `eval/results/live_mode_check.json`) should be well inside it;
the post-deploy check below measures one.

Things that are **per instance** on serverless (fine for a demo, worth knowing): the rate-limit buckets, the daily
spend total, the live-session policy store (a live policy read on one instance may be missing on another; the UI
then asks again).

## Rate limits behind the rewrite (S4's open TODO)

Vercel's external rewrites forward the visitor's IP in `x-forwarded-for` / `x-real-ip`
([rewrites docs](https://vercel.com/docs/rewrites), "Identifying the visitor at your origin"). Whether the backend
project then sees the visitor or the front end's proxy in `x-vercel-forwarded-for` is not documented. Check after
deploying: run `make smoke URL=<front end>` from your laptop (it ends in a 429), then **from a phone hotspot**
open the app and use "type it in" on the policy step. If the phone is refused right away, every visitor shares one
bucket: set `RATE_LIMIT_CLIENT_IP_HEADER=x-real-ip` on the backend instead and redeploy.

## After the deploy (5 min)

```bash
make smoke URL=https://billback-ten.vercel.app
```

Expect PASS for health, home page (nonce on every script), page + API headers (CSP, HSTS, nosniff, referrer,
permissions, DENY), sample bill (PASS if served from the cache, WARN if read live: see the decision above),
hospital match, eligibility with `cached=saved_policy`, both packet PDFs, version (a Git SHA on Options A/B),
`/trust` and `/navigators` (once merged), rate limit (429 with `Retry-After`). It writes
`eval/results/smoke_live.json`; send it to session 7. Then, in a browser **signed out / incognito**: sample bill →
result → packet in English, then Español. Then paste the grade from
[securityheaders.com](https://securityheaders.com) or [Mozilla Observatory](https://developer.mozilla.org/en-US/observatory)
into RELEASE.md (S3's TODO); session 7 runs Lighthouse and saves `eval/results/lighthouse.json`.

## Roll back

**Deployments** (or the Production Deployment tile) → **Instant Rollback** → pick the previous production
deployment → Confirm ([docs](https://vercel.com/docs/instant-rollback)). On Hobby you can roll back only to the
**immediately previous** deployment; after Option A that is the old EvoHacks build. Roll back **both** projects
together (a new front end may call API fields an old backend lacks). Rollback doesn't change environment variables,
and it turns off auto-assigning production domains until you **promote** again (`vercel promote <url>` or the
dashboard's Promote).
