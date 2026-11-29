# Video shots (3:55)

Exact shots for the 2–4 minute video. For each: setup, clicks, what the screen shows, whether the data is **live** or
**saved** (cached), and the rubric box it earns. Judges score only the video and the Devpost text, one box at a time:
a box that isn't shown scores 0. Timings are the proposal in `docs/RUBRIC_PLAN.md`; C owns the final cut.

**Honesty rule (R1):** if a shot uses saved results, the screen says so (the "saved results" badge) *and* the voice-over does. Never imply a saved result was read live.

## Setup

| | |
|---|---|
| Backend (saved readings, demo mode) | `DEMO_CACHE_ONLY=1 BILL_CACHE_ONLY=1 DEMO_TRIGGERS=1 .venv/bin/uvicorn backend.app:app --port 8000` |
| Backend (live shots: live mode, a fresh bill read) | `LIVE_MODE=1 DEMO_TRIGGERS=1 .venv/bin/uvicorn backend.app:app --port 8000` (needs `ANTHROPIC_API_KEY`) |
| Front end | `NEXT_PUBLIC_DEMO_TRIGGERS=1 NEXT_PUBLIC_SHOW_STATES=1 npm --prefix frontend run dev` |
| Screen | 1440×900 browser, 125% zoom for legibility; phone shots at 390×844 |

## Shot list

| Time | Shot | Setup / clicks | Screen shows | Live or saved | Boxes |
|---|---|---|---|---|---|
| 0:00–0:15 | Hook | Home page; voice-over with one verified fact (`docs/research/week2-facts.md`) | Headline, "You may not owe this bill" | — | V1 |
| 0:15–0:45 | Run 1 (EN) | Try a sample bill → confirm fields → household 2, $20,000 → result → Download application | "Likely free", the policy's own sentence + page, packet PDF | Bill and policy **saved** (say so); rules engine live | R2 ordinary, A2, D1 |
| 0:45–1:10 | Run 2 (ES) | Switch to Español → "Try sample 2" (other hospital, other household) → slider | "Probablemente con descuento", Spanish packet with the account number | Saved readings: the "Using saved results for speed (demo mode)" badge is on screen; say it too | R2 ordinary #2, D3, Accessibility |
| 1:10–1:40 | Live mode, unseen hospital | "My hospital isn't listed" → paste `https://stcharleshealthcare.org/patients/billing-and-insurance/patient-financial-assistance` → rules → household → result → packet | Rules with quote + page; the split-screen review view; "Hand-checked by the team: x/6" chip | **Live** (~9 s, ~$0.05) | R2 demanding, A2, A3. Until A fills `eval/results/live_mode_check.csv` and runs `python scripts/hand_check_json.py`, the chip says "not yet checked". |
| 1:40–1:55 | Insurance mode | Upload `frontend/public/samples/eob-discrepancy.pdf` | The billing difference found | per PR #2 | Health & Wellness, Multimodal |
| 1:55–2:10 | Messy bill | from the week-2 session | multi-page / mixed documents sorted | per week-2 | R2, Multimodal |
| 2:10–2:20 | Failure 1: blurry photo | Check my bill → Demo tools → "Try a blurry photo" (real `bill_12_very_blurry` fixture) | Warning banner: photo too blurry → *Retake* or *Enter by hand*, pre-filled | Real quality check (plain code, no AI); works in the saved-results setup too | R3 |
| 2:20–2:30 | Failure 2: AI down | Open `/?simulate=ai_down` → Try sample 2 | ~3 s of retries, then "The bill reader is busy" → *Try again* / *Enter by hand*; fields already read are kept | Real retry path; the outage is simulated and the voice-over says so | R3 |
| 2:30–2:50 | Easy-read, "not listed", search | Easy-read toggle; search a hospital we don't have → how to find the policy, phone, Dollar For | Plain-language result; never a dead end | — | V3, D2, Accessibility, Community Impact |
| 2:50–3:05 | Benchmark card | Open `docs/img/benchmark.png` full screen | AI 57/60 vs OCR 37/60 by photo condition; 0 vs 15 wrong values; policy limits: agreement, accuracy pending | From `eval/results/*.json` | A1 |
| 3:05–3:20 | Results slide | The summary table at the top of `docs/RESULTS.md` | Every headline number, "pending" where a person hasn't checked | From `eval/results/*.json` | A3, R2 repeat, V2, A2 |
| 3:20–3:35 | A4 script | see below | ✗ FAIL before the fix, ✓ PASS after | Live (real commits, real test) | A4 |
| 3:35–3:55 | Limits + disclosure | README "Limits" | The blurry-photo miss, "likely, not a guarantee", what is stored; "some results in this video were saved readings" | — | R1, A3 |

