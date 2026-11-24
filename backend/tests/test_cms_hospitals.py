"""Every US hospital is findable (week-2 brief 3a): CMS Hospital General Information, search and bill matching."""

import json
from pathlib import Path

import pytest

from backend import cms_hospitals as cms

REPO = Path(__file__).resolve().parents[2]


def test_the_whole_cms_list_loads_with_its_source():
    rows = cms.load()
    meta = json.loads((REPO / "data/cms_hospitals.meta.json").read_text())
    assert len(rows) == meta["rows"] >= 5000
    assert len({h.state for h in rows}) >= 50
    assert all(h.ccn and h.name and h.state for h in rows)


def test_display_names_are_readable():
    assert cms.display_name("MARSHFIELD MEDICAL CENTER - EAU CLAIRE") == "Marshfield Medical Center - Eau Claire"
    assert cms.display_name("USA HEALTH HCA PROVIDENCE HOSPITAL, LLC") == "USA Health HCA Providence Hospital, LLC"
    assert cms.display_name("CHILDREN'S HOSPITAL COLORADO") == "Children's Hospital Colorado"
    assert cms.display_name("ST JOSEPHS HOSPITAL") == "St Josephs Hospital"


def test_linked_facilities_carry_their_policy():
    fort = cms.by_ccn("520071")
    assert fort.name == "FORT MEMORIAL HOSPITAL" and fort.slug == "fort-healthcare-inc"
    assert fort.status == "policy"
    mad_river = next(h for h in cms.load() if h.name == "MAD RIVER COMMUNITY HOSPITAL")
    assert mad_river.slug is None and mad_river.status == "none"


@pytest.mark.parametrize("query,ccn", [
    ("mad river", "050028"),
    ("mad river arcata", "050028"),
    ("harborview", "500064"),
    ("marshfield eau claire", "520210"),
    ("mayo clinic jacksonville", "100151"),
    ("boys town", "283300"),
])
def test_search_finds_hospitals_we_have_no_policy_for(query, ccn):
    assert ccn in [r["ccn"] for r in cms.search(query)]


def test_search_by_zip():
    assert "050028" in [r["ccn"] for r in cms.search("95521")]


def test_search_needs_every_word():
    assert all("MAYO" in r["cms_name"] for r in cms.search("mayo clinic"))
    assert cms.search("zzzz qqqq") == []
    assert cms.search("a") == []


def test_search_results_have_what_the_screen_needs():
    r = cms.search("mad river")[0]
    assert set(r) >= {"ccn", "name", "cms_name", "city", "state", "phone", "status", "slug", "nonprofit", "score"}
    assert r["city"] == "Arcata" and r["state"] == "CA" and r["phone"]


@pytest.mark.parametrize("name,address,ccn", [
    ("MAD RIVER COMMUNITY HOSPITAL", "3800 Janes Rd, Arcata, CA 95521", "050028"),
    ("Mad River Community Hosp.", "PO Box 1115, Arcata, CA 95518", "050028"),
    ("Harborview Medical Center", "325 9th Ave, Seattle, WA 98104", "500064"),
    ("Marshfield Medical Center", "611 St Joseph Ave, Marshfield, WI 54449", "520037"),
])
def test_match_a_bill_to_its_facility(name, address, ccn):
    m = cms.match(name, address)
    assert m and m["ccn"] == ccn


def test_match_never_crosses_the_bill_state():
    m = cms.match("Harborview Medical Center", "1 Main St, Columbus, OH 43215")
    assert m is None or m["state"] == "OH"


def test_match_refuses_a_generic_name_with_several_candidates():
    # Many "Baptist Hospital"s; with no state and no city there is no single answer.
    assert cms.match("Baptist Hospital", None) is None


def test_match_with_nothing_to_go_on():
    assert cms.match(None, None) is None
    assert cms.match("   ", "x") is None


# ---------- API ----------

from fastapi.testclient import TestClient  # noqa: E402

from backend import app as app_module  # noqa: E402

api = TestClient(app_module.app)


def test_search_api_lists_policies_first_then_every_other_hospital():
    rows = api.get("/api/hospitals/search", params={"q": "marshfield"}).json()["data"]
    assert rows[0].get("source") != "cms" and rows[0]["slug"] == "marshfield-clinic-health-system"
    cms_rows = [r for r in rows if r.get("source") == "cms"]
    assert cms_rows and all(r["status"] == "policy" for r in cms_rows)


def test_search_api_finds_a_hospital_with_no_policy_yet():
    rows = api.get("/api/hospitals/search", params={"q": "mad river"}).json()["data"]
    assert rows[0]["ccn"] == "050028" and rows[0]["status"] == "none" and rows[0]["slug"] is None


def test_match_api_reaches_a_policy_through_the_cms_link():
    body = api.post("/api/hospitals/match", json={"hospital_name": "Fort Memorial Hospital",
                                                  "hospital_address": "611 Sherman Ave E, Fort Atkinson, WI 53538"}).json()
    data = body["data"]
    assert data["matched"] and data["slug"] == "fort-healthcare-inc"
    assert data["cms"]["ccn"] == "520071"


def test_match_api_gives_the_facility_when_there_is_no_policy():
    data = api.post("/api/hospitals/match", json={"hospital_name": "Mad River Community Hospital",
                                                  "hospital_address": "3800 Janes Rd, Arcata, CA 95521"}).json()["data"]
    assert data["matched"] is False and data["cms"]["phone"]


def test_cms_lookup_api_for_the_not_listed_screen():
    data = api.post("/api/hospitals/cms", json={"hospital_name": "Mad River Community Hospital", "state": "CA"}).json()["data"]
    assert data["ccn"] == "050028"
    assert api.post("/api/hospitals/cms", json={"hospital_name": "x", "state": "TOO"}).status_code == 422
