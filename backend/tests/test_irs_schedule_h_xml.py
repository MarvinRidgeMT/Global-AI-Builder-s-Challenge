"""Facility-level Schedule H parsing (scripts/irs/schedule_h_xml.py) on synthetic fixtures."""

from pathlib import Path

import pytest

from scripts.irs.schedule_h_xml import UnsafeXMLError, group_letter, link_sections, parse_return

FIX = Path(__file__).parent / "fixtures" / "irs"


def _load(name: str) -> dict:
    result = parse_return((FIX / name).read_bytes())
    assert result is not None
    return result


def test_single_facility_explicit_percents_and_fap_url():
    ret = _load("single_facility.xml")
    assert ret["ein"] == "000000001" and ret["tax_year"] == "2024" and ret["return_version"] == "2024v5.1"
    [f] = ret["facilities"]
    assert f["name"] == "EXAMPLE COMMUNITY HOSPITAL" and f["state"] == "OH" and f["zip5"] == "45001"
    assert f["section_b_link"] == "exact_name"
    assert f["free_care"] == {"percent": 250, "raw": "250.000000000000", "status": "ok"}
    assert f["discounted_care"]["percent"] == 400
    assert f["fpg_used"] is True
    assert f["fap_urls"]["fap"] == "https://www.example.org/fap.pdf"
    assert ret["part_i"]["free_care_percents"] == [250]
    assert ret["part_i"]["financial_assistance_at_cost_pct_of_expenses"] == pytest.approx(0.0123)


def test_reporting_groups_link_by_letter_not_by_facility_count():
    ret = _load("reporting_groups.xml")
    by_name = {f["name"]: f for f in ret["facilities"]}
    north, south, east = by_name["NORTH CAMPUS"], by_name["SOUTH CAMPUS"], by_name["EAST HOSPITAL"]
    assert north["section_b_link"] == south["section_b_link"] == "reporting_group_letter"
    assert north["free_care"]["percent"] == 200 and south["free_care"]["percent"] == 200
    # FacilityNum "1" in group B's Section B must NOT pull NORTH CAMPUS (line 1) into group B.
    assert east["section_b_order"] == 2 and north["section_b_order"] == 1


def test_other_text_is_stored_never_converted_and_zero_or_huge_is_dropped():
    ret = _load("reporting_groups.xml")
    east = next(f for f in ret["facilities"] if f["name"] == "EAST HOSPITAL")
    assert east["free_care"] == {"percent": None, "raw": "SEE PART VI", "status": "text"}
    assert east["discounted_care"]["status"] == "implausible" and east["discounted_care"]["percent"] is None
    north = next(f for f in ret["facilities"] if f["name"] == "NORTH CAMPUS")
    assert north["discounted_care"]["status"] == "implausible"  # 0 is not a limit
    assert ret["line13_notes"][0]["text"].startswith("Group B uses a sliding scale")


def test_missing_part_v_gives_no_facilities():
    ret = _load("no_part_v.xml")
    assert ret["facilities"] == [] and ret["section_b_groups"] == 0


def test_reference_attribute_alone_is_not_a_schedule_h():
    assert parse_return((FIX / "reference_only.xml").read_bytes()) is None


def test_dtd_and_entities_are_refused():
    evil = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa">]><r>&a;</r>'
    with pytest.raises(UnsafeXMLError):
        parse_return(evil)


@pytest.mark.parametrize("name,letter", [("A", "A"), ("b", "B"), ("FACILITY REPORTING GROUP - A", "A"),
                                         ("FACILITY REPORTING GRP C (FACS 7 - 8)", "C"), ("HOSPITAL REPORTING GROUP A", "A"),
                                         ("Baptist Healthcare System Inc", None), ("GROUP A AND GROUP B", None)])
def test_group_letter(name, letter):
    assert group_letter(name) == letter


def test_facility_claimed_by_two_groups_is_left_unlinked():
    facilities = [{"order": 1, "line_number": "1", "reporting_group": "A", "name": "X HOSPITAL"}]
    groups = [{"order": 1, "line_number": None, "name": "A"}, {"order": 2, "line_number": None, "name": "X Hospital"}]
    assert link_sections(facilities, groups) == {}


def test_line_number_only_used_when_no_reporting_groups():
    facilities = [{"order": 1, "line_number": "1", "reporting_group": None, "name": "ONE"},
                  {"order": 2, "line_number": "2", "reporting_group": None, "name": "TWO"}]
    groups = [{"order": 1, "line_number": "2", "name": None}, {"order": 2, "line_number": "1", "name": None}]
    assert link_sections(facilities, groups) == {1: (2, "line_number"), 2: (1, "line_number")}


# ---- regressions from the independent review (Nov 24) ----

from scripts.irs.schedule_h_xml import extract_thresholds, number  # noqa: E402


def test_lone_group_letter_that_matches_no_facility_links_nothing():
    facilities = [{"order": 1, "line_number": "1", "reporting_group": "A", "name": "ONE"},
                  {"order": 2, "line_number": "2", "reporting_group": "A", "name": "TWO"}]
    groups = [{"order": 1, "line_number": None, "name": "FACILITY REPORTING GROUP B"}]
    assert link_sections(facilities, groups) == {}


def test_group_count_is_not_read_as_a_line_number_without_section_a_codes():
    facilities = [{"order": i, "line_number": str(i), "reporting_group": None, "name": f"F{i}"} for i in range(1, 46)]
    groups = [{"order": 1, "line_number": "44", "name": "FACILITY REPORTING GROUP A"},
              {"order": 2, "line_number": "2", "name": "FACILITY REPORTING GROUP B"}]
    assert link_sections(facilities, groups) == {}


@pytest.mark.parametrize("raw", ["NaN", "-50", "0.4", "inf", "1500"])
def test_number_drops_nonfinite_negative_and_rounds_to_zero(raw):
    assert number(raw) is None


def test_checkbox_value_1_is_not_a_one_percent_limit():
    xml = b"<Return><IRS990ScheduleH><FPGReferenceFreeCareInd>1</FPGReferenceFreeCareInd></IRS990ScheduleH></Return>"
    assert extract_thresholds(xml)["free_care"] == []


def test_utf16_xml_is_refused():
    evil = '<?xml version="1.0" encoding="utf-16"?><!DOCTYPE r [<!ENTITY a "a">]><r>&a;</r>'.encode("utf-16")
    with pytest.raises(UnsafeXMLError):
        parse_return(evil)


def test_brand_name_with_group_word_is_not_a_reporting_group():
    assert group_letter("Mercy Surgery Group A") is None
    assert group_letter("GROUP A") == "A"


@pytest.mark.parametrize("name,letter", [("FACILITY GROUP A", "A"), ("HOSPITAL FACILITIES GROUP D", "D"),
                                         ("PHS - WASHINGTON (GROUP C - 2 6 & 13)", "C"), ("PHYCARE (GROUP B)", "B"),
                                         ("PSE&G CSH (FACILITY REPORT GROUP A)", "A")])
def test_real_reporting_group_spellings(name, letter):
    assert group_letter(name) == letter