## A4: AI-written code, checked by a test (3:20–3:35, 15 s)

| | |
|---|---|
| Box | A4 (human-checked AI development) |
| Live or saved | Live: real commits, real test run; no model call, no network |
| Setup | Terminal ~100 columns wide, dark theme, font 18 pt+. From the repo root, once: `git fetch origin` |
| Command | `PYTHON=.venv/bin/python scripts/a4_demo.sh` |
| Screen | Title, the bug in one line, who found it, then **1. Code before the fix ✗ FAIL** ("the scorer says the two addresses match") and **2. Code after the fix ✓ PASS**. Runs in under 2 seconds. |
| Voice-over | "Our eval scorer was written with AI. A separate review agent caught that it counted a wrong street number as right. Here's the test failing on the old code, and passing on the fix. It's one of 14 checked entries in our AI dev log." |
| Backup | `scripts/a4_demo.sh ocr-money` (entry 12: the OCR baseline crashing on money split across lines) |

## Engineering shots (from the engineering session; C picks what fits the cut)

| Shot | Setup / clicks | Screen shows | Live or saved | Boxes |
|---|---|---|---|---|
| Green CI on a PR (3 s) | Open any engineering PR (e.g. #15) → scroll to the checks box | `backend`, `frontend` (incl. Playwright + axe), `evals`, `security`, CodeQL ×2, all green | Live CI run | A3, A4 (tested infrastructure) |
| Property tests (5 s) | Terminal: `python eval/engine_properties.py` | "2236 cases across 7 properties, 1 failing (0 unexpected)"; the known failure is the one reported to B | Live, plain code (no AI, no network) | A2, A3 |
| Batch table filling (8 s) | Navigator mode ("I'm helping someone else") → Check my bill → **Check several bills at once** → **Try a batch (8 sample bills)** | Rows go Waiting → Reading… → Read two at a time; hospital, deadline, fields to confirm, insured-patients flag fill in; then **Review** one row → result → back to the table → **Download everything** (one ZIP) | Bills are **saved** readings in demo mode (say so); matching, deadlines and the rules engine run live | Community Impact (caseworkers), V2, D2 |
| Blurry photo caught before upload (5 s) | Check my bill → choose `eval/data/bills/bill_12_very_blurry.jpg` | "This photo looks blurry" appears at once with **Retake the photo** / **Use this photo anyway**; the network panel shows nothing sent | Live, plain code in the browser (no AI, nothing uploaded) | R3, Accessibility |

## Map shot (from the map redesign session)

Map: click California → panel → zoom → dot → back to the full map. (Home page, scroll to "Same bill, very different
rules". Click California: the map glides left and the panel lists its three policies and the state law. Click
**See hospitals on the map** or California again: it zooms in. Click the Fremont dot: that policy's limits and time to
apply. **Back** twice, or Escape twice, returns to the full map. Limits are live from `/api/hospitals`; counts are from
`frontend/lib/map_data.json`.)

## Ask-for-help shot (Sparkathon)

Ask someone to help me: phone (390×844), home page → scroll past "How it works" → tap **Ask someone to help me** → the
ready message (switch it to Español) → **Share…** (or **Send as a text**) → on the second phone, open the link: BillBack
starts with "I'm helping someone else" on. (No bill needed and no backend call: the message holds only the link, and
`?helper=1` is gone from the address bar once the page has opened. Voice-over: "If you're the one with the bill, tap
'Ask someone to help me' to send a family member or friend a ready message.")
