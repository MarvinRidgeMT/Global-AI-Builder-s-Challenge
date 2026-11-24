# Verification pack: the full policy-reader benchmark

The full benchmark is B's 20 real policies × 6 fields (120 fields). **None of them has an answer key verified by a person yet.**
(B's six-policy key on branch `person-b-eligibility` was written by an AI; it's kept as a cross-check in `eval/cross_check/`,
not as accuracy.) This pack lets a person verify the reader quickly. **Nothing here is filled in by AI**: the answers must come
from a person reading the hospital's PDF, because our AI re-reading the PDF would not be independent of our AI reader.

| | policies | fields |
|---|---|---|
| B's list | 20 | 120 |
| Policy PDF not reachable (left out of the denominator) | 3: HOSP-R001 Adventist Health (site returns 403 to downloads), HOSP-R015 Mission Health (policy is a web page, no PDF), HOSP-R020 Ascension MI (policy moved) | 18 |
| **In this pack** | **17** | **102** |

All three were retried once at 11:40am (one search on the official site for the current PDF); see `eval/results/b_real_policies.md`.

## How to verify (about 15 seconds a field)
1. From the repo root: `.venv/bin/python -m eval.verify_serve`, then open the link it prints
   (http://127.0.0.1:8765/eval/verify/). The policy page shows on the right with the reader's quote **boxed**.
   (Double-clicking `index.html` also works, without the page image.)
2. Type your name at the top. A row only counts with a name.
3. Keyboard: **J/K** next/previous field · **Y** reader is right · **N** reader is wrong → type the correct value, **Enter** ·
   **U** next unchecked. After each mark it jumps to the next unchecked field. "Unchecked only" hides finished rows.
   Judge from the document, not from the reader's quote: if the box is in the wrong place, the reader is wrong.
4. Progress (fields and whole policies) is at the top and saved in your browser.
5. Click **Export CSV** and save it over `eval/verify/answer_key.csv`.
6. Run `python eval/run_all.py --offline`. RESULTS.md then fills in "Policy fields correct: x/y (person-verified)",
   the grounding check's precision, the AI-vs-regex policy comparison, and every miss.

LA County, Mercy and Ochsner PDFs aren't saved in the repo; their cards link to the hospital's PDF instead of a local page.

## Files
- `answer_key.csv`: one row per field. `correct_value`, `is_correct`, `verified_by` are BLANK.
- `rows.js`: the same rows for `index.html`; `slugs.js`: policy id → cached policy (for the page image).
- Rebuild both from the cached reader outputs (no AI calls): `.venv/bin/python -m eval.verify_pack`.

## Field meanings
- **free_care %**: highest income (% of the federal poverty line) that gets 100% free care.
- **discount max %**: highest income that gets any discount.
- **discount tiers**: the discount bands, e.g. `200-300%: percent 75`.
- **asset test**: does the policy count savings/property? `True`, `False`, or `None` (policy doesn't say).
- **residency**: must the patient live in an area? `None` = policy doesn't say.
- **application window**: days to apply and the day the count starts.

"Not stated" convention: a field the policy doesn't address is `None` in the reader's value. If the policy is silent and the
reader says `None`, mark it right. (Same convention as `backend/eval_config.py`, `NOT_STATED_ANSWER_KEY_VALUE = None`.)
