"""eval/bench_policy_reader.py: agreement is reported until a person verifies; then both methods are scored."""

import csv

from eval import bench_policy_reader as bench

ROWS = [{"policy": "a", "hospital": "Hospital A", "fields": {
            "free_care": {"ai": 200.0, "baseline": 200.0, "agree": True},
            "discount_max": {"ai": 400.0, "baseline": None, "agree": False}}},
        {"policy": "b", "hospital": "Hospital B", "skipped": "policy PDF not saved in the repo"}]


def test_same_handles_none_and_rounding():
    assert bench.same(200, 200.0) and bench.same(None, None)
    assert not bench.same(200, None) and not bench.same(200, 250)


def test_no_verified_rows_is_pending(tmp_path):
    key = tmp_path / "key.csv"
    with key.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["hospital", "field", "reader_value", "correct_value", "is_correct", "verified_by"])
        w.writeheader()
        w.writerow({"hospital": "Hospital A", "field": "free_care %", "reader_value": "200", "is_correct": "yes", "verified_by": ""})
    assert bench.score(ROWS, bench.person_values(key)) == {"status": "pending", "verified_fields": 0}


def test_verified_rows_score_both_methods_and_list_misses(tmp_path):
    key = tmp_path / "key.csv"
    with key.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["hospital", "field", "reader_value", "correct_value", "is_correct", "verified_by"])
        w.writeheader()
        w.writerow({"hospital": "Hospital A", "field": "free_care %", "reader_value": "200", "is_correct": "yes", "verified_by": "B"})
        w.writerow({"hospital": "Hospital A", "field": "discount max %", "reader_value": "400", "correct_value": "not stated",
                    "is_correct": "no", "verified_by": "B"})
    result = bench.score(ROWS, bench.person_values(key))
    assert result["status"] == "measured" and result["verified_fields"] == 2
    assert result["ai_correct"] == 1 and result["baseline_correct"] == 2
    assert result["misses"] == [{"hospital": "Hospital A", "field": "discount_max", "person": None, "ai": 400.0, "baseline": None}]


def test_summary_counts_skipped_policies():
    s = bench.summarize(ROWS)
    assert s["policies"] == 2 and s["policies_compared"] == 1 and s["agree"] == 1 and s["fields_compared"] == 2
    assert s["skipped"] == [{"policy": "b", "reason": "policy PDF not saved in the repo"}]


def test_around_shows_the_number_in_a_long_sentence():
    sentence = "x " * 200 + "income at or below 250% of FPL" + " y" * 200
    assert "250% of FPL" in bench.around(sentence, 250.0, width=40)
