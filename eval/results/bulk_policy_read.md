# Bulk policy read (G2)

Generated 2026-11-24T13:59:55+00:00 · commit 09549f6+uncommitted · reader: live-mode reader @ be6359c · model: claude-sonnet-5-5

- Hidden-instruction detector (backend/security/injection.py (S1) @ 3173cf7): scanned 93 of the policies read (93 the exact document read, 0 changed since; 4 could not be re-fetched) · flagged and excluded: **8** {'hidden_text_color': 5, 'hidden_text_covered': 3}
- Attempted **200** of 200 targets · read OK **89** · failed 111
- Free-care limit found: 65 · free-care quote verified by code: 62 · discount quote verified by code: 72
- Policies read: **89** · CMS hospitals covered through those policies' IRS links: **221** · IRS facilities covered: 372
- Cost: $4.15 total, $0.0395 median per policy · median 8.0 s per read
- Agreement with the IRS filing (two independent sources): 51/65 free care, 48/66 discounted care
- Person spot-checked (20 random, B): TODO(team)

## Failures by reason

| Reason | Count |
|---|---|
| no_pdf_link | 45 |
| http_error | 29 |
| not_policy | 11 |
| http_404 | 10 |
| injection_flagged | 8 |
| fetch_failed | 5 |
| blocked_robots | 3 |

## Every failure

