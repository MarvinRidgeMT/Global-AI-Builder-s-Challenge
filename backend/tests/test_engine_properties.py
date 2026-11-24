"""Property-based tests on the eligibility decision (Hypothesis), through the same path as POST /api/eligibility:
PolicyRules -> backend.eligibility (adapter) -> billback.eligibility (B's engine) -> API-shaped response,
with the real 2026 HHS table (data/fpl_2026.json).

Inputs are random households (size 1-20, income $0-$600k, every state incl. AK/HI, with or without assets) against
random policies (ordered tiers, residency/asset rules, varied confidence) AND every cached policy in cache/policies.

The six properties (docs/ENGINEERING_PLAN.md, E3):
  1. Monotonic: with everything else fixed, more income never gives a better status (free > discounted > not eligible).
  2. Exact boundary: income exactly at an inclusive X% limit gets that tier; $1 more does not.
  3. Free limit <= discount limit for every policy the reader lets through unflagged.
  4. Households over 8 add the HHS per-person increment.
  5. Deterministic: the same input always gives the same output.
  6. A field flagged for checking never produces a "likely free" by itself.

Nothing here edits B's engine. A property that fails is reported to B in docs/RUBRIC_PLAN.md with its minimal example
and marked xfail(strict=True), so the day it is fixed the test goes red and the mark comes off.
`python eval/engine_properties.py` runs the same functions and saves eval/results/engine_properties.json.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from backend import fpl
from backend.eligibility import eligibility_result_to_api_response, load_fpl_table_from_json, run_eligibility
from backend.policy_reader.cache import DEFAULT_CACHE_DIR
from backend.policy_reader.schema import PolicyRules
from backend.policy_reader.validate import post_validate, sanity_problems

# ---------------------------------------------------------------- settings

# CI and the saved eval run are derandomized, so a red build reproduces locally with the same examples.
MAX_EXAMPLES = int(os.environ.get("PROPERTY_EXAMPLES", "300"))
PROPERTY_SETTINGS = settings(
    max_examples=MAX_EXAMPLES,
    deadline=None,
    derandomize=True,
    database=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much],
)
CASES: Counter[str] = Counter()  # examples actually checked per property (read by eval/engine_properties.py)

RANK = {"likely_free": 2, "likely_discounted": 1, "probably_not_eligible": 0}  # cannot_determine is not ranked
STATES = (
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR "
    "PA RI SC SD TN TX UT VT VA WA WV WI WY"
).split()
TABLE = fpl._default_table()


@lru_cache(maxsize=1)
def _resolver():
    return load_fpl_table_from_json(TABLE)


def decide(rules: PolicyRules, size: int, income: float, state: str, assets: Optional[float] = None,
           resolver=None) -> dict[str, Any]:
    """The eligibility endpoint's computation, minus HTTP and timings."""
    result = run_eligibility(rules, size, income, state, resolver or _resolver(), fpl_year=int(TABLE["year"]),
                             assets_usd=assets)
    pct = fpl.percent_of_fpl(income, size, state, table=TABLE)
    return eligibility_result_to_api_response(result, rules, pct, None)


# ---------------------------------------------------------------- strategies

def _evidence(quote: str, confidence: float = 0.95, status: str = "stated", verified: Optional[bool] = True) -> dict:
    return {"quote": quote, "page": 1, "confidence": confidence, "status": status, "verified": verified}


NOT_STATED = {"quote": "", "page": None, "confidence": 0.9, "status": "not_stated", "verified": None}
DISCOUNT_TYPES = st.sampled_from(["percent_off", "pays_percent_of_charges", "amount_generally_billed", "sliding_scale"])


