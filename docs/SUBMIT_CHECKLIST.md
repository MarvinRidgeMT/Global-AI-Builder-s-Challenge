# Submit checklist: Global AI Builder's Challenge

Freeze **Wed Nov 25, 11:59pm ET** · docs polish Fri · submit **Sat Nov 28 by 1:00pm ET**. Tick a box only after you've
seen it work. Claude Code doesn't change repo visibility, deploy, post or submit; Anish and B do those.
(The root `SUBMIT_CHECKLIST.md` is the EvoHacks II one, kept as history.)

## Repo
- [ ] Repo public (Anish flips it: Settings → General → Change visibility).
- [ ] Key scan of the **full history** is clean: `git log -p --all | grep -nE "sk-ant-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}"` prints nothing, and `.env` was never committed (`git log --all -- .env` is empty).
- [ ] `.env.example` lists every variable the app reads (`ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `ANTHROPIC_EFFORT`, `LLM_PROVIDER`, `DEMO_CACHE_ONLY`, `BILL_CACHE_ONLY`, `LIVE_MODE`, `DEMO_TRIGGERS`; front end: `NEXT_PUBLIC_*`).
- [ ] Setup from a clean clone works: `git clone` into `/tmp`, follow the README "Run it locally" steps exactly, open the app, run one sample bill.
- [ ] `pytest -q`, `npx tsc --noEmit`, `npm run build`, the Playwright/axe suite and `python eval/run_all.py --offline` all pass on `main`.
- [ ] `python scripts/check_numbers.py` passes (every score, cost and timing in DEVPOST/README is in RESULTS or `eval/results/`).
- [ ] `python scripts/changes_since.py --write` run on the final `main`, so the dated list in DEVPOST is current.

## Demo
- [ ] The deployed demo works **logged out** (incognito): sample bill → result → packet, in English and Spanish.
- [ ] Demo triggers are **off** in production (`DEMO_TRIGGERS` unset, `NEXT_PUBLIC_DEMO_TRIGGERS` unset); `/states` 404s unless intended.

## Video
- [ ] 2–4 minutes, public on YouTube/Vimeo, embedding allowed, plays signed out.
- [ ] Every saved (cached) result is disclosed on screen and in the voice-over (`docs/VIDEO_SHOTS.md`, R1).
- [ ] Every number said or shown matches `docs/RESULTS.md`.

## Devpost
- [ ] The five required answers, the AI disclosure and "Built during the event" (`docs/DEVPOST.md`).
- [ ] Demo URL, video URL and code URL (`https://github.com/MarvinRidgeMT/Global-AI-Builder-s-Challenge`) filled in; no `TODO` left (`grep -n TODO docs/DEVPOST.md README.md`).
- [ ] All members on the Devpost roster, and **each** filled in the Participant Contact & Sponsor Opt-In form.
- [ ] Four category awards selected: Health & Wellness, Multimodal, Community Impact, Accessibility.
- [x] Organizers confirmed double submission (EvoHacks II project upgraded here) is OK.

## People-only items still open (from `docs/RUBRIC_PLAN.md`)
- [ ] B: verify the policy answer key (`python -m eval.verify_serve`) → re-run `run_all.py --offline`.
- [ ] B: re-check the 10 household expectations; decide E2E-10.
- [ ] A, B, C: stopwatch timings (`eval/manual_timing.csv`).
- [ ] A: hand-check the live-mode hospitals (`eval/results/live_mode_check.csv`); approve the "Why Claude Sonnet 5.5" wording.
- [ ] All: the team's own build-weekend story in `docs/AI_DEV_LOG.md`.
- [ ] C: screen-reader pass; record the shots.
