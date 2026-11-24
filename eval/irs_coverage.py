"""G1: how far the IRS Schedule H dataset reaches. Offline: reads only committed files in data/irs/.

    .venv/bin/python -m eval.irs_coverage
Writes eval/results/irs_coverage.json.
"""

from __future__ import annotations

import gzip
import json
from typing import Any, Optional

from backend import irs_estimates
from eval.common import REPO, run_meta, save_result

IRS = REPO / "data" / "irs"


def main(argv: Optional[list[str]] = None) -> int:
    meta = json.loads((IRS / "schedule_h_facilities.meta.json").read_text())
    dataset = json.loads(gzip.decompress((IRS / "schedule_h_facilities.json.gz").read_bytes()))
    links = json.loads((IRS / "irs_cms_links.json").read_text())
    irs_estimates._data.cache_clear()
    estimates = {ccn: irs_estimates.estimate_for_cms(ccn) for ccn in links["links"]}
    numeric_free = sum(e is not None and e["free_care_fpl_percent"] is not None for e in estimates.values())
    numeric_any = sum(e is not None and (e["free_care_fpl_percent"] is not None or e["discounted_care_fpl_percent"]
                                         is not None) for e in estimates.values())
    see_filing = sum(e is not None and e["free_care_fpl_percent"] is None and e["discounted_care_fpl_percent"] is None
                     and bool(e["other_text"]) for e in estimates.values())
    org_level = sum(e is not None and e["value_level"] in ("organization", "mixed") for e in estimates.values())
    cms_total = links["cms_hospitals"]
    nonprofit_total = sum(v for k, v in links["cms_by_ownership"].items() if k.startswith("Voluntary non-profit"))
    nonprofit_linked = sum(v for k, v in links["linked_by_ownership"].items() if k.startswith("Voluntary non-profit"))
    c = meta["counts"]
    payload: dict[str, Any] = run_meta(
        model="none (no AI: public IRS filings + plain code)",
        sources={"dataset": "data/irs/schedule_h_facilities.json.gz", "meta": "data/irs/schedule_h_facilities.meta.json",
                 "links": "data/irs/irs_cms_links.json", "cms_source": links["cms_source"]},
        irs_dataset_generated_at=meta["generated_at"], links_generated_at=links["generated_at"],
        orgs_with_schedule_h=c["orgs"],
        facilities_parsed=c["facilities"],
        facilities_numeric_free_care=c["facilities_numeric_free_care"],
        facilities_numeric_discounted_care=c["facilities_numeric_discounted_care"],
        facilities_with_fap_url=c["facilities_with_fap_url"],
        facility_section_b_links=c["facility_section_b_links"],
        cms_hospitals=cms_total,
        cms_hospitals_linked=len(links["links"]),
        cms_hospitals_with_numeric_estimate=numeric_any,
        cms_hospitals_with_numeric_free_care_estimate=numeric_free,
        cms_hospitals_see_filing_only=see_filing,
        cms_estimates_using_org_level_part_i=org_level,
        share_of_cms_with_numeric_estimate=round(numeric_any / cms_total, 4) if cms_total else None,
        cms_nonprofit_hospitals=nonprofit_total,
        cms_nonprofit_linked=nonprofit_linked,
        share_of_cms_nonprofit_linked=round(nonprofit_linked / nonprofit_total, 4) if nonprofit_total else None,
        irs_facilities_unmatched=links["unmatched"],
        irs_unmatched_by_reason=links["unmatched_by_reason"],
        harvest=meta["harvest"],
        note="Estimates are what each hospital reported to the IRS for its latest return in the 2025/2026 IRS "
             "publication years; a read policy always wins. Non-profit share uses CMS 'Hospital Ownership'.",
    )
    save_result("irs_coverage", payload)
    print(f"CMS hospitals with an IRS-filing estimate: {numeric_any}/{cms_total}; nonprofit linked "
          f"{nonprofit_linked}/{nonprofit_total}; facilities parsed {c['facilities']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