@st.composite
def clean_policy(draw, state: Optional[str] = None) -> PolicyRules:
    """A well-read policy: verified, confident income limits in order; no residency or asset rule."""
    free = draw(st.one_of(st.none(), st.integers(100, 400)))
    floor = free if free is not None else draw(st.integers(100, 300))
    tops = sorted(draw(st.sets(st.integers(floor + 1, 600), min_size=0 if free else 1, max_size=3)))
    tiers, lo = [], floor
    for top in tops:
        kind = draw(DISCOUNT_TYPES)
        value = draw(st.integers(10, 90)) if kind in ("percent_off", "pays_percent_of_charges") else None
        tiers.append({"fpl_min_percent": lo, "fpl_max_percent": top, "discount_type": kind, "value": value})
        lo = top
    return PolicyRules.model_validate({
        "hospital_name": "Property Test Hospital",
        "hospital_state": state or draw(st.sampled_from(STATES)),
        "free_care": {"fpl_max_percent": free,
                      "evidence": _evidence("free care at or below the limit") if free else NOT_STATED},
        "discount": {"fpl_max_percent": tops[-1] if tops else None, "tiers": tiers,
                     "evidence": _evidence("discounts up to the limit") if tops else NOT_STATED},
        "asset_test": {"evidence": NOT_STATED},
        "residency": {"evidence": NOT_STATED},
        "application_window": {"days": 240, "counted_from": "first_post_discharge_billing_statement",
                               "evidence": _evidence("apply within 240 days")},
        "income_basis": "fpl_percent",
    })


@st.composite
def conditioned_policy(draw) -> PolicyRules:
    """A clean policy plus residency / asset rules that are stated, unclear, or low confidence."""
    base = draw(clean_policy()).model_dump()
    residency = draw(st.sampled_from(["none", "required", "unclear"]))
    if residency == "required":
        base["residency"] = {"required": True, "area": base["hospital_state"],
                             "evidence": _evidence("must live in the state", draw(st.floats(0.0, 1.0)))}
    elif residency == "unclear":
        base["residency"] = {"required": None, "evidence": _evidence("service area", 0.9, status="unclear")}
    if draw(st.booleans()):
        base["asset_test"] = {"applies": draw(st.booleans()), "details": "savings may count",
                              "evidence": _evidence("assets are considered", draw(st.floats(0.0, 1.0)))}
    return PolicyRules.model_validate(base)


def _cached_policies() -> list[PolicyRules]:
    return [PolicyRules.model_validate_json(p.read_text()) for p in sorted(Path(DEFAULT_CACHE_DIR).glob("*__*.json"))]


CACHED = _cached_policies()
any_policy = st.one_of(clean_policy(), conditioned_policy(), st.sampled_from(CACHED))
sizes = st.integers(1, 20)
incomes = st.integers(0, 600_000)
states = st.sampled_from(STATES)
assets = st.one_of(st.none(), st.integers(0, 250_000))


def _limit_dollars(size: int, state: str, percent: float) -> Decimal:
    """Exact income at `percent` of the poverty line (no rounding): what an inclusive limit compares against."""
    return Decimal(fpl.poverty_line(size, state, TABLE)) * Decimal(str(percent)) / Decimal(100)


# ---------------------------------------------------------------- 1. monotonic

@PROPERTY_SETTINGS
@given(rules=any_policy, size=sizes, state=states, held=assets, a=incomes, b=incomes)
def test_more_income_never_gives_a_better_status(rules, size, state, held, a, b):
    lo, hi = sorted((a, b))
    low, high = decide(rules, size, lo, state, held)["status"], decide(rules, size, hi, state, held)["status"]
    assume(low in RANK and high in RANK)
    CASES["monotonic"] += 1
    assert RANK[high] <= RANK[low], f"${lo:,} -> {low} but ${hi:,} -> {high} ({rules.hospital_name}, {size} people, {state})"


# ---------------------------------------------------------------- 2. exact boundary

