"""scripts/irs/link_irs_to_cms.py: conservative IRS -> CMS linking (same state, ZIP5, name rule, street tiebreak)."""

from scripts.irs.link_irs_to_cms import link


def covers(irs_name: str, cms_name: str) -> bool:
    """Stand-in for backend.hospital_names.covers_distinctive (the real rule ships with #17)."""
    generic = {"hospital", "medical", "center", "health"}
    need = [w for w in cms_name.lower().split() if w not in generic]
    return bool(need) and all(w in irs_name.lower().split() for w in need)


def _dataset(*facilities):
    orgs = {f["object_id"]: {"org_name": "ORG", "tax_year": "2024"} for f in facilities}
    return {"orgs": orgs, "facilities": list(facilities)}


def _fac(idx, name, state, zip5, street, obj="O1"):
    return {"object_id": obj, "facility_index": idx, "ein": "000000001", "facility_name": name, "state": state,
            "zip5": zip5, "street": street}


def _cms(ccn, name, state, zip5, address):
    return {"ccn": ccn, "name": name, "state": state, "zip5": zip5, "address": address}


def test_links_same_state_zip_and_name():
    links, unmatched = link(_dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST")),
                            [_cms("360001", "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST")], covers)
    assert links["360001"]["match_type"] == "zip_name" and not unmatched


def test_never_links_across_states_even_with_same_zip_and_name():
    links, unmatched = link(_dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST")),
                            [_cms("360001", "ALPHA HOSPITAL", "KY", "45001", "1 MAIN ST")], covers)
    assert links == {} and unmatched[0]["reason"] == "no_cms_hospital_in_zip"


def test_street_number_breaks_a_tie_otherwise_ambiguous():
    cms = [_cms("1", "ALPHA HOSPITAL", "OH", "45001", "10 A ST"), _cms("2", "ALPHA HOSPITAL", "OH", "45001", "20 B ST")]
    links, _ = link(_dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "20 B ST")), cms, covers)
    assert list(links) == ["2"] and links["2"]["match_type"] == "zip_name_street_number"
    links, unmatched = link(_dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "99 C ST")), cms, covers)
    assert links == {} and unmatched[0]["reason"] == "ambiguous_several_cms"


def test_name_rule_failure_goes_to_unmatched():
    links, unmatched = link(_dataset(_fac(1, "BETA HOSPITAL", "OH", "45001", "1 MAIN ST")),
                            [_cms("360001", "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST")], covers)
    assert links == {} and unmatched[0]["reason"] == "name_rule_failed"


def test_many_to_one_keeps_only_a_unique_street_match():
    cms = [_cms("360001", "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST")]
    two = _dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "1 MAIN ST"), _fac(2, "ALPHA HOSPITAL", "OH", "45001", "5 SIDE ST"))
    links, unmatched = link(two, cms, covers)
    assert links["360001"]["facility_index"] == 1
    assert [u["reason"] for u in unmatched] == ["cms_claimed_by_several_irs_facilities"]
    neither = _dataset(_fac(1, "ALPHA HOSPITAL", "OH", "45001", "7 X ST"), _fac(2, "ALPHA HOSPITAL", "OH", "45001", "8 Y ST"))
    links, unmatched = link(neither, cms, covers)
    assert links == {} and len(unmatched) == 2
