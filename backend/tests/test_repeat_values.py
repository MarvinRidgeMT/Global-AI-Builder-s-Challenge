"""Which policy values decide the answer (rubric R2 repeat check).

Repeat runs showed `income_basis` taking two values on Marshfield. These tests prove from the code, not from a claim,
that `income_basis` never changes eligibility or what the patient sees, so the repeat report can count it separately.
"""

import json

import pytest

from backend import fpl
from backend.eligibility import eligibility_result_to_api_response, load_fpl_table_from_json, run_eligibility
from backend.policy_reader.cache import DEFAULT_CACHE_DIR
from backend.policy_reader.schema import PolicyRules
from eval import repeat_runs

CACHED = sorted(p for p in DEFAULT_CACHE_DIR.glob("*__*.json"))
INCOME_BASIS_VALUES = ("fpl_percent", "income_table", "both", "unclear")
# (size, income) spread across free, discounted and over-limit for most policies
HOUSEHOLDS = ((1, 12000), (2, 30000), (3, 52000), (4, 90000), (5, 160000))


def _rules(path) -> PolicyRules:
    return PolicyRules.model_validate(json.loads(path.read_text()))


def _answer(rules: PolicyRules, size: int, income: float) -> dict:
    table = fpl.load_table()
    resolver, year = load_fpl_table_from_json(table), int(table["year"])
    state = rules.hospital_state or "WI"
    result = run_eligibility(rules, size, income, state, resolver, year, assets_usd=0)
    pct = income / fpl.poverty_line(size, state) * 100
    return eligibility_result_to_api_response(result, rules, pct, None)


@pytest.mark.parametrize("path", CACHED, ids=lambda p: p.name.split("__")[0])
def test_income_basis_never_changes_the_answer(path):
    rules = _rules(path)
    for size, income in HOUSEHOLDS:
        answers = {basis: _answer(rules.model_copy(update={"income_basis": basis}), size, income)
                   for basis in INCOME_BASIS_VALUES}
        first = answers[INCOME_BASIS_VALUES[0]]
        for basis, answer in answers.items():
            assert answer == first, f"{path.name}: income_basis={basis} changed the answer for household {size}/${income}"


def test_cached_policies_exist():
    assert len(CACHED) >= 20


def test_engine_values_exclude_informational_fields():
    assert "income_basis" in repeat_runs.INFORMATIONAL_KEYS
    assert not set(repeat_runs.INFORMATIONAL_KEYS) & set(repeat_runs.ENGINE_KEYS)


def test_engine_identical_runs_from_a_saved_run():
    """Saved runs list every key that changed; if only informational keys changed, the engine values never did."""
    only_info = {"runs": 5, "decision_values_identical_runs": 3, "decision_differences": {"income_basis": ["a", "b"]}}
    assert repeat_runs.engine_identical_runs(only_info) == 5
    engine_changed = {"runs": 5, "decision_values_identical_runs": 2,
                      "decision_differences": {"income_basis": ["a", "b"], "residency.status": ["stated", "unclear"]}}
    assert repeat_runs.engine_identical_runs(engine_changed) is None  # not knowable from a saved run without per-run values
    exact = {**engine_changed, "engine_values_identical_runs": 4}
    assert repeat_runs.engine_identical_runs(exact) == 4


def test_decision_values_are_exactly_engine_plus_informational_keys():
    rules = _rules(CACHED[0])
    keys = set(repeat_runs.decision_values(rules))
    assert keys == set(repeat_runs.ENGINE_KEYS) | set(repeat_runs.INFORMATIONAL_KEYS)