| URL | Reason | Detail |
|---|---|---|
| https://www.andersonhospital.org/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.luriechildrens.org/EN/PATIENTS-VISITORS/BILLING-FINANCIAL-ASSISTANCE/ | not_policy | that document doesn't look like a financial assistance policy |
| https://www.unchealthappalachian.org/patients-visitors/billing-insurance/financial-assistance/ | http_error | the website returned HTTP 403 |
| https://www.ashememorial.org/DOCS/CHARITY_CARE_POLICY.2025.PDF | http_404 | the website returned HTTP 404 |
| https://www.aurorahealthcare.org/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE | http_404 | the website returned HTTP 404 |
| https://www.umms.org/bwmc/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| https://www.bayhealth.org/PATIENTS/BILLING | injection_flagged | hidden_text_color: p2: We realize this can be a stressful time for you and your fam |
| https://www.beverly.org/PATIENTS/ | http_error | the website returned HTTP 403 |
| https://www.blessinghealth.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.caldwellmemorial.org/patients-visitors/billing-financial-assistance/ | http_error | the website returned HTTP 403 |
| https://www.calverthealthmedicine.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.capitalhealth.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.casacolina.org/documents/Patient-Financial-Policy.pdf | http_404 | the website returned HTTP 404 |
| https://www.marinahospital.com/FINANCIAL-OVERVIEW/ASSISTANCE | no_pdf_link | no financial assistance policy found on that page |
| https://www.unchealth.org/records-insurance/financial-assistance-programs | no_pdf_link | no financial assistance policy found on that page |
| https://www.chathamhospital.org/ch/patients-visitors/billing | http_error | the website returned HTTP 403 |
| https://www.choc/PATIENTS-FAMILY/PAY-BILL/ | fetch_failed | could not find that website |
| https://www.umms.org/charles/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| https://www.columbiamemorial.org/ | http_error | the website returned HTTP 403 |
| http://www.crhealthcare.org/PATIENTS-VISITORS/CRHS-FINANCIAL-ASSISTANCE/ | fetch_failed | could not download from that website |
| https://chimercyhealth.com/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.stauntonhospital.org/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.montagehealth.org/PATIENT-FAMILY-RESOURCES/FINANCIAL/ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.connecticutchildrens.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.dameronhospital.org/ | fetch_failed | could not download from that website |
| https://www.umms.org/capital/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| http://www.fryemedctr.com/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.ecuhealth.org/PATIENTS-AND-FAMILIES/YOURBILL/FINANCIAL-ASSISTANCE/ | http_404 | the website returned HTTP 404 |
| https://endeavorhealth.org/patients-visitors/billing-insurance/financial-assistance | injection_flagged | hidden_text_color: p10: . . |
| https://enloe.org/PATIENT-FAMILY/BILLING-AND-INSURANCE/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.fairfieldmemorial.org/ASSISTANCE/FINANCIAL-ASSISTANCE/ | http_404 | the website returned HTTP 404 |
| https://www.ferrellhospital.org/PAY-MY-BILL/FINANCIAL-ASSISTANCE | injection_flagged | hidden_text_color: p10: . . . |
| https://www.firsthealth.org/POLICIES-AND-TERMS/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| http://www.medstarfranklinsquare.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.frederickhealth.org/ABOUT/BILLING-FINANCIAL-ASSISTANCE/ | injection_flagged | hidden_text_covered: p21: COP |
| https://www.fhn.org/ | http_error | the website returned HTTP 403 |
| https://www.gatewayshospital.org/WP-CONTENT/UPLOADS/2025/06/UMDAP-CHARITY-CARE-AND- | http_404 | the website returned HTTP 404 |
| https://www.gibsonhospital.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.ssmhealth.com/RESOURCES/PATIENTS-VISITORS/PAY-MY-BILL/FINANCIAL-ASSISTA | blocked_robots | robots.txt disallows this path for our user agent |
| https://www.grh.org/ | http_error | the website returned HTTP 403 |
| http://www.medstarharbor.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.sih.net/patients-and-visitors/financial-resources/healthcare-assistance-program | not_policy | that document doesn't look like a financial assistance policy |
| http://www.wilsonmedical.com/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.sfcjl.org/CHARITY_CARE_PROGRAM.HTM | http_404 | the website returned HTTP 404 |
| https://www.henryford.com/VISITORS/BILLING/FINANCIAL-ASSISTANCE | not_policy | that document doesn't look like a financial assistance policy |
| https://www.ahn.org/PATIENTS-VISITORS/PATIENTS/FINANCIAL-SERVICES/UNINSURED-FINANCIAL-ASSISTANCE | not_policy | that document doesn't look like a financial assistance policy |
| https://www.honorhealth.com/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE-POLICY | injection_flagged | hidden_text_covered: p8: COPY |
| https://www.hshs.org/patients/billing/financial-assistance | not_policy | that document doesn't look like a financial assistance policy |
| https://hughchatham.org/patient-visitor-guide/financial-assistance/ | injection_flagged | hidden_text_covered: p4: COPY |
| https://www.umms.org/rehab/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| https://larabida.org/Financial-Assistance | not_policy | that document doesn't look like a financial assistance policy |
| https://www.unclenoir.org/patients-visitors/billing-financial-assistance/ | http_error | the website returned HTTP 403 |
| https://www.lifebridgehealth.org/PATIENTS/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.lorettohospital.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.mymarinhealth.org/PATIENTS-VISITORS/MEDICAL-CENTER-PATIENTS-VISITORS/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.marshallbrowninghospital.com/DOCS/FAPMARSHALL.PDF | http_404 | the website returned HTTP 404 |
| https://www.mlkch.org/HOSPITAL-BILLS | not_policy | that document doesn't look like a financial assistance policy |
| https://www.umms.org/midtown/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| https://www.medstarhealth.org/MSMHC | no_pdf_link | no financial assistance policy found on that page |
| https://memorial.health/FINANCIAL/ASSISTANCE | injection_flagged | hidden_text_color: p1: MISSION PURPOSE POLICY; p2: DEFINITIONS |
| https://www.mhtlc.org/patients-visitors/financial-assistance/ | http_error | the website returned HTTP 403 |
| https://pineville.continuecare.org/FOR-FAMILIES/FINANCIAL-ASSISTANCE/ | http_error | the website returned HTTP 403 |
| https://www.meritushealth.com/ABOUT/PATIENTS-VISITORS/FINANCIAL-ASSISTANCE/ | no_pdf_link | no financial assistance policy found on that page |
| http://www.medstarmontgomery.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://morrishospital.org/wp-content/uploads/2025/03/Financial-Assistance-Policy.pdf | http_error | the website returned HTTP 403 |
| https://www.mptf.com/SERVICES/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.sinaichicago.org/en/patients-visitors/insurance/ | no_pdf_link | no financial assistance policy found on that page |
| https://balladhealth.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.mwph.org/patients-and-guests/financial/assistance | not_policy | that document doesn't look like a financial assistance policy |
| https://www.multicare.org/PATIENT-RESOURCES/FINANCIAL-ASSISTANCE/ | http_error | the website returned HTTP 403 |
| https://www.nch.org/BILLING-INSURANCE/FINANCIAL-ASSISTANCE/ | fetch_failed | could not download from that website |
| https://www.lifebridgehealth.org/MAIN/FINANCIAL-ASSISTANCE | http_error | the website returned HTTP 403 |
| https://www.orchardhospital.com/PATIENTS-AND-VISITORS/FINANCIAL-ASSISTANCE | http_404 | the website returned HTTP 404 |
| https://www.cedars-sinai.org/billing-insurance-records/help-paying-your-bill.html | no_pdf_link | no financial assistance policy found on that page |
| https://www.peacehealth.org/patient-financial-services/request-financial-assistance | not_policy | that document doesn't look like a financial assistance policy |
| https://www.pihhealth.org/patients-visitors/billing-financial-assistance/financial-assistance/ | http_error | the website returned HTTP 403 |
| https://prismahealth.org/PATIENTS-AND-GUESTS/BILLING-AND-INSURANCE/FINANCIAL-ASSISTANCE | no_pdf_link | no financial assistance policy found on that page |
| https://www.rexhealth.com/rh/patients-visitors/billing | http_error | the website returned HTTP 403 |
| https://www.rrh.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.roselandhospitaltalks.org/PATIENTS | no_pdf_link | no financial assistance policy found on that page |
| https://www.cottagehealth.org/billing/financial-assistance/ | http_error | the website returned HTTP 403 |
| https://www.scripps.org/patients-and-visitors/help-paying-your-bill | injection_flagged | hidden_text_color: p1: Scripps Financial Assistance Notice and Policy Plain Languag |
| https://www.sentara.com/BILLING/FINANCIAL-ASSISTANCE | no_pdf_link | no financial assistance policy found on that page |
| https://www.sharp.com/patient/billing/financial-assistance.cfm | http_404 | the website returned HTTP 404 |
| https://www.silvercross.org/Patient-Family/After-Visit/Financial-Assistance | http_error | the website returned HTTP 403 |
| https://www.legacyhealth.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.lifebridgehealth.org/SINAI/BILLINGANDFINANCIALCONSIDERATIONS.ASPX | http_error | the website returned HTTP 403 |
| https://skylakes.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.sgmc.org/PATIENTS-VISITORS | no_pdf_link | no financial assistance policy found on that page |
| https://www.unchealthsoutheastern.org/ | http_error | the website returned HTTP 403 |
| https://www.meememorial.com/PATIENTS-VISITORS/HELP-PAYING-YOUR-BILL/ | http_error | the website returned HTTP 403 |
| https://www.ssmhealth.com/RESOURCES/PAY-MY-BILL/FINANCIAL-ASSISTANCE | blocked_robots | robots.txt disallows this path for our user agent |
| https://www.hshs.org/about-us/patient-financial-services/illinois-financial-assistance | not_policy | that document doesn't look like a financial assistance policy |
| https://www.ssmhealth.com/RESOURCES/PATIENTS-VISITORS/PAY-MY-BILL/FINANCIA | blocked_robots | robots.txt disallows this path for our user agent |
| http://www.medstarstmarys.org/ | no_pdf_link | no financial assistance policy found on that page |
| http://stanfordhealthcare.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.tarzanatc.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.templehealth.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.goodsam-md.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.medstarunionmemorial.org/ | fetch_failed | could not download from that website |
| https://boydhcs.org/ | no_pdf_link | no financial assistance policy found on that page |
| http://www.torrancememorial.org/PATIENTS-VISITORS/BILLING-INSURANCE/HELP-PAYING-YOUR-BILL/ | http_error | the website returned HTTP 403 |
| https://tuality.org/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.uchealth.com/FINANCIAL/FINANCIAL-ASSISTANCE/ | not_policy | that document doesn't look like a financial assistance policy |
| https://www.umms.org/sjmc/patients-visitors/for-patients/financial-assistance | no_pdf_link | no financial assistance policy found on that page |
| https://www.uncrockingham.org/patients-visitors/billing-financial-assistance/financial-assistance/ | http_error | the website returned HTTP 403 |
| https://www.umms.org/ummc/patients-visitors/for-patients/financial-assistance-billing | no_pdf_link | no financial assistance policy found on that page |
| https://www.upmc.com/LOCATIONS/HOSPITALS/ | no_pdf_link | no financial assistance policy found on that page |
| https://www.umms.org/uch/patients-visitors/for-patients/financial-assistance-and-billing | no_pdf_link | no financial assistance policy found on that page |
| https://www.valleypres.org/PATIENTS-VISITORS/FOR-PATIENTS/BILLING-INSURANCE | no_pdf_link | no financial assistance policy found on that page |
| https://www.wayneunc.org/PATIENTS-VISITORS/BILLING-FINANCIAL-SERVICES/FINANCIAL-ASSISTANCE/ | http_error | the website returned HTTP 403 |

