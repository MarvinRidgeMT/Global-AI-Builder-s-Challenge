"""IRS-filing estimates feed B's engine through an adapter, never by changing the engine."""

import pytest

from backend import schedule_h_policy as shp
from backend.eligibility import load_fpl_table_from_json, run_eligibility  # noqa: F401  (engine entry points exist)

RECORD = {"ccn": "999999", "ein": "123456789", "object_id": "2025000000", "tax_period": "202412",
          "free_care_fpl_percent": 200, "discounted_care_fpl_percent": 300, "limits_source": "part_v_facility",
          "rendered_schedule_h_url": "https://projects.propublica.org/nonprofits/full_text/2025000000/IRS990ScheduleH",
          "estimate_ready": True}


def test_rules_carry_the_filing_and_the_warning():
    rules = shp.build(RECORD, "Sample Community Hospital", "wi")
    assert rules.free_care.fpl_max_percent == 200 and rules.discount.fpl_max_percent == 300
    assert "Schedule H, tax period 202412 (Part V line 13)" in rules.free_care.evidence.quote
    assert rules.warnings[0].startswith("Estimate from Sample Community Hospital's IRS tax filing for 2024: free care up to 200%")
    assert "ask for the current one" in rules.warnings[0]
    assert rules.asset_test.evidence.status == "not_stated" and rules.residency.evidence.status == "not_stated"
    assert rules.needs_human_review and rules.hospital_state == "WI"
    assert shp.slug_for(rules).startswith("live-irs-")


def test_no_free_care_value_no_estimate():
    with pytest.raises(ValueError):
        shp.build({**RECORD, "free_care_fpl_percent": None}, "X", "WI")


def test_off_unless_switched_on(monkeypatch):
    monkeypatch.delenv("IRS_ESTIMATES", raising=False)
    assert shp.enabled() is False
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    assert shp.enabled() is True


def test_estimate_api_runs_through_the_unchanged_engine(monkeypatch):
    from fastapi.testclient import TestClient

    from backend import app as app_module

    monkeypatch.setenv("IRS_ESTIMATES", "1")
    monkeypatch.setattr(shp, "record_for", lambda ccn: RECORD if ccn == "999999" else None)
    client = TestClient(app_module.app)
    body = client.post("/api/policy/estimate", json={"ccn": "999999", "hospital_name": "Sample Community Hospital",
                                                      "state": "WI"}).json()
    data = body["data"]
    assert data["source"] == "irs_filing" and data["estimate"]["tax_year"] == "2024"
    elig = client.post("/api/eligibility", json={"hospital_slug": data["slug"], "household_size": 2,
                                                 "annual_income": 20000, "state": "WI"}).json()["data"]
    assert elig["status"] in ("likely_free", "likely_discounted")


def test_estimate_api_is_off_by_default(monkeypatch):
    from fastapi.testclient import TestClient

    from backend import app as app_module

    monkeypatch.delenv("IRS_ESTIMATES", raising=False)
    resp = TestClient(app_module.app).post("/api/policy/estimate", json={"ccn": "999999", "hospital_name": "X Y",
                                                                           "state": "WI"})
    assert resp.status_code == 404