@PROPERTY_SETTINGS
@given(data=st.data(), size=sizes, state=states)
def test_income_exactly_at_an_inclusive_limit_gets_that_tier_and_one_dollar_more_does_not(data, size, state):
    rules = data.draw(clean_policy(state=state))
    limits = []
    if rules.free_care.fpl_max_percent is not None:
        limits.append(("free", rules.free_care.fpl_max_percent))
    limits += [(f"discount-{i}", t.fpl_max_percent) for i, t in enumerate(rules.discount.tiers)]
    tier_id, percent = data.draw(st.sampled_from(limits))
    at = _limit_dollars(size, state, percent)
    CASES["exact_boundary"] += 1
    on = decide(rules, size, float(at), state)
    over = decide(rules, size, float(at + 1), state)
    assert on["engine_tier"] and on["engine_tier"]["tier_id"] == tier_id, f"exactly {percent}% (${at}) -> {on['status']}"
    assert (over["engine_tier"] or {}).get("tier_id") != tier_id, f"${at + 1} (just over {percent}%) still {tier_id}"


# ---------------------------------------------------------------- 3. free <= discount

@st.composite
def unordered_policy(draw) -> PolicyRules:
    """Any numbers at all, the way a misread policy could come back from the model."""
    pct = st.one_of(st.none(), st.integers(0, 1000))
    tiers = draw(st.lists(st.tuples(pct, pct), max_size=3))
    return PolicyRules.model_validate({
        "hospital_name": "Unordered", "hospital_state": "OH",
        "free_care": {"fpl_max_percent": draw(pct), "evidence": _evidence("free")},
        "discount": {"fpl_max_percent": draw(pct), "evidence": _evidence("discount"),
                     "tiers": [{"fpl_min_percent": lo, "fpl_max_percent": hi, "discount_type": "sliding_scale"}
                               for lo, hi in tiers]},
        "asset_test": {"evidence": NOT_STATED}, "residency": {"evidence": NOT_STATED},
        "application_window": {"evidence": NOT_STATED},
    })


def _free_above_a_discount_limit(rules: PolicyRules) -> list[float]:
    free = rules.free_care.fpl_max_percent
    limits = [rules.discount.fpl_max_percent] + [t.fpl_max_percent for t in rules.discount.tiers]
    return [x for x in limits if free is not None and x is not None and free > x]


@PROPERTY_SETTINGS
@given(rules=st.one_of(unordered_policy(), st.sampled_from(CACHED)))
def test_free_limit_never_above_a_discount_limit_in_any_policy_used_unflagged(rules):
    CASES["free_le_discount"] += 1
    if rules in CACHED:
        unflagged = not ({"free_care", "discount"} & set(rules.review_fields))
    else:
        unflagged = not sanity_problems(rules)  # what the reader checks before a policy can be used unflagged
    if unflagged:
        assert not _free_above_a_discount_limit(rules), (
            f"free {rules.free_care.fpl_max_percent}% above discount limit(s) {_free_above_a_discount_limit(rules)}, unflagged")


# ---------------------------------------------------------------- 4. household add-on

@PROPERTY_SETTINGS
@given(data=st.data(), size=st.integers(9, 20), state=states, income=incomes)
def test_households_over_eight_add_the_hhs_increment(data, size, state, income):
    rules = data.draw(clean_policy(state=state))
    row = TABLE["tables"][{"AK": "AK", "HI": "HI"}.get(state, "contiguous")]
    expected = row["base"]["8"] + (size - 8) * row["additional_person"]
    CASES["household_increment"] += 1
    out = decide(rules, size, income, state)
    assert out["fpl_used"] == str(expected), f"{size} people in {state}: engine used {out['fpl_used']}, HHS says {expected}"
    assert out["fpl_region"] == {"AK": "alaska", "HI": "hawaii"}.get(state, "contiguous")


# ---------------------------------------------------------------- 5. deterministic

@PROPERTY_SETTINGS
@given(rules=any_policy, size=sizes, income=incomes, state=states, held=assets)
def test_same_input_always_gives_the_same_output(rules, size, income, state, held):
    CASES["deterministic"] += 1
    first = decide(rules, size, income, state, held)
    again = decide(rules.model_copy(deep=True), size, income, state, held, resolver=load_fpl_table_from_json(TABLE))
    assert json.dumps(first, sort_keys=True, default=str) == json.dumps(again, sort_keys=True, default=str)


