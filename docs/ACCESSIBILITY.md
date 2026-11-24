# BillBack accessibility audit

Audit date: 2026-11-24 (first pass 2026-11-23)
Tooling: Playwright 1.57 + axe-core 4.10 (`@axe-core/playwright`), Google Chrome, API mocked with the backend's real response shapes
Scope: every patient step, every failure state, the demo-only failure triggers, the live-policy review and the `/states` gallery, in English and Spanish, at desktop and 390×844 phone viewports, with reduced motion; easy-read mode at 200% zoom; keyboard focus.

## Results (full suite, both Playwright projects)

**62 axe scans, 0 serious, 0 critical.** 56 scans report no violations at all; the 6 `/states` scans each report one *moderate* `landmark-unique` (the gallery deliberately shows the same component twice, so two sections share a label). `/states` is a dev-only screenshot page, hidden in production.

| Screen (spec) | EN desktop | EN 390px | ES desktop | ES 390px |
|---|---|---|---|---|
| Hero (accessibility) | 0 | 0 | 0 | 0 |
| Upload (accessibility) | 0 | 0 | 0 | 0 |
| Bill confirmation (accessibility) | 0 | 0 | 0 | 0 |
| Insurance confirmation (accessibility) | 0 | 0 | 0 | 0 |
| Questions (accessibility) | 0 | 0 | 0 | 0 |
| Result (accessibility) | 0 | 0 | 0 | 0 |
| Easy read at 200% zoom (accessibility) | 0 | 0 | — | — |
| Unreadable photo, "Try a blurry photo" (demo-triggers) | 0 | 0 | 0 | 0 |
| Manual entry pre-filled after an unreadable photo (demo-triggers) | 0 | 0 | 0 | 0 |
| Bill reader: AI unavailable, `?simulate=ai_down` (demo-triggers) | 0 | 0 | 0 | 0 |
| Policy reader: AI unavailable, `?simulate=ai_down` (demo-triggers) | 0 | 0 | 0 | 0 |
| Saved-results badge on bill confirmation (demo-triggers) | 0 | 0 | 0 | 0 |
| Hospital not listed (demo-triggers) | 0 | 0 | 0 | 0 |
| Live policy: split-screen review (live-review) | 0 | 0 | 0 | 0 |
| Sample 2 result, "Likely a discount" (sample-two) | — | — | 0 | 0 |
| `/states`, one language at a time (states) | 0 (+1 moderate) | 0 (+1 moderate) | 0 (+1 moderate) | 0 (+1 moderate) |
| `/states`, EN and ES side by side (states) | 0 (+1 moderate) | 0 (+1 moderate) | | |

Cells are serious + critical counts. Reproduce from `frontend/`: `npx playwright test` (each scan prints an `AXE <screen>: N total, M serious/critical` line).

## Fixed in this pass

- **Phone layout:** the charity map's screen-reader table had `sr-only` on the `<table>` itself. Tables ignore the 1px width, so at 390px the page laid out about 1,350px wide (the browser zoomed out), and the "390px" test project was not really testing a phone. The class is now on a wrapper; pages are 390px wide again.
- **Heading order:** the "hospital not listed" sections were `h3` directly under the step's `h1` (moderate `heading-order`); they are `h2` now, same look.
- **Scrollable region:** the first draft of the live-policy review put the page image in a scroll box with no keyboard access (serious `scrollable-region-focusable`); it now shows the whole page.
- **One status pattern (D2):** screens merged from the expansion PR now match the rest: insurance read, comparison, letter, follow-up and navigator errors all have a heading (and the comparison has *Try again*); the navigator-mode notice is a `StatusBanner` instead of custom markup; the comparison's loading line uses the shared pulse dot.

## First pass (2026-11-23)

The first scan found `color-contrast` on the decorative result stamp (coral text on white, 2.81:1). The stamp text now uses the dark ink color with the coral border kept.

## Product choices reviewed

- Easy-read mode stays in React memory only: roughly 20px body text, more line spacing, single-column fact rows.
- A human-written EN/ES glossary explains deductible, coinsurance, federal poverty level, presumptive eligibility, amounts generally billed, and collections.
- Read-aloud (device voice) reads the bill confirmation and the two questions, highlighting the active sentence; it never starts by itself.
- Small action controls are at least 44px; standard buttons are 48px.
- Every message uses the shared `StatusBanner` (info / warning / error / success): errors and warnings are announced right away (`role="alert"`), info and success politely.

## Limits

- Automated checks do not replace testing with disabled people or with VoiceOver, NVDA and TalkBack.
- Device voices vary.
- **TODO(team C):** a short VoiceOver/Safari and NVDA/Chrome manual pass before the final video.
