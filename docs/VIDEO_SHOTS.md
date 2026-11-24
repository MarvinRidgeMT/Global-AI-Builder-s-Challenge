# Video shots

Exact shots for the 2–4 minute video: what to open, what to click, what the screen shows, whether the data is live or
saved (cached), and the rubric box each shot earns. The full 3:55 shot list is built from the team's plan; this file
starts with the shots that are ready.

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
