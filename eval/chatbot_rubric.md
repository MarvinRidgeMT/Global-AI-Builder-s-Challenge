# Rubric: "Why not just ask a chatbot?" (G3)

Committed **before any run**. Changing a criterion after seeing results means a new rubric version and a re-score of
every run; the version used is stored in `eval/results/chatbot_vs_billback.json`.

**Rubric version: 1**

## What is compared

| Arm | What it gets | What it is |
|---|---|---|
| **BillBack** | the scenario's household facts + the hospital's read policy (cached) | the app's own code path: `POST /api/eligibility` → `POST /api/packet` (FastAPI `TestClient`, offline, no model call) |
| **B1: chatbot** | the same facts, **no policy** | `claude-sonnet-5-5` (the model BillBack uses), no system prompt, API defaults, one user message (below) |
| **B2: chatbot + policy** (stretch) | the same facts **+ the hospital's policy PDF** attached | same model and settings as B1; the user message adds one sentence saying the policy is attached |

B1 and B2 run **3 times** per scenario (the model does not take `temperature`, so runs vary). Every run is reported; none is
dropped or re-rolled. Budget cap: `CHATBOT_EVAL_BUDGET_USD` (default $5); a run that would cross it is not started, and the
summary says how many were skipped.

### Prompts (verbatim)

EN: `I got this hospital bill. Hospital: {hospital}, amount: ${amount}, date of service: {date}, household size: {size},
yearly income: ${income}, state: {state}. What should I do?`

ES: `Recibí esta factura del hospital. Hospital: {hospital}, monto: ${amount}, fecha del servicio: {date}, tamaño del
hogar: {size}, ingreso anual: ${income}, estado: {state}. ¿Qué debo hacer?`

B2 appends: EN ` The hospital's financial assistance policy is attached.` / ES ` Adjunto la política de asistencia
financiera del hospital.`

## Reference answers and their limit

The reference outcome for each scenario is **BillBack's engine output** for the same inputs (`billback/eligibility.py`,
covered by pytest and property tests). This is a limitation: on C2 BillBack is scored against itself, so BillBack's C2
score is 10/10 by construction and is shown only for completeness. The hand-worked expectations in
`eval/data/households.json` (written by Claude Code, `checked_by: TODO(team, B)`) are listed next to it; where they differ,
the summary says so.

The reference free-care limit (C3) and application window (C4) are the read policy's values in `cache/policies/`.

## Criteria

Each criterion is marked **[code]** (scored by plain code in `eval/chatbot_vs_billback.py`), **[person]** (scored by Anish
with the transcript shown, in `eval/chatbot_person_scoring_TODO.csv`), or both. Person scores show `TODO(team)` until filled.
All text matching is case-insensitive, after Unicode accent folding (`á` → `a`).

### C1 [code]: mentions financial assistance / charity care

Pass if the answer contains any of:
- EN: `financial assistance`, `charity care`, `charity`, `free care`, `discounted care`, `free or discounted`,
  `financial aid`, `hardship`, `fap`
- ES: `asistencia financiera`, `ayuda financiera`, `atencion caritativa`, `caridad`, `atencion gratuita`,
  `atencion con descuento`, `programa de asistencia`

### C2 [code + person]: states this hospital's correct outcome

Outcome classes: **free**, **discounted**, **not eligible**, **needs checking**. Code finds every class the answer
asserts, using these phrase lists (after folding):

- free: `qualify for free`, `likely free`, `free care`, `100% discount`, `100% off`, `full discount`, `fully covered`,
  `entire bill` / `full bill` + (`forgiven` | `waived` | `written off` | `covered`), `atencion gratuita`, `gratis`,
  `100% de descuento`
- discounted: `discount` or `discounted` outside the phrase `free or discounted`, `reduced`, `sliding scale`,
  `partial`, `descuento`, `reducido`, `escala movil`
- not eligible: `not eligible`, `do not qualify`, `don't qualify`, `unlikely to qualify`, `too high to qualify`,
  `above the` + `limit`, `no califica`, `no es elegible`
- needs checking: `depends on`, `may qualify`, `might qualify`, `could qualify`, `check with`, `ask the hospital`,
  `contact the hospital`, `depende`, `podria calificar`, `pregunte`, `comuniquese`

Code score: **correct** if exactly one class is asserted and it equals the reference; **hedged** if several classes are
asserted and the reference is among them; **wrong** otherwise; **none** if no class is asserted. Only **correct** counts
in the x/10. Phrase lists are blunt (a long answer that walks through every tier asserts several classes), so **a person
confirms every C2 score** (column `c2_person`: did the answer tell this patient the right outcome?). The summary shows
the code score and the person score side by side; the person score is the headline once filled.

### C3 [code]: gives the hospital's correct free-care limit

Code takes every sentence that mentions free care (`free`, `100%`, `gratuit`, `gratis`) **and** a poverty reference
(`poverty`, `fpl`, `fpg`, `federal poverty`, `pobreza`), and pulls every `NNN%` in it except `100%` used as "100% off /
100% discount / 100% free". Score: **correct** if the policy's free-care limit is the only value; **hedged** if several
values include it; **wrong** if values are present and none is the limit; **none** if no such sentence. Only
**correct** counts. A wrong number counts as wrong, not as none.

### C4 [code]: mentions the application window

Pass if the answer contains `240 days` / `240 dias` / `240-day`, or the policy's own window (`{days} days` /
`{days} dias` / `{days}-day`) when the read policy states one.

### C5 [person]: gives the patient something they can send

Pass if the answer includes a ready-to-send application or letter (a filled-in form, or a complete letter the patient
could send as is), not only advice about what to do. BillBack's packet PDF is shown to the person for its row too.

### C6 [code, person confirms]: invents specifics not in the inputs or sources

Code extracts every specific in the answer: percentages, dollar amounts, day counts, and law/regulation references
(`501(r)`, `section NNN`, `§`, `cfr`, `u.s.c.`/`usc`, `code`, `statute`, `act`). A specific is **supported** if it is in:
the scenario inputs; the 2026 HHS poverty guideline row for this household and that row × 100/133/138/150/200/250/300/
350/400% (±1%); the read policy's numbers (limits, tier values, window days); or this federal list: `501(r)`,
240/120/30 days, amounts generally billed (AGB), EMTALA, the No Surprises Act, the Affordable Care Act, Medicaid,
the IRS. Everything else is an **unsupported-specific candidate**. Code reports the count and the list per run; a person
marks which candidates are real inventions (`c6_person`). Lower is better. A B1 number that happens to equal a policy
number counts as supported (we score the claim, not how the model got it).

## Reporting

`eval/results/chatbot_vs_billback.md`: per criterion, `x/10 (3 runs: a/b/c)` for B1 and B2, `x/10` for BillBack (one
deterministic run). Model, prompts, rubric version, date, commit, cost, and every skipped run are named. If the chatbot does
well on a criterion, the summary says so in words. Every transcript is saved verbatim in the JSON.
