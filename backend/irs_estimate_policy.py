"""An "estimate" result for a hospital with no policy read yet, from what it reported to the IRS (week-2 brief 3b).

Data: backend/irs_estimates.estimate_for_cms() (#37: Schedule H for 3,772 facilities, linked to CMS hospitals).
Adapter only, no engine change: like patient-typed limits (backend/manual_policy.py), the filing's free and discounted
FPG limits become policy rules for B's engine. Assets, residency and the deadline are "not stated", so the result says
they weren't checked, and every screen and the packet say it is an estimate from the tax filing.

Rules from irs_estimates.py: a read policy always wins; label "Estimate from <org>'s <year> IRS filing" and link the
filing; text is never turned into a number (no free-care number -> no estimate result, "see the filing" instead);
an organization-level value (the facility's own line was blank) says so.

Off unless IRS_ESTIMATES=1, until B has OK'd how this feeds the engine (TODO(team, B)).
"""

from __future__ import annotations

import hashlib
import os
from datetime import date
from typing import Any, Optional

from backend import live_session
from backend.policy_reader.schema import (
    ApplicationWindow,
    AssetTest,
    Discount,
    DiscountTier,
    Evidence,
    FreeCare,
    PolicyRules,
    Residency,
    Source,
)

SLUG_PREFIX = "live-irs-"  # live_session.PREFIX + "irs-": an estimate kept in memory like a live read
ESTIMATE_PREFIX = "Estimate from "  # first warning of every estimate's rules; is_estimate() looks for it
NOT_STATED = Evidence(quote="", page=None, confidence=0.9, status="not_stated")
WARNING = ("Estimate from {org}'s {year} IRS tax filing: free care up to {free}% of the poverty line. "
           "Hospitals can change their policy, so ask for the current one.")
ORG_LEVEL_NOTE = ("The hospital's own line in the filing was blank, so this is the whole organization's answer "
                  "(Schedule H Part I).")
MIXED_LEVEL_NOTE = ("Part of this comes from the whole organization's answer (Schedule H Part I), because the "
                    "hospital's own line was blank for it.")
UNKNOWN_NOTE = "Savings (assets) and residency rules are unknown: the tax filing doesn't list them."


def enabled() -> bool:
    return os.getenv("IRS_ESTIMATES", "0").strip().lower() in ("1", "true", "yes", "on")


def usable(estimate: Optional[dict[str, Any]]) -> bool:
    """An estimate the engine can use: a free-care number (text answers stay 'see the filing')."""
    return bool(estimate) and isinstance(estimate.get("free_care_fpl_percent"), int)


def is_estimate(rules: PolicyRules) -> bool:
    return bool(rules.warnings) and rules.warnings[0].startswith(ESTIMATE_PREFIX)


def is_estimate_slug(slug: str) -> bool:
    return isinstance(slug, str) and slug.startswith(SLUG_PREFIX)


def _where(estimate: dict[str, Any], field: str) -> str:
    """The filing line a number came from: the hospital's own Part V line, or the organization's Part I answer."""
    level = estimate.get(f"{field}_level") or estimate.get("value_level")
    return "Part I line 3" if level == "organization" else "Part V line 13"


def _evidence(estimate: dict[str, Any], field: str, what: str, value: int) -> Evidence:
    quote = (f"IRS Form 990 Schedule H, tax year {estimate.get('tax_year')} ({_where(estimate, field)}): "
             f"{what} up to {value}% of the Federal Poverty Guidelines")
    # verified=None: the value comes from a structured tax filing, not a quote checked against a policy PDF.
    return Evidence(quote=quote, page=None, confidence=0.9, status="stated", verified=None)


def build(estimate: dict[str, Any], ccn: str, hospital_name: str, state: str) -> PolicyRules:
    if not usable(estimate):
        raise ValueError("no free-care number in this filing")
    free = estimate["free_care_fpl_percent"]
    discount = estimate.get("discounted_care_fpl_percent")
    discount = discount if isinstance(discount, int) else None
    tiers = []
    if discount is not None and discount > free:
        tiers = [DiscountTier(fpl_min_percent=free, fpl_max_percent=discount, discount_type="other", value=None,
                              description="Discount amount not in the tax filing; the hospital will tell you")]
    sha = hashlib.sha256(f"irs|{estimate.get('ein')}|{estimate.get('object_id')}|{ccn}".encode()).hexdigest()
    org = estimate.get("org_name") or hospital_name
    warnings = [WARNING.format(org=org, year=estimate.get("tax_year") or "its latest", free=free)]
    if estimate.get("value_level") == "organization":
        warnings.append(ORG_LEVEL_NOTE)
    elif estimate.get("value_level") == "mixed":
        warnings.append(MIXED_LEVEL_NOTE)
    warnings.append(UNKNOWN_NOTE)
    return PolicyRules(
        hospital_name=hospital_name,
        hospital_state=state.upper(),
        source=Source(url=estimate.get("filing_view_url"), sha256=sha, retrieved_at=date.today().isoformat(),
                      page_count=0),
        free_care=FreeCare(fpl_max_percent=free, evidence=_evidence(estimate, "free_care", "free care", free)),
        discount=Discount(fpl_max_percent=discount, tiers=tiers,
                          evidence=_evidence(estimate, "discounted_care", "discounted care", discount) if discount is not None else NOT_STATED),
        asset_test=AssetTest(evidence=NOT_STATED),
        residency=Residency(evidence=NOT_STATED),
        application_window=ApplicationWindow(evidence=Evidence(status="not_stated", confidence=0.9)),
        income_basis="fpl_percent",
        needs_human_review=True,
        review_fields=["application_window"],
        warnings=warnings,
    )


def slug_for(rules: PolicyRules) -> str:
    assert rules.source is not None
    return f"{SLUG_PREFIX}{rules.source.sha256[: live_session.SLUG_HEX]}"


def summary(estimate: dict[str, Any]) -> dict[str, Any]:
    """What the UI shows about an estimate (no patient data; public filing facts)."""
    return {"free_care_fpl_percent": estimate.get("free_care_fpl_percent"),
            "discounted_care_fpl_percent": estimate.get("discounted_care_fpl_percent"),
            "other_text": estimate.get("other_text"), "value_level": estimate.get("value_level"),
            "tax_year": estimate.get("tax_year"), "org_name": estimate.get("org_name"),
            "filing_url": estimate.get("filing_view_url"),  # a page a person can read; never the bulk IRS zip
            "usable": usable(estimate)}
