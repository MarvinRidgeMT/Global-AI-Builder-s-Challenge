"""An "estimate" result for a hospital with no policy read yet but an IRS Schedule H value (week-2 brief 3b).

Adapter only, no engine change: like the patient-typed limits (backend/manual_policy.py), the two FPG numbers from the
hospital's own Form 990 Schedule H become policy rules for B's engine. Everything else is "not stated" (assets,
residency, deadline), so the result says those weren't checked, and the warning tells the patient to ask for the
current policy. Off unless IRS_ESTIMATES=1, until B has OK'd how this feeds the engine (TODO(team, B)).
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import date
from functools import lru_cache
from pathlib import Path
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

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "schedule_h.json"
NOT_STATED = Evidence(quote="", page=None, confidence=0.9, status="not_stated")
WARNING = ("Estimate from {hospital}'s IRS tax filing for {year}: free care up to {free}% of the poverty line. "
           "Hospitals can change their policy, so ask for the current one.")


def enabled() -> bool:
    return os.getenv("IRS_ESTIMATES", "0").strip().lower() in ("1", "true", "yes", "on")


@lru_cache(maxsize=1)
def _facilities() -> dict[str, dict[str, Any]]:
    if not DATA_FILE.exists():
        return {}
    rows = json.loads(DATA_FILE.read_text()).get("facilities") or []
    return {r["ccn"]: r for r in rows if isinstance(r, dict) and r.get("ccn") and r.get("estimate_ready")}


def record_for(ccn: str) -> Optional[dict[str, Any]]:
    return _facilities().get(ccn)


def tax_year(record: dict[str, Any]) -> str:
    return str(record.get("tax_period") or "")[:4]


def _evidence(record: dict[str, Any], what: str, value: int) -> Evidence:
    quote = (f"IRS Form 990 Schedule H, tax period {record.get('tax_period')} "
             f"({'Part V line 13' if str(record.get('limits_source', '')).startswith('part_v') else 'Part I line 3'}): "
             f"{what} up to {value}% of the Federal Poverty Guidelines")
    # verified=None: the value comes from a structured tax filing, not a quote checked against a policy PDF.
    return Evidence(quote=quote, page=None, confidence=0.9, status="stated", verified=None)


def build(record: dict[str, Any], hospital_name: str, state: str) -> PolicyRules:
    free = record.get("free_care_fpl_percent")
    discount = record.get("discounted_care_fpl_percent")
    if not isinstance(free, int):
        raise ValueError("no free-care limit in this filing")
    tiers = []
    if isinstance(discount, int) and discount > free:
        tiers = [DiscountTier(fpl_min_percent=free, fpl_max_percent=discount, discount_type="other", value=None,
                              description="Discount amount not in the tax filing; the hospital will tell you")]
    sha = hashlib.sha256(f"irs|{record.get('ein')}|{record.get('object_id')}|{record.get('ccn')}".encode()).hexdigest()
    return PolicyRules(
        hospital_name=hospital_name,
        hospital_state=state.upper(),
        source=Source(url=record.get("rendered_schedule_h_url"), sha256=sha, retrieved_at=date.today().isoformat(),
                      page_count=0),
        free_care=FreeCare(fpl_max_percent=free, evidence=_evidence(record, "free care", free)),
        discount=Discount(fpl_max_percent=discount if isinstance(discount, int) else None, tiers=tiers,
                          evidence=_evidence(record, "discounted care", discount) if isinstance(discount, int) else NOT_STATED),
        asset_test=AssetTest(evidence=NOT_STATED),
        residency=Residency(evidence=NOT_STATED),
        application_window=ApplicationWindow(evidence=Evidence(status="not_stated", confidence=0.9)),
        income_basis="fpl_percent",
        needs_human_review=True,
        review_fields=["application_window"],
        warnings=[WARNING.format(hospital=hospital_name, year=tax_year(record), free=free),
                  "Savings (assets) and residency rules are unknown: the tax filing doesn't list them."],
    )


def slug_for(rules: PolicyRules) -> str:
    assert rules.source is not None
    return f"{live_session.PREFIX}irs-{rules.source.sha256[: live_session.SLUG_HEX]}"


def estimate_payload(record: dict[str, Any]) -> dict[str, Any]:
    return {"tax_period": record.get("tax_period"), "tax_year": tax_year(record), "ein": record.get("ein"),
            "filer_name": record.get("filer_name"), "filing_url": record.get("rendered_schedule_h_url"),
            "limits_source": record.get("limits_source")}
