"""IRS-filing estimates (#37's data) feed B's engine through an adapter, never by changing the engine."""

import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend import cms_hospitals, irs_estimate_policy as iep

EST = {"free_care_fpl_percent": 200, "discounted_care_fpl_percent": 300, "other_text": None, "value_level": "facility",
       "tax_year": "2024", "ein": "123456789", "org_name": "SAMPLE COMMUNITY HOSPITAL INC", "object_id": "2025000000",
       "filing_view_url": "https://projects.propublica.org/nonprofits/full_text/2025000000/IRS990ScheduleH",
       "label": "estimate"}
client = TestClient(app_module.app)


def test_rules_carry_the_filing_and_the_brief_wording():
    rules = iep.build(EST, "999999", "Sample Community Hospital", "wi")
    assert rules.free_care.fpl_max_percent == 200 and rules.discount.fpl_max_percent == 300
    assert rules.warnings[0] == ("Estimate from SAMPLE COMMUNITY HOSPITAL INC's 2024 IRS tax filing: free care up to "
                                 "200% of the poverty line. Hospitals can change their policy, so ask for the current one.")
    assert "Schedule H, tax year 2024 (Part V line 13)" in rules.free_care.evidence.quote
    assert rules.asset_test.evidence.status == "not_stated" and rules.residency.evidence.status == "not_stated"
    assert iep.is_estimate(rules) and iep.slug_for(rules).startswith("live-irs-")


def test_mixed_levels_cite_each_number_s_own_line():
    est = {**EST, "value_level": "mixed", "free_care_level": "organization", "discounted_care_level": "facility"}
    rules = iep.build(est, "999999", "X", "WI")
    assert "Part I line 3" in rules.free_care.evidence.quote
    assert "Part V line 13" in rules.discount.evidence.quote
    assert any("whole organization's answer" in w for w in rules.warnings)


def test_name_and_state_come_from_the_cms_record(monkeypatch):
    """A client can't pair one hospital's limits with another name or another state's poverty row."""
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    data = client.post("/api/policy/estimate", json={"ccn": "020024", "hospital_name": "Other Hospital",
                                                      "state": "HI"}).json()["data"]
    assert data["hospital_name"] == "Central Peninsula General Hospital" and data["state"] == "AK"


def test_organization_level_value_says_so():
    rules = iep.build({**EST, "value_level": "organization"}, "999999", "X", "WI")
    assert "Part I line 3" in rules.free_care.evidence.quote
    assert any("whole organization's answer" in w for w in rules.warnings)


def test_text_is_never_turned_into_a_number():
    est = {**EST, "free_care_fpl_percent": None, "other_text": "Sliding scale based on need"}
    assert not iep.usable(est)
    with pytest.raises(ValueError):
        iep.build(est, "999999", "X", "WI")


def test_search_marks_estimate_hospitals(monkeypatch):
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    row = next(r for r in cms_hospitals.search("central peninsula general") if r["ccn"] == "020024")
    assert row["status"] == "estimate" and row["slug"] is None
    assert row["estimate"]["free_care_fpl_percent"] == 200 and row["estimate"]["tax_year"]


def test_flag_off_means_no_estimate_anywhere(monkeypatch):
    """Off: search, match and the CMS lookup never mention an estimate (no chip promising what the app won't show)."""
    monkeypatch.delenv("IRS_ESTIMATES", raising=False)
    row = next(r for r in cms_hospitals.search("central peninsula general") if r["ccn"] == "020024")
    assert row["status"] == "none" and row["estimate"] is None
    cms = client.post("/api/hospitals/cms", json={"hospital_name": "Central Peninsula General Hospital",
                                                  "state": "AK"}).json()["data"]
    assert cms["status"] == "none" and cms["estimate"] is None


def test_a_read_policy_always_wins_over_an_estimate():
    fort = cms_hospitals.by_ccn("520071")
    assert fort.slug and fort.status == "policy"


def test_estimate_api_runs_through_the_unchanged_engine(monkeypatch):
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    body = client.post("/api/policy/estimate", json={"ccn": "020024"}).json()
    data = body["data"]
    assert data["source"] == "irs_filing" and data["estimate"]["tax_year"]
    elig = client.post("/api/eligibility", json={"hospital_slug": data["slug"], "household_size": 2,
                                                 "annual_income": 15000, "state": "AK"}).json()["data"]
    assert elig["status"] in ("likely_free", "likely_discounted")
    assert elig["caveats"][0].startswith("Estimate from ")
    assert not any("policy doesn't say" in c for c in elig["caveats"])


def test_estimate_api_refuses_when_off_or_when_a_policy_exists(monkeypatch):
    monkeypatch.delenv("IRS_ESTIMATES", raising=False)
    off = client.post("/api/policy/estimate", json={"ccn": "020024"})
    assert off.status_code == 404
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    fort = client.post("/api/policy/estimate", json={"ccn": "520071"})
    assert fort.status_code == 404  # has a read policy: use it, not an estimate


def test_config_says_whether_estimates_are_on(monkeypatch):
    monkeypatch.setenv("IRS_ESTIMATES", "1")
    assert client.get("/api/config").json()["data"]["irs_estimates"] is True
    monkeypatch.delenv("IRS_ESTIMATES", raising=False)
    assert client.get("/api/config").json()["data"]["irs_estimates"] is False


def test_packet_says_it_is_based_on_the_tax_filing(monkeypatch):
    from backend import packet

    assert "IRS" in packet.TEXT["en"]["body_quote_irs"] and "IRS" in packet.TEXT["es"]["body_quote_irs"]


def test_packet_pdf_for_an_estimate_names_the_tax_filing(monkeypatch):
    import io

    import pdfplumber

    monkeypatch.setenv("IRS_ESTIMATES", "1")
    data = client.post("/api/policy/estimate", json={"ccn": "020024"}).json()["data"]
    from backend.tests.test_packet import BODY

    body = {**BODY, "hospital_slug": data["slug"], "lang": "en",
            "bill": {**BODY["bill"], "hospital_name": "Central Peninsula General Hospital"}}
    resp = client.post("/api/packet", json=body)
    assert resp.status_code == 200, resp.text[:300]
    with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
        text = " ".join(p.extract_text() or "" for p in pdf.pages)
    assert "IRS tax filing" in " ".join(text.split()) and "Your policy says" not in text
    assert "No AI was used for these limits" in " ".join(text.split())
    assert "Policy file SHA-256" not in text


def test_appeal_letter_for_an_estimate_does_not_call_it_the_policy(monkeypatch):
    import io

    import pdfplumber

    monkeypatch.setenv("IRS_ESTIMATES", "1")
    data = client.post("/api/policy/estimate", json={"ccn": "020024"}).json()["data"]
    from backend.tests.test_packet import BODY

    for lang in ("en", "es"):
        body = {**BODY, "kind": "appeal", "hospital_slug": data["slug"], "lang": lang,
                "bill": {**BODY["bill"], "hospital_name": "Central Peninsula General Hospital"}}
        resp = client.post("/api/packet", json=body)
        assert resp.status_code == 200, resp.text[:300]
        with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
            text = " ".join(" ".join(p.extract_text() or "" for p in pdf.pages).split())
        assert "Your policy says" not in text and "Su política dice" not in text
        assert ("IRS tax filing" in text) if lang == "en" else ("declaración de impuestos" in text)
