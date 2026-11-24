"""scripts/benchmark_card.py: every number on the video card comes from the results JSON."""

import copy

from eval.common import load_result
from scripts import benchmark_card


def test_card_numbers_follow_the_results_json():
    bench, pb = load_result("bench_bill_reader"), load_result("bench_policy_reader")
    svg = benchmark_card.card(bench, pb)
    _, stats = benchmark_card.run_all.bill_section(bench)
    assert f"{stats['a']['correct']}/{stats['a']['total']}" in svg
    changed = copy.deepcopy(pb)
    changed["summary"]["agree"] = 7
    assert f"7/{pb['summary']['fields_compared']}" in benchmark_card.card(bench, changed)


def test_pending_key_is_said_not_hidden():
    bench, pb = load_result("bench_bill_reader"), load_result("bench_policy_reader")
    pending = {**pb, "accuracy": {"status": "pending", "verified_fields": 0}}
    assert "being checked by a person" in benchmark_card.card(bench, pending)
    measured = {**pb, "accuracy": {"status": "measured", "verified_fields": 10, "ai_correct": 9, "baseline_correct": 6, "misses": []}}
    assert "AI 9/10, regex 6/10" in benchmark_card.card(bench, measured)
