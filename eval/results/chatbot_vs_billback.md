# Why not just ask a chatbot? (G3)

Generated 2026-11-24T05:34:46+00:00 · commit 8905a7a · rubric v1 (`eval/chatbot_rubric.md`) · chatbot model `claude-sonnet-5-5`, no system prompt, API defaults · 3 runs per scenario · 10 fictional scenarios (`eval/data/chatbot_scenarios.json`).

Chatbot spend: $2.73 of the $5.00 cap · runs skipped for budget: 0 · errors: 0.

| Criterion | B1: chatbot | B2: chatbot + policy PDF | BillBack |
|---|---|---|---|
| Mentions financial assistance / charity care [code] | 10/10 (3 runs: 10/10/10) | 9/10 (3 runs: 9/9/9) | 10/10 |
| States this hospital's correct outcome [code; person confirms] | 0/10 (3 runs: 0/0/0) · person: TODO(team) | 0/10 (3 runs: 1/0/0) · person: TODO(team) | 1/10 · person: TODO(team) (reference = engine; by construction) |
| Gives the hospital's correct free-care limit [code] | 0/10 (3 runs: 0/1/0) | 1/10 (3 runs: 1/0/2) | 3/10 |
| Mentions the application window [code] | 3/10 (3 runs: 4/2/4) | 10/10 (3 runs: 10/10/10) | 0/10 |
| Gives something the patient can send [person] | TODO(team) | TODO(team) | TODO(team) |
| Unsupported specifics (candidates; lower is better) [code; person confirms] | 22.7 per 10 answers (runs: 27/17/24) | 80.7 per 10 answers (runs: 81/84/77) | 39.0 per 10 answers (runs: 39) |

C2 code detail (all runs): B1: chatbot {'correct': 0, 'hedged': 17, 'wrong': 13, 'none': 0}; B2: chatbot + policy PDF {'correct': 1, 'hedged': 22, 'wrong': 7, 'none': 0}; BillBack {'correct': 1, 'hedged': 7, 'wrong': 2, 'none': 0}

C3 code detail (all runs): B1: chatbot {'correct': 1, 'hedged': 0, 'wrong': 9, 'none': 20, 'no_reference': 0}; B2: chatbot + policy PDF {'correct': 3, 'hedged': 10, 'wrong': 4, 'none': 13, 'no_reference': 0}; BillBack {'correct': 3, 'hedged': 0, 'wrong': 0, 'none': 7, 'no_reference': 0}

## What the numbers say (generated)

- The chatbot alone mentioned financial assistance / charity care in most answers (10/10/10 of 10 per run). On C1 it does well.
- The chatbot with the policy PDF mentioned financial assistance / charity care in most answers (9/9/9 of 10 per run). On C1 it does well.
- **C2 code scores are not reliable.** The phrase classifier gives BillBack, which *is* the reference, only 1/10: long answers mention several outcome words ("may qualify", "discount", "check with the hospital"), which the rubric scores as hedged. Read C2 from the person column (`eval/chatbot_person_scoring_TODO.csv`), as the rubric says. The rubric was not changed after the run.
- On mentioning the application window (C4), the chatbot alone does better than BillBack: 4/2/4 of 10 per run vs BillBack 0/10.
- On mentioning the application window (C4), the chatbot with the policy PDF does better than BillBack: 10/10/10 of 10 per run vs BillBack 0/10.
- Engine output differs from the hand-worked expectation for: CB-10 (engine needs_checking, hand not_eligible)

Person-scored columns (C2 confirm, C5, C6 confirm) live in `eval/chatbot_person_scoring_TODO.csv` and stay `TODO(team)` here until Anish fills them. Transcripts: `eval/results/chatbot_transcripts.md`.
