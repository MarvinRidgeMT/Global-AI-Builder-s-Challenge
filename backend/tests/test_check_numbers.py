"""scripts/check_numbers.py: every measured number in DEVPOST/README must be backed by RESULTS or eval/results."""

from scripts import check_numbers


def test_finds_scores_costs_and_timings_but_not_dates():
    found = check_numbers.numbers_in("AI 57/60 vs 37 of 60, $0.0098 and 2.8 s per bill, on 11/22/2026")
    assert {"57/60", "37/60", "$0.0098", "2.8 s"} <= set(found)
    assert "11/22" not in found and "22/2026" not in found


def test_a_made_up_number_is_caught(tmp_path):
    doc = tmp_path / "DEVPOST.md"
    doc.write_text("Bill fields correct: 58/61, in 47.9 s for $0.0041.")
    tmp_path_rel = check_numbers.REPO / "docs" / "_check_numbers_probe.md"
    tmp_path_rel.write_text(doc.read_text())
    try:
        bad = check_numbers.unbacked([tmp_path_rel])
    finally:
        tmp_path_rel.unlink()
    assert set(bad["docs/_check_numbers_probe.md"]) == {"58/61", "47.9 s", "$0.0041"}  # not 59/60: that is a real RESULTS number now (messy documents)


def test_the_real_docs_pass():
    assert check_numbers.unbacked() == {}
