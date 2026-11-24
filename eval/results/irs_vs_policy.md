# IRS filing vs the hospital's own policy (G1b)

Generated 2026-11-24T12:01:35+00:00 · commit 52211d4 · no AI in this comparison (plain code).

**IRS filing agrees with the hospital's own policy: 11/13 (free care), 5/8 (discounted care).**

Policies considered: 22 ({'cache/policies (via #17 cms_policy_links)': 22}). Not comparable (one side has no number): free 9, discount 14.

This does not say who is right. A filing covers a past tax year and may describe a system policy; the policy we read may be newer, or our reader may be wrong. Every disagreement is below for B to review.

## Disagreements

### banner-health: discounted care

- Policy (read by BillBack): **400%** · page 4 · "(1) their household income is 400% of the FPL or less;" · policy date 07/01/2025
- IRS filing: **200%** · tax year 2024 · Banner Health (https://projects.propublica.org/nonprofits/full_text/202533219349314283/IRS990ScheduleH)
- Reason category (for review, not a verdict): different_year (filing older than the policy)

### baptist-health-south-florida: free care

- Policy (read by BillBack): **300%** · page 3 · "Special needs financial assistance Vice President of Revenue Management Family income of 200 to 300% FPL (not to exceed $75,000) 100%" · policy date 09/26/2024
- IRS filing: **200%, 300%** · tax year 2024 · BETHESDA HOSPITAL INC (https://projects.propublica.org/nonprofits/full_text/202642259349302184/IRS990ScheduleH); HOMESTEAD HOSPITAL INC (https://projects.propublica.org/nonprofits/full_text/202632259349301823/IRS990ScheduleH); MARINERS HOSPITAL INC (https://projects.propublica.org/nonprofits/full_text/202622259349302242/IRS990ScheduleH); SOUTH MIAMI HOSPITAL INC (https://projects.propublica.org/nonprofits/full_text/202612259349302666/IRS990ScheduleH); WEST KENDALL BAPTIST HOSPITAL INC (https://projects.propublica.org/nonprofits/full_text/202642259349302189/IRS990ScheduleH)
- Reason category (for review, not a verdict): system_vs_facility

### children-s-hospital-colorado: discounted care

- Policy (read by BillBack): **250%** · page 1 · "Federal Poverty Level below 250%; accounting for household size, income, and liquid assets" · policy date None
- IRS filing: **400%** · tax year 2024 · Children's Hospital Colorado (https://projects.propublica.org/nonprofits/full_text/202543219349315484/IRS990ScheduleH)
- Reason category (for review, not a verdict): possible_parse_issue (policy value under 0.8 confidence)

### marshfield-clinic-health-system: free care

- Policy (read by BillBack): **200%** · page 6 · "Free Care: The gross (undiscounted) charge amount for eligible services will be waived for applicants whose total Income is at or below 200% of the current federal poverty level, shown on Appendix A." · policy date 7/2/2025
- IRS filing: **100%, 200%** · tax year 2024 · DICKINSON COUNTY HEALTHCARE SYSTEM (https://projects.propublica.org/nonprofits/full_text/202523089349302272/IRS990ScheduleH); LAKEVIEW MEDICAL CENTER INC OF RICE LAKE (https://projects.propublica.org/nonprofits/full_text/202533089349302728/IRS990ScheduleH); MCHS HOSPITALS INC (https://projects.propublica.org/nonprofits/full_text/202533089349302333/IRS990ScheduleH)
- Reason category (for review, not a verdict): system_vs_facility

### marshfield-clinic-health-system: discounted care

- Policy (read by BillBack): **400%** · page 11 · "Clinics (Marshfield Clinic- freestanding clinic locations | 100% | 75% | 65% |" · policy date 7/2/2025
- IRS filing: **200%, 400%** · tax year 2024 · DICKINSON COUNTY HEALTHCARE SYSTEM (https://projects.propublica.org/nonprofits/full_text/202523089349302272/IRS990ScheduleH); LAKEVIEW MEDICAL CENTER INC OF RICE LAKE (https://projects.propublica.org/nonprofits/full_text/202533089349302728/IRS990ScheduleH); MCHS HOSPITALS INC (https://projects.propublica.org/nonprofits/full_text/202533089349302333/IRS990ScheduleH)
- Reason category (for review, not a verdict): system_vs_facility

## Every policy

| Policy | Free: policy vs IRS | Discount: policy vs IRS | IRS facilities |
|---|---|---|---|
| adena-health-system | 200 vs — (not_comparable) | 400 vs — (not_comparable) | 0 |
| banner-health | 200 vs [200] (agree) | 400 vs [200] (disagree) | 20 |
| baptist-health-south-florida | 300 vs [200, 300] (disagree) | 300 vs — (not_comparable) | 5 |
| baptist-memorial-health-care-corporation | 200 vs [200] (agree) | 400 vs [400] (agree) | 7 |
| baycare-health-system | 250 vs [250] (agree) | 250 vs — (not_comparable) | 1 |
| boys-town-national-research-hospital | 200 vs [200] (agree) | 400 vs [400] (agree) | 1 |
| children-s-hospital-colorado | None vs [250] (not_comparable) | 250 vs [400] (disagree) | 2 |
| deaconess-regional-healthcare-services-illinois-inc-heartlan | 200 vs [200] (agree) | 350 vs [350] (agree) | 3 |
| duke-university-health-system | None vs [200] (not_comparable) | None vs [300, 400] (not_comparable) | 2 |
| emory-healthcare | 200 vs — (not_comparable) | 350 vs — (not_comparable) | 4 |
| fort-healthcare-inc | 200 vs [200] (agree) | 400 vs [400] (agree) | 1 |
| heartland-health-services | None vs — (not_comparable) | 200 vs — (not_comparable) | 0 |
| los-angeles-county-department-of-health-services | 200 vs — (not_comparable) | None vs — (not_comparable) | 0 |
| marshfield-clinic-health-system | 200 vs [100, 200] (disagree) | 400 vs [200, 400] (disagree) | 6 |
| mercy-mercy-revenue-cycle | 200 vs [200] (agree) | None vs [300] (not_comparable) | 11 |
| novant-health-north-carolina-hospitals-provider-based-clinic | 300 vs [300] (agree) | 300 vs — (not_comparable) | 1 |
| ochsner-health | 200 vs [200] (agree) | None vs — (not_comparable) | 7 |
| texas-health-resources-texas-health | 250 vs [250] (agree) | None vs [500] (not_comparable) | 2 |
| uchealth | 250 vs [250] (agree) | 400 vs [400] (agree) | 4 |
| usa-health | 200 vs — (not_comparable) | 400 vs — (not_comparable) | 0 |
| uw-medicine-harborview-medical-center-uw-medical-center-airl | 300 vs — (not_comparable) | 400 vs — (not_comparable) | 0 |
| washington-hospital-healthcare-system | 400 vs — (not_comparable) | 400 vs — (not_comparable) | 0 |
