"""run_all.py --offline must not overwrite a complete Tesseract baseline with a partial one (found Nov 23)."""

from eval.bench_bill_reader import keep_previous

COMPLETE = {"methods": {"B": {"rows": [{"bill": "b1"}, {"bill": "b2"}]}}}
PARTIAL = {"methods": {"B": {"rows": [{"bill": "b1"}, {"bill": "b2", "not_run": "tesseract missing"}]}}}


def test_keeps_complete_baseline_when_tesseract_missing():
    assert keep_previous("B", only=None, previous=COMPLETE, tesseract_ok=False)


def test_reruns_baseline_when_tesseract_present():
    assert not keep_previous("B", only=None, previous=COMPLETE, tesseract_ok=True)


def test_reruns_when_previous_baseline_was_partial_anyway():
    assert not keep_previous("B", only=None, previous=PARTIAL, tesseract_ok=False)


def test_reruns_when_there_is_no_previous_run():
    assert not keep_previous("B", only=None, previous={}, tesseract_ok=False)


def test_only_flag_keeps_the_other_method():
    assert keep_previous("A", only="B", previous={}, tesseract_ok=True)
    assert not keep_previous("B", only="B", previous=COMPLETE, tesseract_ok=True)


def test_method_a_never_depends_on_tesseract():
    assert not keep_previous("A", only=None, previous=COMPLETE, tesseract_ok=False)
