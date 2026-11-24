"""scripts/hand_check_json.py: the "Hand-checked by the team" chip never shows a number nobody checked."""

import csv
import json

from scripts import hand_check_json

COLUMNS = ["url", "hospital", "field", "reader_value", "page", "confidence", "quote_found", "needs_checking",
           "reader_quote", "hand_check_value", "reader_right", "checked_by"]
URL = "https://example.org/fap.pdf"


def _csv(tmp_path, rows):
    path = tmp_path / "live_mode_check.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLUMNS})
    return path


def _row(field, right="", by=""):
    return {"url": URL, "hospital": "Example Hospital", "field": field, "reader_right": right, "checked_by": by}


def test_nothing_checked_yet_means_zero_checked_not_a_score(tmp_path):
    out = hand_check_json.build(_csv(tmp_path, [_row("free_care"), _row("discount")]))
    assert out["policies"][URL] == {"hospital": "Example Hospital", "fields": 2, "checked": 0, "reader_right": 0}


def test_a_row_counts_only_with_a_checker_and_a_yes_or_no(tmp_path):
    rows = [
        _row("free_care", "yes", "B"),
        _row("discount", "no", "C"),
        _row("asset_test", "yes", ""),  # no checker: doesn't count
        _row("residency", "maybe", "B"),  # not yes/no: doesn't count
        _row("application_window", "", "B"),  # no verdict: doesn't count
    ]
    out = hand_check_json.build(_csv(tmp_path, rows))
    assert out["policies"][URL] == {"hospital": "Example Hospital", "fields": 5, "checked": 2, "reader_right": 1}


def test_yes_no_are_read_case_insensitively(tmp_path):
    out = hand_check_json.build(_csv(tmp_path, [_row("free_care", " YES ", "B"), _row("discount", "No", "B")]))
    assert out["policies"][URL]["checked"] == 2 and out["policies"][URL]["reader_right"] == 1


def test_main_writes_the_json(tmp_path):
    src = _csv(tmp_path, [_row("free_care", "yes", "B")])
    dest = tmp_path / "hand_check.json"
    assert hand_check_json.main(["--csv", str(src), "--out", str(dest)]) == 0
    assert json.loads(dest.read_text())["policies"][URL]["reader_right"] == 1


def test_the_committed_json_matches_the_csv():
    """frontend/public/hand_check.json must be regenerated whenever the CSV changes."""
    committed = json.loads(hand_check_json.DEFAULT_OUT.read_text())
    assert committed == hand_check_json.build(hand_check_json.DEFAULT_CSV)
