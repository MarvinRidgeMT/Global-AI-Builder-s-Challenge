# Pitch facts: checked in the primary sources

Checked on 2026-11-23 (rubric V1). Each fact was opened in the source linked. The research was done by a Claude Code
sub-agent instructed to open the primary source for every claim and to drop anything it couldn't verify; the wording
below is what the README, Devpost and video may use. Quotes are short paraphrases with the source's exact figures;
open the link for the original sentence.

| # | Claim we had | Verdict | Use this wording |
|---|---|---|---|
| 1 | Urban Institute: 26.6% | ✅ with correction | "In a December 2025 Urban Institute survey, 26.6% of US adults said they or a family member owed medical debt." |
| 2 | KFF: $2.7B "in 2019" | ✅ with correction | "Nonprofit hospitals reported writing off about $2.7 billion in one year of bills to patients they estimated probably qualified for charity care (KFF Health News analysis of IRS filings, mostly 2017)." |
| 3 | Dollar For: 36,000+ patients / $120M+ | ✅ but out of date | "Dollar For has crushed more than $180 million in medical debt and submitted nearly 58,000 financial-assistance applications (dollarfor.org, as of Nov 4, 2026)." |
| 4 | "~29% of eligible patients receive assistance" | ✅ narrower wording | "In a 2023 Dollar For survey, only 29% of people with hospital bills they couldn't afford managed to learn about, apply for, and get charity care." |
| 5 | OHSU ~12% → 60%+ | ✅ with correction (64%) | "After Oregon required hospitals to screen patients automatically (HB 3320, in effect July 2024), the share of OHSU patients getting financial aid rose from 12% to 64% in the law's early months." |
| 6 | Dollar For staff read policies by hand (Health Affairs *Scholar*) | ✅ journal corrected (*Health Affairs*) | "To build their database, Dollar For staff manually read the financial assistance policies of nearly 3,000 nonprofit hospitals, with two researchers reviewing each one (Health Affairs, 2024)." |
| 7 | "NYT: ChatGPT and Claude often miss charity care in medical-bill advice" | ⚠️ newsletter opened; NYT article **not** opened | "As *An Arm and a Leg*'s First Aid Kit reported, citing the New York Times, popular chatbots often miss charity care when people ask them about medical bills." |

## 1. Urban Institute: 26.6%

- **What it measures:** adults (18+) who said they **or a family member** owed medical debt, in a **December 2025**
  survey. It is not "medical debt in collections": 15.4% had past-due bills or bills they couldn't pay, and 35.2% *of
  adults with medical debt* had been contacted by a collection agency.
- **Source:** Michael Karpman, "More than One-Quarter of US Adults Had Medical Debt in 2025," Urban Institute (published
  October 2026; Well-Being and Basic Needs Survey, December 2025, 10,000+ adults).
  https://www.urban.org/research/publication/more-one-quarter-us-adults-had-medical-debt-2025

## 2. KFF Health News: $2.7 billion

- **What it measures:** bad debt hospitals wrote off over one year (each hospital's latest IRS filing as of May 2019,
  "in either 2017 or the most recent year for which data is available"), which the hospitals themselves estimated came
  from patients who probably qualified for financial assistance. Self-reported, not audited. 1,134 organizations, 1,651
  hospitals.
- **Don't say "in 2019":** 2019 is when the story ran, not the data year.
- **Source:** Jordan Rau, "Patients Eligible For Charity Care Instead Get Big Bills," Kaiser Health News (now KFF Health
  News), Oct 14, 2019. https://kffhealthnews.org/health-care-costs/patients-eligible-for-charity-care-instead-get-big-bills/

## 3. Dollar For: totals

- **Now (dollarfor.org Impact Numbers, as of Nov 4, 2026, updated monthly):** $181,937,533 in debt crushed;
  57,921 applications submitted. The site counts applications, not patients. https://dollarfor.org/impact-numbers/
