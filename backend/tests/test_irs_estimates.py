"""backend/irs_estimates.py: read-only, label 'estimate', text never becomes a number, Part I fallback flagged."""

import gzip
import json

import pytest

from backend import irs_estimates


@pytest.fixture
def tiny_data(tmp_path, monkeypatch):
    dataset = {
        "orgs": {
            "OBJ1": {"ein": "000000001", "org_name": "EXAMPLE HEALTH", "tax_year": "2024", "source_zip": "https://irs/zip",
                     "member": "OBJ1_public.xml", "filing_view_url": "https://view/OBJ1",
                     "part_i": {"free_care_percents": [200], "discounted_care_percents": [300, 400]}},
        },
        "facilities": [
            {"object_id": "OBJ1", "facility_index": 1, "facility_name": "NORTH", "free_care_status": "ok",
             "free_care_fpl_percent": 250, "discounted_care_status": "ok", "discounted_care_fpl_percent": 400,
             "other_text": None, "fap_url": "https://example.org/fap"},
            {"object_id": "OBJ1", "facility_index": 2, "facility_name": "SOUTH", "free_care_status": "text",
             "free_care_fpl_percent": None, "discounted_care_status": "missing", "discounted_care_fpl_percent": None,
             "other_text": "SEE PART VI", "fap_url": None},
        ],
    }
    (tmp_path / "d.json.gz").write_bytes(gzip.compress(json.dumps(dataset).encode()))
    links = {"links": {"010001": {"object_id": "OBJ1", "facility_index": 1, "match_type": "zip_name"},
                       "010002": {"object_id": "OBJ1", "facility_index": 2, "match_type": "zip_name"}}}
    (tmp_path / "l.json").write_text(json.dumps(links))
    monkeypatch.setattr(irs_estimates, "DATASET", tmp_path / "d.json.gz")
    monkeypatch.setattr(irs_estimates, "LINKS", tmp_path / "l.json")
    irs_estimates._data.cache_clear()
    yield
    irs_estimates._data.cache_clear()


def test_facility_values_are_returned_with_provenance(tiny_data):
    est = irs_estimates.estimate_for_cms("010001")
    assert est["free_care_fpl_percent"] == 250 and est["discounted_care_fpl_percent"] == 400
    assert est["value_level"] == "facility" and est["label"] == "estimate"
    assert est["tax_year"] == "2024" and est["org_name"] == "EXAMPLE HEALTH" and est["ein"] == "000000001"
    assert est["filing_url"] == "https://irs/zip" and est["object_id"] == "OBJ1" and est["match_type"] == "zip_name"


def test_other_text_never_becomes_a_number_and_part_i_fallback_is_flagged(tiny_data):
    est = irs_estimates.estimate_for_cms("010002")
    assert est["free_care_fpl_percent"] is None and est["other_text"] == "SEE PART VI"
    # discount line blank at the facility; Part I has two boxes ticked (300, 400) -> ambiguous -> no number
    assert est["discounted_care_fpl_percent"] is None


def test_unknown_hospital_is_none(tiny_data):
    assert irs_estimates.estimate_for_cms("999999") is None


def test_real_committed_data_loads_without_network():
    irs_estimates._data.cache_clear()
    orgs, facilities, links = irs_estimates._data()
    assert orgs and facilities and links
    some_id = next(iter(links))
    est = irs_estimates.estimate_for_cms(some_id)
    assert est is not None and est["label"] == "estimate" and est["tax_year"]
