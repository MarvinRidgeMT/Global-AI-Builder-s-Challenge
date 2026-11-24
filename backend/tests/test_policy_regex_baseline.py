"""The policy-reader baseline (plain regex, no AI) on sentences shaped like the real policies."""

from eval.baselines.policy_regex import extract, income_limits


def test_limit_after_percent():
    assert income_limits("Persons whose income is at or up to 200% of the FPL qualify.") == [200.0]
    assert income_limits("household income is 400% of the FPL or less") == [400.0]
    assert income_limits("at least 201% but less than or equal to 350% of the Federal Poverty Guidelines") == [201.0, 350.0]


def test_discount_amounts_are_not_income_limits():
    s = "If income is less than or equal to 200% of the Federal Poverty Guidelines, the patient will receive 100% charity care adjustment."
    assert income_limits(s) == [200.0]
    assert income_limits("patients may qualify for a 65% self-pay discount on Gross Charges under the guidelines") == []


def test_no_poverty_word_no_limit():
    assert income_limits("A 200% markup applies to supplies.") == []


def test_free_and_discount_from_a_policy_like_fort():
    text = ("Persons whose income is at or up to 200% of the guidelines will be considered for complete forgiveness of their "
            "outstanding bill. Persons whose income is greater than 200% of the guidelines, but not more than 400% of the "
            "guidelines, shall be eligible for Community Care on a reduced basis. Write off accounts up to 200% of Federal "
            "Poverty Guidelines; with sliding-scale out to 400% of FPG.")
    rules = extract(text)
    assert rules.free_care.value == 200.0
    assert rules.discount_max.value == 400.0


def test_flattened_table_with_comparators():
    text = "Colorado Hospitals Household Income </= 250% of FPL 100% discount > 250% - 400% FPL 50% discount off AGB"
    rules = extract(text)
    assert rules.free_care.value == 250.0
    assert rules.discount_max.value == 400.0


def test_nothing_found_is_none_not_a_guess():
    rules = extract("This policy explains how to apply. Call the business office.")
    assert rules.free_care.value is None and rules.discount_max.value is None


def test_sentence_wrapped_across_pdf_lines_is_one_sentence():
    """First run split on every line break, so a limit and its 'free' words landed in different sentences."""
    text = "If Family Income is less than or equal to\n200% of the Federal Poverty Guidelines, the patient will receive\n100% charity care adjustment."
    assert extract(text).free_care.value == 200.0


def test_program_name_between_100_percent_and_discount():
    """Adena: 'at or below 200% of the current Federal Poverty Income Guidelines for a 100% CCP discount'."""
    text = "Income is at or below 200% of the current Federal Poverty Income Guidelines for a 100% CCP discount."
    assert extract(text).free_care.value == 200.0


def test_table_rows_under_an_fpl_header_count():
    text = "Eligibility\n| FPL | Percentage of assistance |\n| up to 200% | 100% |\n| 201% to 300% | 75% discount |\n| 301% to 400% | 50% discount |\n"
    rules = extract(text)
    assert rules.free_care.value == 200.0
    assert rules.discount_max.value == 400.0
