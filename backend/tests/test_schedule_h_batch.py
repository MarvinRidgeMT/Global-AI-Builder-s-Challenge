"""Schedule H batch (week-2 brief 3b): parsing ProPublica's rendering and the conservative matching rules."""

from scripts.schedule_h_batch import (
    is_hospital_filer,
    limits_for,
    listed_in_part_v,
    names_agree,
    parse_rendered,
)

P = "/AppData/SubmissionHeaderAndDocument/SubmissionDocument/IRS990ScheduleH[1]/"


def span(path: str, text: str) -> str:
    return f'<span style="display:inline;" id="{path}">{text}</span>'


def page(*parts: str) -> str:
    filer = span("/AppData/SubmissionHeaderAndDocument/ReturnHeader[1]/Filer[1]/BusinessName[1]/BusinessNameLine1Txt[1]",
                 "FORT HEALTHCARE INC")
    return "<html>" + filer + "".join(parts) + "</html>"


FACILITY = "".join([
    span(P + "HospitalFacilitiesGrp[1]/BusinessName[1]/BusinessNameLine1Txt[1]", "FORT MEMORIAL HOSPITAL"),
    span(P + "HospitalFacilitiesGrp[1]/USAddress[1]/CityNm[1]", "FORT ATKINSON"),
    span(P + "HospitalFacilitiesGrp[1]/USAddress[1]/StateAbbreviationCd[1]", "WI"),
    span(P + "HospitalFacilitiesGrp[1]/USAddress[1]/ZIPCd[1]", "53538-1234"),
])
GROUP = "".join([
    span(P + "HospitalFcltyPoliciesPrctcGrp[1]/HospitalFacilityName[1]/BusinessNameLine1Txt[1]", "FORT MEMORIAL HOSPITAL"),
    span(P + "HospitalFcltyPoliciesPrctcGrp[1]/FPGFamilyIncmLmtFreeCarePct[1]", "250.0"),
    span(P + "HospitalFcltyPoliciesPrctcGrp[1]/FPGFamilyIncmLmtDscntCarePct[1]", "400.0"),
])
PART_I = ('<input type="checkbox" alt="Free care 200%" checked id="' + P + 'Percent200Ind[1]">'
          '<input type="checkbox" alt="400% discounted care" checked id="' + P + 'Percent400Ind[1]">'
          '<input type="checkbox" alt="Free care 150%" id="' + P + 'Percent150Ind[1]">')


def test_parse_filer_facilities_groups_and_part_i():
    sh = parse_rendered(page(FACILITY, GROUP, PART_I))
    assert sh.filer == "FORT HEALTHCARE INC"
    assert [(f.name, f.city, f.state, f.zip) for f in sh.facilities] == [("FORT MEMORIAL HOSPITAL", "FORT ATKINSON", "WI", "53538")]
    assert [(g.name, g.free, g.discounted) for g in sh.groups] == [("FORT MEMORIAL HOSPITAL", 250, 400)]
    assert (sh.part_i_free, sh.part_i_discounted) == (200, 400)  # unchecked 150% is ignored


def test_part_i_other_percent():
    sh = parse_rendered(page(span(P + "FreeCareOtherPct[1]", "138"), span(P + "DiscountedCareOtherPct[1]", "300")))
    assert (sh.part_i_free, sh.part_i_discounted) == (138, 300)


def test_facility_value_beats_part_i():
    sh = parse_rendered(page(FACILITY, GROUP, PART_I))
    assert limits_for(sh, ["FORT MEMORIAL HOSPITAL"]) == {"free": 250, "discounted": 400, "source": "part_v_facility"}


def test_groups_that_disagree_fall_back_to_part_i():
    other = "".join([
        span(P + "HospitalFcltyPoliciesPrctcGrp[2]/HospitalFacilityName[1]/BusinessNameLine1Txt[1]", "OTHER CAMPUS"),
        span(P + "HospitalFcltyPoliciesPrctcGrp[2]/FPGFamilyIncmLmtFreeCarePct[1]", "200"),
    ])
    sh = parse_rendered(page(GROUP, other, PART_I))
    assert limits_for(sh, ["UNLISTED HOSPITAL"]) == {"free": 200, "discounted": 400, "source": "part_i"}


def test_all_groups_agreeing_is_used_for_a_system():
    sh = parse_rendered(page(GROUP))
    assert limits_for(sh, ["Some Other Name"])["source"] == "part_v_all_groups"


def test_funds_and_trusts_never_count():
    # Foundations are tried last instead (see test_foundations_are_tried_last_not_dropped): a fundraising foundation
    # files no Schedule H, so the Schedule H check rejects it.
    assert is_hospital_filer("Fort Memorial Hospital Foundation Inc")
    assert not is_hospital_filer("Pederson Trust Fund For The Benefit Of Tomah Memorial Hospital")
    assert is_hospital_filer("Fort Healthcare Inc")


def test_legal_name_must_share_distinctive_words():
    assert names_agree("Fort Healthcare Inc", ["Fort HealthCare", "Fort Memorial Hospital"])
    assert names_agree("Adena Health System", ["ADENA REGIONAL MEDICAL CENTER"])
    assert not names_agree("St Lukes Miners Memorial Hospital", ["Fort Memorial Hospital"])
    assert not names_agree("Memorial Hospital Inc", ["Fort Memorial Hospital"])  # nothing distinctive


def test_part_v_listing_by_name_or_city():
    sh = parse_rendered(page(FACILITY))
    assert listed_in_part_v(sh, ["Fort Memorial Hospital"], []) == ["FORT MEMORIAL HOSPITAL"]
    assert listed_in_part_v(sh, ["Unrelated"], [("Fort Atkinson", "WI")]) == ["FORT MEMORIAL HOSPITAL"]
    assert listed_in_part_v(sh, ["Unrelated"], [("Madison", "WI")]) == []


def test_system_pass_needs_the_facility_name_in_part_v_not_just_the_city():
    from scripts.schedule_h_batch import listed_by_name

    sh = parse_rendered(page(FACILITY))
    assert listed_by_name(sh, "FORT MEMORIAL HOSPITAL", "WI") == "FORT MEMORIAL HOSPITAL"
    assert listed_by_name(sh, "FORT ATKINSON SURGERY CENTER", "WI") is None  # same city, different facility
    assert listed_by_name(sh, "FORT MEMORIAL HOSPITAL", "MN") is None  # same name, other state


def test_part_v_listing_needs_the_same_distinctive_words():
    # Found Nov 24: one-way matching let a joint venture's filing stand in for the parent system.
    lsu = parse_rendered(page(span(P + "HospitalFacilitiesGrp[1]/BusinessName[1]/BusinessNameLine1Txt[1]",
                                   "OCHSNER LSU HEALTH SHREVEPORT")))
    assert listed_in_part_v(lsu, ["OCHSNER MEDICAL CENTER - KENNER"], []) == []


def test_foundations_are_tried_last_not_dropped():
    from scripts.schedule_h_batch import candidate_order

    names = ["Ochsner Clinic Foundation", "Ochsner Health Foundation Fund", "Ochsner LSU Health System"]
    ordered = candidate_order([{"name": n} for n in names])
    assert [o["name"] for o in ordered][-1] == "Ochsner Clinic Foundation"
    assert "Ochsner Health Foundation Fund" not in [o["name"] for o in ordered]  # funds/trusts still never count
