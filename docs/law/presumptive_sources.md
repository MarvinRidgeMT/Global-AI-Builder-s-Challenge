# Automatic screening (presumptive eligibility): candidate sources for B

**Status: nothing here is shown to patients yet.** Each `presumptive` block in `data/state_laws.json` has
`verified_by: ""`. The app shows a block (result box + one cover-letter sentence) only after **B** opens the primary
source, confirms the citation, summary and effective date, and fills `verified_by` (e.g. `"B, 2026-11-25"`).
`backend/policy_facts.state_law()` also hides any block whose `effective` date is in the future.

Gathered 2026-11-24 by session 5 (a research agent opened each "Primary" link below with a web scraper). Quotes are
short excerpts of the operative language. Lead: Tradeoffs / Philadelphia Inquirer reporting (Oct 2026) named
CA, DE, IL, MD, NC and OR.

## B's checklist (per state)

1. Open the primary link. Confirm the citation text exactly as the official site writes it.
2. Check `summary_en` / `summary_es` in `data/state_laws.json` against the text (who is screened or presumed eligible).
3. Confirm `effective`. A future date keeps the block hidden automatically until that day.
4. Fill `verified_by` and update `checked_on`. Run `pytest backend/tests/test_policy_page.py backend/tests/test_presumptive.py`.

| State | Draft citation in the data | `effective` | Primary opened | Shows after B verifies? |
|---|---|---|---|---|
| CA | Health & Safety Code §127406 (AB 1312) | 2027-07-01 | Yes | Only from July 1, 2027 |
| DE | 16 Del. C. §9964 | 2027-07-01 (or earlier, see below) | Yes | Only from the effective date |
| IL | 210 ILCS 88/16; 77 Ill. Adm. Code 4500.40 | 2024-01-01 | Yes | Yes |
| MD | Md. Code, Health-General §19-214.1(b)(7) | 2025-10-01 | Yes | Yes |
| NC | **TODO(B): find statute** | 2025-01-01 | No statute or rule found | No: the test refuses a verified block whose citation says TODO |
| OR | ORS 442.615; OAR 409-023-0120 | 2024-07-01 | Yes | Yes |

## California

- **Primary:** Health & Safety Code §127406, added by Stats. 2025, Ch. 450 (AB 1312), section effective Jan 1, 2026.
  <https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=HSC&sectionNum=127406.>