- **January 2026 (HealthWell Foundation):** 36,000+ patients helped, $120M+ crushed. Use only with that date.
  https://www.healthwellfoundation.org/realworldhealthcare/what-patients-dont-know-about-hospital-financial-assistance-but-should/
- The README's older "17,000 applications / $60 million" is replaced by the current figures.

## 4. The 29% figure

- **Original:** Dollar For's own late-2023 survey (n = 1,628, weighted): only 29% of patients with hospital bills they
  can't afford learn about, apply for, and receive charity care. It does not measure confirmed eligibility, so "29% of
  eligible patients" (Dollar For's later shorthand, repeated by HealthWell) overstates it.
- **Source:** Dollar For, "The Path to Charity Care," April 2024. https://dollarfor.org/wp-content/uploads/2024/04/Dollar_For_Path.pdf

## 5. OHSU after Oregon's screening law

- **Figures:** 64% of OHSU patients automatically qualified for financial assistance in the early months of the new
  rules, up from 12% before (numbers given publicly by OHSU's then-CFO, January 2025). Law: HB 3320 (2023), in effect
  July 2024. Context: OHSU estimated ~57% of Oregon residents have qualifying incomes; HB 4040 (2026) raised the
  single-visit screening threshold from $500 to $1,500.
- **Source:** Melanie Evans, "States Are Forcing Hospitals To Offer More People Financial Aid. In Oregon, It's
  Working.," Tradeoffs / KFF Health News, Oct 21, 2026.
  https://tradeoffs.org/2026/10/21/states-are-forcing-hospitals-to-offer-more-people-financial-aid-in-oregon-its-working/

## 6. Policies read by hand

- **What it says (Methods):** Dollar For personnel built the database by "manually accessing and reviewing the
  financial assistance policies on hospital websites" in all 50 states and DC; two researchers review each policy,
  an attorney is consulted on ambiguous language. Income criteria for 2,770 hospitals (data as of March 14, 2024).
- **Source:** Messac, Janke, Rogers, Fonfield, Walker, Rushbanks, Becker, Bai, "US Nonprofit Hospitals Have Widely
  Varying Criteria To Decide Who Qualifies For Free And Discounted Charity Care," *Health Affairs* 43(11):1569–1577,
  Nov 2024. https://pmc.ncbi.nlm.nih.gov/articles/PMC12230784/

## 7. Chatbots and charity care (added by session 6, Nov 24)

- **Opened:** Claire Davenport, "Chatbots haven't totally nailed fighting medical bills," *An Arm and a Leg* First Aid
  Kit, Apr 23, 2026. It reports that, according to experts and patients interviewed by The Times, popular AI tools like
  ChatGPT and Claude regularly miss charity care in medical-bill advice.
  https://armandalegshow.com/first-aid-kit/chatbots-havent-totally-nailed-fighting-medical-bills/
- **Not opened:** the New York Times article it cites (Apr 8, 2026,
  https://www.nytimes.com/2026/04/08/health/ai-chatbots-medical-bills-claude-chatgpt.html). Our fetch tool doesn't
  support nytimes.com and we didn't try to get around the paywall. So attribute it to the newsletter "citing the New
  York Times", never to the Times directly, unless a person opens the article and updates this entry.
- Our own measurement of the same question is `eval/results/chatbot_vs_billback.md` (G3). Use those numbers, not the
  newsletter's, for anything quantitative.

## Dropped or reworded

- "in collections" (claim 1), "in 2019" (claim 2), "36,000+ patients" without a date (claim 3), "29% of eligible
  patients" (claim 4), "60%+" (claim 5, it's 64%), "Health Affairs Scholar" (claim 6, it's *Health Affairs*).
- Not opened: a Marketplace story on Oregon (Oct 16, 2026) seen only as a search snippet; not cited.
- `TODO(team)`: the front-end hero line "$2.7B billed to patients" (`frontend/messages/en.json`, `hero.side_right_1`)
  should say "to patients who likely qualified"; changed after PR #2 merges to avoid a conflict.