## Disagreements with the IRS filing (for B; not a verdict)

| Policy | Kind | Policy | IRS | Category |
|---|---|---|---|---|
| advocate-condell-medical-center-5968 | discounted care | 400 | [600] | possible_parse_issue (policy value under 0.8 confidence) |
| advocate-sherman-hospital-7920 | discounted care | 400 | [600] | possible_parse_issue (policy value under 0.8 confidence) |
| bon-secours-mercy-health-inc-1088 | discounted care | 400 | [200, 400] | system_vs_facility |
| carlinville-area-hospital-association-5239 | free care | 200 | [125] | unexplained (needs a person) |
| carondelet-health-6738 | free care | 200 | [250] | unexplained (needs a person) |
| christus-spohn-health-system-corporation-9836 | discounted care | 300 | [400] | possible_parse_issue (policy value under 0.8 confidence) |
| commonspirit-washington-f-k-a-franciscan-health-sy-4491 | free care | 200 | [300] | unexplained (needs a person) |
| grancell-village-of-the-los-angeles-jewish-home-fo-1045 | free care | 200 | [100] | unexplained (needs a person) |
| grancell-village-of-the-los-angeles-jewish-home-fo-1045 | discounted care | 400 | [350] | unexplained (needs a person) |
| grossmont-hospital-corporation-9527 | free care | 400 | [200] | different_year (filing older than the policy) |
| hackensack-meridian-health-inc-subordinates-9794 | discounted care | 300 | [300, 600] | system_vs_facility |
| hayward-sisters-hospital-8344 | discounted care | 400 | [500] | possible_parse_issue (policy value under 0.8 confidence) |
| loma-linda-university-med-cntr-murrieta-5906 | discounted care | 400 | [350] | unexplained (needs a person) |
| nationwide-childrens-hospital-group-return-2751 | discounted care | 400 | [450] | possible_parse_issue (policy value under 0.8 confidence) |
| orlando-health-inc-6273 | free care | 300 | [200, 300] | system_vs_facility |
| pitt-county-memorial-hospital-inc-5243 | discounted care | 250 | [300] | unexplained (needs a person) |
| prime-healthcare-foundation-inc-5139 | free care | 400 | [125, 200, 350, 400] | system_vs_facility |
| prime-healthcare-foundation-inc-5139 | discounted care | 450 | [300, 450] | system_vs_facility |
| providence-health-services-oregon-6587 | free care | 200 | [300] | other_criteria_or_org_level_answer |
| providence-health-services-oregon-6587 | discounted care | 200 | [400] | other_criteria_or_org_level_answer |
| providence-health-services-washington-6586 | free care | 200 | [300] | other_criteria_or_org_level_answer |
| providence-health-services-washington-6586 | discounted care | 200 | [350, 400] | other_criteria_or_org_level_answer |
| rady-children-s-hospital-san-diego-1313 | free care | 400 | [550] | different_year (filing older than the policy) |
| rady-children-s-hospital-san-diego-1313 | discounted care | 550 | [450] | different_year (filing older than the policy) |
| santiam-memorial-hospital-5219 | free care | 200 | [250] | different_year (filing older than the policy) |
| south-shore-hospital-corporation-9520 | free care | 100 | [200] | possible_parse_issue (policy value under 0.8 confidence) |
| south-shore-hospital-corporation-9520 | discounted care | 600 | [400] | possible_parse_issue (policy value under 0.8 confidence) |
| thorek-memorial-hospital-0085 | discounted care | 400 | [600] | possible_parse_issue (policy value under 0.8 confidence) |
| valley-medical-facilities-inc-1532 | free care | 200 | [300] | different_year (filing older than the policy) |
| valley-medical-facilities-inc-1532 | discounted care | 200 | [450] | different_year (filing older than the policy) |
| vanderbilt-university-medical-center-8741 | free care | 300 | [200, 225] | system_vs_facility |
| vanderbilt-university-medical-center-8741 | discounted care | 350 | [250, 400] | system_vs_facility |
