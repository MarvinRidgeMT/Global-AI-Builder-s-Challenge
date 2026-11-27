"""A policy may only match a bill that names its distinctive words (eval/match_rate.py found two wrong matches)."""

import pytest

from backend import policies
from backend.hospital_names import covers_distinctive


@pytest.mark.parametrize("bill,candidate,ok", [
    ("Fort HealthCare", "Fort HealthCare", True),
    ("FORT MEMORIAL HOSPITAL", "Fort Memorial Hospital", True),
    ("St Luke's Miners Memorial Hospital", "Fort Memorial Hospital", False),
    ("Indiana University Health Ball Memorial Hospital", "USA Health University Hospital", False),
    ("USA Health University Hospital", "USA Health", True),
    ("Marshfeild Medical Center", "Marshfield Medical Center", True),  # a typo still counts
    ("University Medical Center", "University Medical Center", False),  # only generic words: never on its own
])
def test_covers_distinctive(bill, candidate, ok):
    assert covers_distinctive(bill, candidate) is ok


@pytest.mark.parametrize("name,address", [
    ("Indiana University Health Ball Memorial Hospital", "PO Box 1000, IN"),
    ("St Luke's Miners Memorial Hospital", "PO Box 1000, PA"),
])
def test_curated_matcher_does_not_match_on_generic_words(name, address):
    assert policies.match_hospital(name, address)["matched"] is False