# ---------------------------------------------------------------- 6. flagged field never decides "likely free" alone

FREE_QUOTE = "Patients with income at or below the limit receive free care."
PAGE_TEXT = {1: "Patients with income at or below the limit receive free care. Discounts are available up to the "
                "discount limit. Applications are accepted for 240 days after the first bill."}


@st.composite
def flagged_free_care_policy(draw, state: str) -> PolicyRules:
    """A policy whose free-care limit the reader itself flags (low confidence, unverified quote, or unclear),
    run through the real post_validate so review_fields are set exactly as in production."""
    base = draw(clean_policy(state=state)).model_dump()
    assume(base["free_care"]["fpl_max_percent"] is not None)
    problem = draw(st.sampled_from(["low_confidence", "quote_not_in_pdf", "unclear"]))
    ev = _evidence(FREE_QUOTE, confidence=draw(st.floats(0.0, 0.79)) if problem == "low_confidence" else 0.95,
                   verified=None)
    if problem == "quote_not_in_pdf":
        ev["quote"] = "Free care is available to everyone below the limit, no questions asked."
    if problem == "unclear":
        ev["status"] = "unclear"
    base["free_care"]["evidence"] = ev
    for name, quote in (("discount", "Discounts are available up to the discount limit."),
                        ("application_window", "Applications are accepted for 240 days after the first bill.")):
        if base[name]["evidence"]["status"] == "stated":
            base[name]["evidence"] = {**base[name]["evidence"], "quote": quote, "verified": None}
    return post_validate(PolicyRules.model_validate(base), PAGE_TEXT)


@pytest.mark.xfail(strict=True, reason=(
    "Reported to B (docs/RUBRIC_PLAN.md, 'Engine property 6'): backend/eligibility.py builds the free tier from "
    "free_care.fpl_max_percent whatever its confidence; only residency/asset get an unresolved condition. A flagged "
    "free-care limit still yields status likely_free, with a 'please double-check' caveat. Real case: Mercy (cache)."))
@PROPERTY_SETTINGS
@given(data=st.data(), size=sizes, state=states)
def test_a_flagged_free_care_limit_never_gives_likely_free_by_itself(data, size, state):
    rules = data.draw(flagged_free_care_policy(state))
    assert "free_care" in rules.review_fields  # the reader did flag it
    income = data.draw(st.integers(0, int(_limit_dollars(size, state, rules.free_care.fpl_max_percent))))
    CASES["flagged_never_free"] += 1
    out = decide(rules, size, income, state)
    assert out["status"] != "likely_free", (
        f"free_care flagged ({rules.free_care.evidence.status}, confidence {rules.free_care.evidence.confidence}, "
        f"verified {rules.free_care.evidence.verified}) but ${income:,} for {size} in {state} -> likely_free")


@PROPERTY_SETTINGS
@given(data=st.data(), size=sizes, state=states)
def test_a_flagged_free_care_limit_is_always_named_in_the_answer(data, size, state):
    """What protects the patient today while property 6 fails: the answer always names the field to double-check."""
    rules = data.draw(flagged_free_care_policy(state))
    income = data.draw(st.integers(0, 600_000))
    CASES["flagged_is_named"] += 1
    out = decide(rules, size, income, state)
    assert any("free-care income limit" in note for note in out["caveats"]), out["caveats"]


PROPERTIES = {
    "monotonic": test_more_income_never_gives_a_better_status,
    "exact_boundary": test_income_exactly_at_an_inclusive_limit_gets_that_tier_and_one_dollar_more_does_not,
    "free_le_discount": test_free_limit_never_above_a_discount_limit_in_any_policy_used_unflagged,
    "household_increment": test_households_over_eight_add_the_hhs_increment,
    "deterministic": test_same_input_always_gives_the_same_output,
    "flagged_never_free": test_a_flagged_free_care_limit_never_gives_likely_free_by_itself,
    "flagged_is_named": test_a_flagged_free_care_limit_is_always_named_in_the_answer,
}
