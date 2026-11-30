# Pitch kit additions (G6, session 6)

For the rubric-gaps session to fold into README / DEVPOST and for the video script. Numbers between the `generated`
markers come from `eval/results/` via `python scripts/pitch/build_additions.py --check` (which also runs
`scripts/check_numbers.py` on this file). **Don't type numbers into this file by hand.**

## Taglines (pick one)

1. "Photo of a hospital bill → a filled-in charity-care application, checked against the hospital's own policy and
   federal law." (baseline)
2. "You may not owe this bill. BillBack reads your hospital's own rules and fills in the form to ask."
3. "The hospital's financial-assistance policy, read for you, quoted back to you, with the application already filled in."

## Positioning line

"Works for the patient, not the hospital's billing office."

## The 8-second "chatbot" beat

Source rule: we could open the newsletter but **not** the New York Times article itself, so attribute it like this and
nothing stronger:

> "As *An Arm and a Leg*'s First Aid Kit reported, citing the New York Times, popular chatbots often miss charity care
> when people ask them about medical bills. We tested that ourselves."

(Source: Claire Davenport, "Chatbots haven't totally nailed fighting medical bills," An Arm and a Leg, First Aid Kit,
Apr 23, 2026, https://armandalegshow.com/first-aid-kit/chatbots-havent-totally-nailed-fighting-medical-bills/, citing
the NYT article of Apr 8, 2026. Added to `docs/research/week2-facts.md` as fact 7.)

Then the numbers from our own head-to-head, including where the chatbot did well:

<!-- generated:chatbot:start -->
- Same 10 fictional households, same facts; the chatbot is `claude-sonnet-5-5` with no system prompt (BillBack's own model), 3 runs each (`eval/results/chatbot_vs_billback.md`, rubric committed first).
- The chatbot **does** mention financial assistance (runs: 10/10/10 of 10). Say so.
- Correct free-care limit for this hospital: chatbot alone 0/1/0 of 10 per run; with the policy PDF 1/0/2; BillBack 3 of 10 (BillBack states it in its free-care results).
- Application window: the chatbot with the PDF names it 10/10/10 of 10; BillBack 0 of 10. **A gap to fix or to admit, not to hide.**
- Correct outcome for this patient (C2) and "gives you something to send" (C5) are person-scored: TODO(team) until Anish fills `eval/chatbot_person_scoring_TODO.csv`. Don't quote them before.
<!-- generated:chatbot:end -->

## Coverage line

<!-- generated:coverage:start -->
**Policies read: 111 · hospitals with an IRS-filing estimate: 2,095 · hospitals searchable: 5,435**

Sources: policies read = 22 curated (cache/policies) + 89 bulk-read (eval/results/bulk_policy_read.json); estimates = `eval/results/irs_coverage.json` (`cms_hospitals_with_numeric_estimate`); searchable = the CMS Hospital General Information list (`cms_hospitals`, from #17). The bulk reads are not person-checked yet (`eval/bulk_spotcheck_TODO.csv`: TODO(team)), so say "read", not "verified".
<!-- generated:coverage:end -->

## Proof that the numbers hold up

<!-- generated:proof:start -->
- Two independent sources: the hospital's IRS filing agrees with the policy we read for 62/78 free-care limits and 53/74 discount limits; every disagreement is listed (`eval/results/irs_vs_policy.md`).
- A second, independent read with Claude's Citations API agrees with the reader on 61/64 free-care and 50/62 discount limits (`eval/results/citations_check.md`).
- IRS↔CMS links: 0 cross-state, 0 name-rule failures out of 2,105; person spot-check: TODO(team).
<!-- generated:proof:end -->

## Complementary, not competitive

"Dollar For is an existing nonprofit that helps patients apply for hospital financial assistance (it reports nearly
58,000 applications submitted, dollarfor.org, as of Nov 4, 2026). BillBack is a free tool a patient, or the counselor
or volunteer helping them, can use to read the policy and fill in the application in a minute." Don't disparage other
projects and don't name hackathon rivals.

## What's new since the first version (each with its evidence)

- **Every nonprofit hospital's IRS filing, read nationwide**: what 2,284 hospital organizations told the IRS about
  their free and discounted care limits, linked to the CMS hospital list without guessing. Evidence:
  `data/irs/schedule_h_facilities.meta.json`, `eval/results/irs_coverage.json`, `eval/results/irs_link_check.json`.
- **Two-source check**: the IRS filing vs the policy we read, every disagreement listed. Evidence:
  `eval/results/irs_vs_policy.md`.
- **More policies read, honestly counted**: policies read and hospitals covered reported separately, every failure
  listed. Evidence: `eval/results/bulk_policy_read.md`.
- **Chatbot head-to-head**: rubric committed before the run, every transcript saved. Evidence:
  `eval/chatbot_rubric.md`, `eval/results/chatbot_vs_billback.md`, `eval/results/chatbot_transcripts.md`.
- **Second, independent quote check with Claude's Citations API**. Evidence: `eval/results/citations_check.md`.
- **A kit for real testers** (counselors, legal aid, social workers), with a written-consent rule for quotes. Evidence:
  `docs/outreach/`.
