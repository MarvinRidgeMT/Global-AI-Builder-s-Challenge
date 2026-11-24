"""eval/live_mode_check.py: a re-run keeps the person's hand checks; the status counts only checked rows."""

from eval import live_mode_check as lmc

ROW = {"url": "https://h.example.org/fap.pdf", "hospital": "H", "fields": {
    "free_care": {"value": "250.0", "page": 3, "confidence": 0.95, "verified": True, "needs_checking": False, "source_quote": "q"},
    "residency": {"value": "not stated", "page": None, "confidence": 0.85, "verified": None, "needs_checking": False, "source_quote": None}}}
FAILED = {"url": "https://js.example.org/", "error": "no financial assistance policy found on that page", "code": "no_pdf_link"}


def test_nothing_checked_yet(tmp_path):
    path = tmp_path / "live.csv"
    lmc.write_csv([ROW, FAILED], path)
    assert lmc.hand_check_status(path) == {"checked": 0, "right": 0, "fields": 2,
                                           "by_url": {ROW["url"]: {"checked": 0, "right": 0, "fields": 2}}}


def test_rerun_keeps_hand_checks(tmp_path):
    path = tmp_path / "live.csv"
    lmc.write_csv([ROW], path)
    text = path.read_text().replace("250.0,3,0.95,True,False,q,,,", "250.0,3,0.95,True,False,q,250,yes,A")
    path.write_text(text)
    lmc.write_csv([ROW], path)  # re-run
    status = lmc.hand_check_status(path)
    assert status["checked"] == 1 and status["right"] == 1
    assert "250,yes,A" in path.read_text()


def test_unsigned_check_does_not_count(tmp_path):
    path = tmp_path / "live.csv"
    lmc.write_csv([ROW], path)
    path.write_text(path.read_text().replace("250.0,3,0.95,True,False,q,,,", "250.0,3,0.95,True,False,q,250,yes,"))
    assert lmc.hand_check_status(path)["checked"] == 0
