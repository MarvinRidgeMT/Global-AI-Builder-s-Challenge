"""eval/irs_vs_policy.py: plain-code agreement between a read policy and the IRS filing (never a verdict)."""

from eval.irs_vs_policy import compare


def _rules(free, discount, conf=0.9, date="2025-01-01"):
    ev = {"quote": "q", "page": 1, "confidence": conf}
    return {"policy_effective_date": date, "free_care": {"fpl_max_percent": free, "evidence": ev},
            "discount": {"fpl_max_percent": discount, "evidence": ev}}


def _irs(free, discount, ein="1", year="2024", other=None, level="facility"):
    return {"cms_id": "x", "facility_name": "F", "org_name": "O", "ein": ein, "tax_year": year,
            "free_care_fpl_percent": free, "discounted_care_fpl_percent": discount, "other_text": other,
            "value_level": level, "filing_view_url": "u"}


def test_agree_disagree_and_not_comparable():
    row = compare("p", _rules(200.0, 400.0), [_irs(200, 300)], "test")
    assert row["free_care"]["status"] == "agree"
    assert row["discount"]["status"] == "disagree" and row["discount"]["irs_percents"] == [300]
    assert compare("p", _rules(None, 400.0), [_irs(200, None)], "test")["free_care"]["status"] == "not_comparable"


def test_reason_categories_are_labels_for_review():
    several = compare("p", _rules(200.0, 400.0), [_irs(200, 300, ein="1"), _irs(200, 400, ein="2")], "t")
    assert several["discount"]["reason"] == "system_vs_facility"
    older = compare("p", _rules(200.0, 400.0, date="2026-03-01"), [_irs(250, 400, year="2024")], "t")
    assert older["free_care"]["reason"].startswith("different_year")
    low = compare("p", _rules(200.0, 400.0, conf=0.6), [_irs(250, 400)], "t")
    assert low["free_care"]["reason"].startswith("possible_parse_issue")
    org = compare("p", _rules(200.0, 400.0), [_irs(250, 400, level="organization")], "t")
    assert org["free_care"]["reason"] == "other_criteria_or_org_level_answer"
