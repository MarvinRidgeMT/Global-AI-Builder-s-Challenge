"""eval/run_all.py: a step that can't even be imported is reported, and the other steps still run."""

from eval import run_all


def test_broken_eval_module_is_a_failed_step_not_a_crash(monkeypatch):
    """Graphify review: an ImportError used to abort the whole run before RESULTS.md was written."""
    ran = []
    monkeypatch.setattr(run_all, "run_pytest", lambda: ran.append("pytest"))
    monkeypatch.setattr(run_all, "_main_of", lambda name: (lambda argv: ran.append(name)) if name != "policy_grounding"
                        else run_all.__dict__["_broken"])
    run_all._broken = lambda argv: __import__("eval.no_such_module")
    errors = run_all.run_steps(offline=True, runs=1)
    assert errors["grounding"] and "No module named" in errors["grounding"]
    assert "run_households" in ran and "pytest" in ran


def test_confirm_stats_counts_wrong_fields_caught_and_missed():
    a = {"total": 60, "correct": 57, "wrong_and_not_sent_to_patient": 0, "fields_to_confirm": 6}
    assert run_all.confirm_stats(a) == {"wrong": 3, "caught": 3, "got_past": 0}
    leaky = {**a, "wrong_and_not_sent_to_patient": 1}
    assert run_all.confirm_stats(leaky)["got_past"] == 1
    assert "**1** of 3" in run_all.confirm_row(leaky, None)[1]


def test_failure_table_checks_its_tests_exist():
    assert run_all._test_exists("backend/tests/test_failures.py::test_tiny_photo_is_too_small")
    assert not run_all._test_exists("backend/tests/test_failures.py::test_no_such_test")
    assert not run_all._test_exists("backend/tests/no_such_file.py::test_x")
    assert all(len(row) == 4 and row[3] for row in run_all.FAILURES)


def test_manual_vs_billback_says_pending_until_stopwatch_rows():
    line = run_all.manual_vs_billback({"policies": [{"avg_seconds": 9.7}]}, {"status": "pending"})
    assert "pending" in line and "9.7 s" in line