- **Effective for patients:** the screening and presumptive duties start **July 1, 2027** ("Commencing July 1, 2027, a
  hospital shall screen patients ...", §127406(b)(1)).
- **What:** presume eligible, without an application, patients whose family is enrolled in CalFresh, CalWORKs/Tribal
  TANF, WIC, CARE, LIHEAP or Housing Choice Voucher, or who are homeless. Screen uninsured patients, Medi-Cal patients
  with cost sharing, and Covered California patients.
- **Open question for B:** no earlier *mandatory* presumptive rule was found. AB 2297 (2024) was seen only in a search
  snippet, not opened: <https://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id=202320240AB2297>.

## Delaware

- **Primary:** 16 Del. C. §9964(1)–(2) (also §9962(i)(3), §9963(b)(2)–(3)); 85 Del. Laws c. 349, approved July 20, 2026.
  <https://delcode.delaware.gov/title16/c099/sc07/index.html> · session law
  <https://legis.delaware.gov/SessionLaws?volume=85&chapter=349>
- **Effective:** §6(b): the earlier of the Diamond State Hospital Cost Review Board's notice of final regulations, or
  **July 1, 2027**. The data uses 2027-07-01. If the Board publishes earlier, B updates the date.
- **What:** a presumptive eligibility program with Board-set categories; "A patient may not be required to submit a
  full application for financial assistance if the patient qualifies for presumptive eligibility." (§9964(2))
- **Open questions:** the categories come from Board regulations not yet found. The bill number (SS 1 for SB 13) was
  taken from a search-index URL, not read on the session-law page.

## Illinois

- **Primary:** 210 ILCS 88/16 (Fair Patient Billing Act, screening), P.A. 103-323, eff. Jan 1, 2024:
  <https://www.ilga.gov/ftp/ILCS/Ch%200210/Act%200088/021000880K16.html>.
  77 Ill. Adm. Code 4500.40 (presumptive eligibility criteria), amended eff. Oct 10, 2014:
  <https://ilga.gov/ftp/JCAR/AdminCode/077/077045000000400R.html>
- **What:** criteria "shall be applied to an uninsured patient ... prior to the issuance of any bill" (4500.40(a)):
  homeless, enrolled in WIC, SNAP, the Illinois Free Lunch and Breakfast Program, LIHEAP and similar programs.
  Separately, hospitals "shall screen each uninsured patient, upon the uninsured patient's agreement" (88/16(a)).
- **Limits:** uninsured patients only. Rural and critical-access hospitals have a shorter mandatory list (4500.40(d)).

## Maryland

- **Primary:** Md. Code, Health-General §19-214.1(b)(7) and (h)(2).
  <https://mgaleg.maryland.gov/mgawebsite/Laws/StatuteText?article=ghg&section=19-214.1&enactments=false>
- **Effective:** in force. The latest confirmed amendment is HB 268 (2025), Ch. 693, eff. **Oct 1, 2025** (the date used
  in the data). The original enactment year was not found.
- **What:** "shall provide presumptive eligibility for free medically necessary care to a patient who is not eligible
  for the Maryland Medical Assistance Program" who lives with a child getting income-based free or reduced-price
  school meals, or who gets SNAP, energy assistance, WIC or other designated programs.
- **Open question:** the COMAR rule (10.37.13.06) has the same list, but its paragraph label was not cleanly confirmed.

## North Carolina (no statute)

- **No statute or administrative rule found.** The requirement is a condition of the voluntary Healthcare Access and
  Stabilization Program (HASP), a Medicaid state-directed payment. It appears in the NCDHHS Hospital Commitment Letter,
  Policy 3 (presumptive eligibility).
  Program page <https://www.ncdhhs.gov/medicaldebt> · toolkit PDF <https://www.ncdhhs.gov/medical-debt-toolkit/download?attachment>
- **What:** at participating hospitals (NCDHHS says all 99 eligible hospitals joined), patients on WIC, SNAP or
  Medicaid, or who are homeless, qualify automatically from Jan 1, 2025, and those with household income up to 300% FPL
  from Jan 1, 2026.
- **Decision for B/A:** the line "Never state a law that a person hasn't verified" plus "a payment condition is not a
  law" means NC stays off unless the team decides to show program terms with different wording. The citation is
  `TODO(B): find statute`, so the completeness test fails if `verified_by` is filled without fixing it.
- Leads tried: N.C.G.S. ch. 131E (§131E-214.14 is reporting only); S976 (2025) v1 (no evidence it was enacted).

## Oregon

- **Primary:** ORS 442.615(2)–(3) (Or. Laws 2023 c.263 §1, HB 3320), operative **July 1, 2024**:
  <https://www.oregonlegislature.gov/bills_laws/ors/ors442.html>. Rule: OAR 409-023-0120(7), (9):
  <https://secure.sos.state.or.us/oard/view.action?ruleNumber=409-023-0120>
- **Amendment:** HB 4040 (2026) raised the balance trigger from more than $500 to more than **$1,500 for a single
  hospital encounter**, effective on passage. Enrolled text:
  <https://olis.oregonlegislature.gov/liz/2026R1/Downloads/MeasureDocument/HB4040/Enrolled>. The ORS web edition still
  shows $500. The summary in the data uses $1,500.
- **What:** "a hospital licensed under ORS 441.025 shall screen a patient for presumptive eligibility for financial
  assistance if the patient" is uninsured, on the Oregon Health Plan, or owes more than the threshold. This happens
  before billing, without asking for documents.

## Secondary sources (leads only, never cited in the app)

- Delaware Governor's release, July 21, 2026: <https://news.delaware.gov/2026/07/21/governor-meyer-signs-landmark-health-care-affordability-package-to-lower-costs-and-protect-patients/>
- NC Governor's release, Aug 12, 2024: <https://governor.nc.gov/news/press-releases/2024/08/12/north-carolina-hospitals-sign-relieve-medical-debt>
- OHA prescreening FAQ: <https://www.oregon.gov/oha/HPA/ANALYTICS/HospitalReporting/Prescreening%20and%20presumptive%20eligibility%20award%20FAQ.pdf>
- HSCRC meeting materials (Nov 2025): <https://hscrc.maryland.gov/Documents/November%202025%20PUBLIC%20PREMEETING%20-%20finalv3.pdf>
