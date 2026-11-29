"""frontend/lib/map_data.json (scripts/map_data.py) agrees with the data files and with coverage.json."""

from __future__ import annotations

import json
from pathlib import Path

from backend import policies
from scripts import map_data

REPO = Path(__file__).resolve().parents[1]
SAVED = json.loads((REPO / "frontend/lib/map_data.json").read_text())
COVERAGE = json.loads((REPO / "frontend/lib/coverage.json").read_text())

# Mainland, Alaska and Hawaii (no read policy is in a territory).
US_LON = (-179.2, -66.9)
US_LAT = (18.9, 71.4)


def test_totals_equal_coverage_json():
    states = SAVED["states"].values()
    assert sum(s["searchable"] for s in states) == COVERAGE["hospitals_searchable"] == SAVED["meta"]["totals"]["searchable"]
    assert sum(s["covered"] for s in states) == COVERAGE["hospitals_covered_by_a_policy"] == SAVED["meta"]["totals"]["covered"]
    assert len(SAVED["points"]) == COVERAGE["policies_read"] == SAVED["meta"]["totals"]["policies"]


def test_saved_counts_are_current():
    """Fails when policies, CMS rows or links changed and scripts/map_data.py wasn't run again."""
    states = map_data.build_states()
    assert SAVED["states"] == states
    assert SAVED["meta"]["totals"] == map_data.totals(states)


def test_every_policy_has_one_point_inside_the_us():
    index = {h["slug"]: h for h in policies.load_index()}
    assert sorted(p["slug"] for p in SAVED["points"]) == sorted(index)
    for p in SAVED["points"]:
        assert US_LON[0] <= p["lon"] <= US_LON[1], p
        assert US_LAT[0] <= p["lat"] <= US_LAT[1], p
        assert p["state"] == index[p["slug"]]["state"]
        assert p["name"] == index[p["slug"]]["hospital_name"]
        assert p["city"] and p["source"] in {"place", "cms_zip", "policy_zip"}
        assert p["source"] in SAVED["meta"]["source"]


def test_every_policy_is_listed_in_each_state_it_applies_to():
    for h in policies.load_index():
        for state in h["states"]:
            assert h["slug"] in SAVED["states"][state]["policies"]
    assert sum(len(s["policies"]) for s in SAVED["states"].values()) == sum(len(h["states"]) for h in policies.load_index())


def test_best_free_is_the_most_generous_limit_that_applies():
    free = {h["slug"]: h["free_max_percent"] for h in policies.list_hospitals()}
    for code, state in SAVED["states"].items():
        limits = [free[s] for s in state["policies"] if free[s] is not None]
        assert state["best_free"] == (max(limits) if limits else None), code


def test_every_law_state_exists_in_state_laws_json():
    laws = {s["state"] for s in json.loads((REPO / "data/state_laws.json").read_text())["states"]}
    assert {code for code, s in SAVED["states"].items() if s["law"]} == laws == set(SAVED["laws"])
    assert SAVED["laws"] == map_data.build_laws()


def test_main_hospital_rule():
    links = {
        "1": {"slug": "a", "state": "NC", "city": "X", "evidence": "system_brand"},
        "2": {"slug": "a", "state": "NC", "city": "Y", "evidence": "named_in_policy"},
        "3": {"slug": "a", "state": "NC", "city": "Y", "evidence": "named_in_policy"},
        "4": {"slug": "a", "state": "NC", "city": "X", "evidence": "named_in_policy"},
        "5": {"slug": "a", "state": "SC", "city": "Z", "evidence": "named_in_policy"},
        "6": {"slug": "b", "state": "NC", "city": "Q", "evidence": "named_in_policy"},
    }
    zips = {"1": "11111", "2": "99999", "3": "33333", "4": "44444", "5": "55555", "6": "66666"}
    zctas = {"11111": 0, "33333": 0, "44444": 0, "55555": 0, "66666": 0}
    # X and Y tie at two each; the lowest-numbered named hospital (2) is in Y; 2's ZIP is a PO box, so 3 stands in.
    assert map_data.main_hospital("a", "NC", links, zips, zctas)[0] == "3"
    assert map_data.main_hospital("b", "NC", links, zips, zctas)[0] == "6"
    assert map_data.main_hospital("c", "NC", links, zips, zctas) is None
