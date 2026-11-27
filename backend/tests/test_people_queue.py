"""scripts/people_queue.py reads progress from the files people fill in, never writes them, and lists every
TODO(team…)/TODO(A|B|C) line that no task covers."""

import csv

from scripts import people_queue as pq


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_csv_progress_counts_only_rows_with_every_answer_column(tmp_path, monkeypatch):
    monkeypatch.setattr(pq, "REPO", tmp_path)
    _write(tmp_path / "k.csv", [{"is_correct": "yes", "verified_by": "B"}, {"is_correct": "no", "verified_by": ""},
                                {"is_correct": "TODO(team)", "verified_by": "B"}])
    before = (tmp_path / "k.csv").read_text()
    p = pq.csv_progress("k.csv", "is_correct", "verified_by")()
    assert (p.done, p.total, p.finished) == (1, 3, False)
    assert (tmp_path / "k.csv").read_text() == before  # read only


def test_missing_file_is_not_started_not_done(tmp_path, monkeypatch):
    monkeypatch.setattr(pq, "REPO", tmp_path)
    p = pq.csv_progress("nope.csv", "a", missing_note="lands with PR #39")()
    assert not p.finished and "lands with PR #39" in p.text()


def test_timing_needs_a_number_and_a_name(tmp_path, monkeypatch):
    monkeypatch.setattr(pq, "REPO", tmp_path)
    _write(tmp_path / "eval" / "manual_timing.csv", [
        {"policy": "a.pdf", "reader": "B", "minutes_to_find_6_fields": "7.5", "notes": ""},
        {"policy": "b.pdf", "reader": "TODO(team)", "minutes_to_find_6_fields": "6", "notes": ""},
        {"policy": "c.pdf", "reader": "C", "minutes_to_find_6_fields": "TODO(team)", "notes": ""},
    ])
    assert pq.timing_progress().done == 1


def test_render_is_stable_and_starts_with_the_answer_key_command():
    first, second = pq.render(), pq.render()
    assert first == second
    assert pq.START in first.split("| # |")[0]
    ranks = [t.rank for t in pq.TASKS]
    assert len(ranks) == len(set(ranks))
