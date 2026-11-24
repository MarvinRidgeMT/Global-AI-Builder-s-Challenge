"""The messy-document score rule (eval/bench_messy_bills.score) — it produces the RESULTS headline, so it is tested."""

from eval.bench_messy_bills import load_truths, score

TRUTH = {
    "fields": {"hospital_name": "Fort HealthCare", "hospital_address": None, "amount_due": "2410.50",
               "service_date": "2026-09-14", "account_number": "FH 7741-2290"},
    "pages": {"hospital_name": 1, "amount_due": 2},
    "expected": {"actions": ["continue"]},
}


def out(action="continue", confirm=(), **fields):
    base = {"hospital_name": "Fort HealthCare", "hospital_address": None, "amount_due": 241050,
            "service_date": "2026-09-14", "account_number": "FH 7741-2290"}
    base.update(fields)
    return {"fields": {k: {"value": v if not isinstance(v, int) else str(v), "normalized": v if isinstance(v, int) else None}
                       for k, v in base.items()},
            "fields_to_confirm": list(confirm), "triage": {"action": action, "params": {}}}


def test_right_action_and_values_is_handled():
    s = score(TRUTH, out())
    assert s["handled"] and s["fields_correct"] == 4 and s["fields_scored"] == 4


def test_wrong_action_is_a_miss():
    assert not score(TRUTH, out(action="request_itemized"))["handled"]


def test_wrong_value_sent_to_confirm_is_fine_but_counts_as_a_field_miss():
    s = score(TRUTH, out(confirm=["amount_due"], amount_due=999))
    assert s["handled"] and s["fields_correct"] == 3


def test_wrong_value_not_confirmed_is_a_miss():
    s = score(TRUTH, out(amount_due=999))
    assert not s["handled"] and "amount_due wrong" in s["misses"][0]


def test_invented_value_for_an_unprinted_field_is_a_miss_unless_confirmed():
    assert not score(TRUTH, out(hospital_address="1 Made Up St"))["handled"]
    assert score(TRUTH, out(hospital_address="1 Made Up St", confirm=["hospital_address"]))["handled"]


def test_holding_action_needs_every_value_confirmed_too():
    """The patient can override a holding screen, so a wrong value must be in fields_to_confirm there as well."""
    truth = {**TRUTH, "expected": {"actions": ["add_page"]}}
    assert not score(truth, out(action="add_page", amount_due=999))["handled"]
    assert score(truth, out(action="add_page", amount_due=999, confirm=["amount_due"]))["handled"]


def test_must_not_use_amount():
    truth = {**TRUTH, "expected": {"actions": ["continue"], "must_not_use_cents": [5000]}}
    truth["fields"] = {**TRUTH["fields"], "amount_due": None}
    assert not score(truth, out(amount_due=5000))["handled"]


def test_page_provenance_is_checked():
    truth = {**TRUTH, "expected": {"actions": ["continue"], "pages_must_match": True}}
    good = {**out(), "pages": {"field_pages": {"hospital_name": [1], "amount_due": [2]}}}
    bad = {**out(), "pages": {"field_pages": {"hospital_name": [1], "amount_due": [1]}}}
    assert score(truth, good)["handled"] and not score(truth, bad)["handled"]


def test_every_truth_file_is_scoreable():
    truths = load_truths()
    assert len(truths) == 16 and len({t["case"] for t in truths}) == 15
    for t in truths:
        assert t["expected"]["actions"], t["name"]
        score(t, out(action=t["expected"]["actions"][0]))  # no KeyError on any truth file
