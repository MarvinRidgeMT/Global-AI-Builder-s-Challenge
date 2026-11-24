# Session 5: law & reach (plan)

Three small, user-facing items that make BillBack timely and grounded in law. None of them changes the
charity-care result: they are information and referrals only. Feature freeze: Wed Nov 25, 11:59pm ET.

| Item | Branch | What ships | Owner of the gate |
|---|---|---|---|
| L1 Medicaid date alert | `law/medicaid-date` | Date-aware "apply before January 1, 2027" banner in the Ohio Medicaid referral, a calendar reminder, one follow-up line | **B** verifies the federal text |
| L2 Automatic screening | `law/auto-screening` | Optional `presumptive` block in `data/state_laws.json`, backend gate, result box, one cover-letter sentence | **B** verifies each state statute |
| L3 `/navigators` | `law/navigators` | Printable EN/ES page for caseworkers and clinics | **A** gives the feedback address |

## Rules for every item

- AI reads; plain code decides; under 0.8 confidence the patient confirms. Nothing here touches the rules engine.
- Nothing about the patient is stored and no patient data leaves the browser. Dates are computed in the browser.
- **No legal line is shown until a person has verified it.** Each one sits behind a verified field that stays empty
  until B opens the primary source (statute, Federal Register or CMS text) and records `verified_by` + `checked_on`.
  Drafts and candidate citations are marked `TODO(B): verify`. No citation is guessed.
- Every string in `en.json` and `es.json`; every message through `StatusBanner`; axe 0; keyboard; 390 px; reduced motion.
- Numbers only from real runs (`docs/RESULTS.md`, test output).

## L1 · Medicaid date alert

- `frontend/lib/medicaidDates.ts` (pure): `RETRO_CHANGE_DATE`, `lookbackStart()`, `retroAlert()`, `medicaidReminderDate()`,
  `buildMedicaidReminderIcs()`. Unit tests with injected dates (Dec 31 vs Jan 1, window-start edges, unknown date,
  leap/month length).
- `MedicaidReferral.tsx`: warning `StatusBanner` + "{n} days left" + "Add a reminder" (.ics built in the browser).
- `FollowUpKit.tsx`: one checklist line when the alert shows.
- **Gate:** `retroVerifiedBy` on the Ohio referral entry. Empty → the banner never renders in the live app.
  `TODO(B): confirm OBBBA §71112 text (42 U.S.C. §1396a(a)(34)) + CMS CIB 11/18/2025`.
- `/states`: preview with fixed dates and a fixture-only verified flag.
- Playwright: Ohio journey with a stubbed clock (banner shown only if verified) + `/states` preview with axe.

## L2 · "Your hospital may have to screen you automatically"

- Candidate states from secondary reporting: CA, DE, IL, MD, NC, OR. CA AB 1312 is future-dated (July 1, 2027), so off.
- `presumptive` block per state: `summary_en/es, citation, url, effective, checked_on, verified_by`.
- `policy_facts.state_law()` passes `presumptive` through only when `verified_by` is set **and** `effective` ≤ today.
- Result box + one cover-letter sentence, both only when the backend passes it through.
- Candidate primary sources for B: `docs/law/presumptive_sources.md`.

## L3 · `/navigators`

- What BillBack does (3 steps), what it doesn't do, several clients (navigator mode; batch mode only if its route is on
  `main`), what to bring, languages, accuracy (numbers checked against `docs/RESULTS.md` by a test), human help
  (existing links only), feedback `mailto:` (`TODO(A)` until Anish gives an address). Print stylesheet, 1–2 pages.

## Verification gates (who flips what)

| Field | File | Flipped by | Effect when set |
|---|---|---|---|
| `retroVerifiedBy` | `frontend/lib/medicaid.ts` (OH entry) | B | L1 banner, reminder and follow-up line appear for Ohio referrals before Jan 1, 2027 |
| `presumptive.verified_by` | `data/state_laws.json` (per state) | B | L2 box and cover-letter sentence appear once `effective` ≤ today |
| feedback address | `frontend/app/navigators/` | A | L3 feedback link points at a real inbox |
