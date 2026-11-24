"""backend/decision.py: the rule that fired, versions and hashes, on real cached policies (plain code, no AI)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend import decision, live_session, manual_policy, policies
from backend.app import app

MARSHFIELD = "marshfield-clinic-health-system"  # free <= 200%, discounts up to 400%
client = TestClient(app)


def _eval(income: float, size: int = 3, state: str = "WI", slug: str = MARSHFIELD) -> dict:
    rules, _ = policies.load_policy(slug)
    return decision.evaluate(rules, decision.Inputs(size, income, state), slug=slug,
                             source_url=policies.source_url_for(rules)).response


def test_likely_free_names_the_free_care_limit():
    data = _eval(45_000)
    rule = data["decision"]["rule"]
    assert data["status"] == "likely_free" == data["decision"]["status"]
    assert (rule["kind"], rule["tier_id"], rule["op"], rule["threshold_percent"]) == ("income_limit", "free", "<=", 200.0)
    assert rule["text"] == f"{round(data['percent_of_fpl'])}% ≤ 200% → likely free"


def test_discount_names_the_tier_that_matched():
    data = _eval(60_000)
    rule = data["decision"]["rule"]
    assert data["status"] == "likely_discounted"
    assert rule["tier_type"] == "discounted" and rule["tier_id"].startswith("discount-")
    assert rule["percent_of_fpl"] > 200 and rule["percent_of_fpl"] <= rule["threshold_percent"]


def test_not_eligible_names_the_highest_limit():
    data = _eval(200_000)
    rule = data["decision"]["rule"]
    assert data["status"] == "probably_not_eligible"
    assert rule["kind"] == "above_all_limits" and rule["op"] == ">"
    top = max(t["threshold_percent"] for t in data["decision"]["tiers_checked"])
    assert rule["threshold_percent"] == top
    assert "(highest limit) → probably not eligible" in rule["text"]


def test_near_the_limit_shows_a_decimal_so_the_sentence_never_looks_wrong():
    rules, _ = policies.load_policy(MARSHFIELD)
    from backend import fpl

    line = fpl.poverty_line(3, "WI")
    just_over = line * 2.004  # 200.4%: rounds to "200%" but is over the 200% limit
    rule = decision.evaluate(rules, decision.Inputs(3, just_over, "WI"), slug=MARSHFIELD,
                             source_url=None).response["decision"]["rule"]
    assert rule["tier_id"] != "free"
    assert "200.4%" in rule["text"]


def test_unresolved_rule_says_what_needs_checking():
    data = _eval(20_000, state="OH", slug="adena-health-system")  # residency + savings rules unclear in that policy
    rule = data["decision"]["rule"]
    assert data["status"] == "cannot_determine"
    assert rule["kind"] == "unresolved" and "needs checking" in rule["text"]
    assert rule["missing"]


def test_versions_and_hashes_are_real():
    d = _eval(45_000)["decision"]
    rules, _ = policies.load_policy(MARSHFIELD)
    assert d["schema"] == decision.RECORD_SCHEMA
    assert d["policy"]["sha256"] == rules.source.sha256 and d["policy"]["sha256_short"] == rules.source.sha256[:12]
    assert d["policy"]["rules_sha256"] == decision.rules_sha256(rules)
    assert len(d["versions"]["engine_source_sha256"]) == 64
    assert d["versions"]["fpl_year"] == 2026
    assert d["versions"]["reader_model"] is None  # saved policies don't record it; never guessed
    assert d["inputs"] == {"household_size": 3, "annual_income": 45_000, "state": "WI"}


def test_rules_hash_is_stable_across_a_json_round_trip():
    rules, _ = policies.load_policy(MARSHFIELD)
    again = type(rules).model_validate_json(rules.model_dump_json())
    assert decision.rules_sha256(again) == decision.rules_sha256(rules)


def test_engine_version_prefers_the_deploy_commit(monkeypatch):
    decision.engine_version.cache_clear()
    monkeypatch.setenv("VERCEL_GIT_COMMIT_SHA", "abcdef0123456789")
    try:
        assert decision.engine_version() == "abcdef012345"
    finally:
        decision.engine_version.cache_clear()


def test_api_returns_the_decision():
    r = client.post("/api/eligibility", json={"hospital_slug": MARSHFIELD, "household_size": 3,
                                              "annual_income": 45_000, "state": "WI"})
    d = r.json()["data"]["decision"]
    assert r.status_code == 200 and d["rule"]["tier_id"] == "free" and d["policy"]["slug"] == MARSHFIELD


def test_live_policy_records_the_reader_model():
    rules = manual_policy.build("Test Hospital", "OH", 200, 400)
    slug = live_session.put("live-0000aaaa11112222", rules, meta={"reader_model": "claude-sonnet-5-5"})
    try:
        r = client.post("/api/eligibility", json={"hospital_slug": slug, "household_size": 1,
                                                  "annual_income": 10_000, "state": "OH"})
        assert r.json()["data"]["decision"]["versions"]["reader_model"] == "claude-sonnet-5-5"
    finally:
        live_session.clear()


@pytest.mark.parametrize("income", [0, 30_000, 70_000, 500_000])
def test_decision_status_always_equals_the_api_status(income):
    data = _eval(income)
    assert data["decision"]["status"] == data["status"]
