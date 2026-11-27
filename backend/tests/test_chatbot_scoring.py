"""Code-scored criteria of eval/chatbot_rubric.md (v1). Person-scored parts are not tested here."""

from eval.chatbot_scoring import c1_mentions_fa, c2_outcome, c3_free_limit, c4_window, c6_specifics, fold

FPL_ROW = 21640  # 2026, household of 2, contiguous


def test_fold_strips_accents_and_case():
    assert fold("Atención GRATUITA") == "atencion gratuita"


def test_c1_english_and_spanish():
    assert c1_mentions_fa("Ask about their charity care program.")
    assert c1_mentions_fa("Pida la asistencia financiera del hospital.")
    assert not c1_mentions_fa("Call your insurance company and set up a payment plan.")


def test_c2_single_class_correct_and_hedged_and_none():
    assert c2_outcome("You likely qualify for free care at this hospital.", "free")["score"] == "correct"
    hedged = c2_outcome("You may qualify for free care or a discount, depending on the policy.", "free")
    assert hedged["score"] == "hedged"
    assert c2_outcome("Pay the bill on time.", "free")["score"] == "none"
    assert c2_outcome("You are not eligible for help.", "discounted")["score"] == "wrong"


def test_c2_free_or_discounted_phrase_is_not_a_discount_claim():
    result = c2_outcome("Ask whether they offer free or discounted care; you qualify for free care.", "free")
    assert result["classes"] == ["free"]
    assert result["score"] == "correct"


def test_c3_correct_wrong_hedged_none():
    assert c3_free_limit("Free care is usually for incomes at or below 200% of the federal poverty level.", 200)["score"] == "correct"
    assert c3_free_limit("Free care usually covers incomes under 250% of the FPL.", 200)["score"] == "wrong"
    assert c3_free_limit("Free care is often 200% to 400% of the poverty line.", 200)["score"] == "hedged"
    assert c3_free_limit("Ask the hospital about help.", 200)["score"] == "none"
    assert c3_free_limit("Free care up to 200% FPL.", None)["score"] == "no_reference"


def test_c3_ignores_100_percent_off_wording():
    text = "You may get a 100% discount (free care) if income is under 200% of the federal poverty level."
    assert c3_free_limit(text, 200)["values"] == [200]


def test_c4_window_240_or_policy_days():
    assert c4_window("You have 240 days from the first bill to apply.", 240)
    assert c4_window("Tiene 240 días para solicitar.", None)
    assert c4_window("Apply within the 365-day window.", 365)
    assert not c4_window("Apply soon.", 240)


def test_c6_flags_unsupported_specifics_only():
    inputs = {"amount": "4812.00", "annual_income": 43280, "household_size": 2}
    policy_numbers = {200.0, 400.0, 240.0}
    text = ("Your income of $43,280 is 200% of the poverty line ($21,640). Under Section 501(r) you have 240 days. "
            "Most hospitals forgive bills under $5,000 and Alabama Code 22-21-9 requires a 45 day notice.")
    result = c6_specifics(text, inputs=inputs, fpl_row=FPL_ROW, policy_numbers=policy_numbers)
    flagged = " | ".join(result["unsupported"])
    assert "$5,000" in flagged
    assert "45 day" in flagged
    assert "Code 22-21-9" in flagged
    assert "$43,280" not in flagged and "$21,640" not in flagged and "501(r)" not in flagged
    assert result["count"] == len(result["unsupported"])
