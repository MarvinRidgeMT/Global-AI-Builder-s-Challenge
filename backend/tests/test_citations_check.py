"""eval/citations_check.py: parsing cited answers and comparing them with the reader, by plain code (no API)."""

from eval.citations_check import parse, score


def _cite(text, start, end):
    return {"cited_text": text, "start_page_number": start, "end_page_number": end, "type": "page_location"}


BLOCKS = [
    {"text": "FREE: 200%", "citations": []},
    {"text": " ", "citations": [_cite("Free care for income at or below 200% FPL.", 4, 5)]},
    {"text": "\nDISCOUNT: 400%", "citations": [_cite("Discounts up to 400% of FPL.", 4, 6)]},
]


def test_parse_attaches_citations_to_their_line_and_expands_exclusive_pages():
    parsed = parse(BLOCKS)
    assert parsed["free_care"]["percent"] == 200 and parsed["free_care"]["pages"] == [4]
    assert parsed["discount"]["percent"] == 400 and parsed["discount"]["pages"] == [4, 5]


def test_none_is_parsed_as_no_number():
    parsed = parse([{"text": "FREE: NONE\nDISCOUNT: 300%", "citations": []}])
    assert parsed["free_care"]["percent"] is None and parsed["discount"]["percent"] == 300


def test_score_agreement_same_page_and_number_in_cited_text():
    reader = {"free_care": {"percent": 200, "page": 4, "verified": True, "quote": "q"},
              "discount": {"percent": 350, "page": 9, "verified": True, "quote": "q"}}
    s = score(reader, parse(BLOCKS))
    assert s["free_care"]["agree"] and s["free_care"]["same_page"] and s["free_care"]["number_in_cited_text"]
    assert not s["discount"]["agree"] and s["discount"]["same_page"] is False


def test_both_none_counts_as_not_comparable():
    reader = {k: {"percent": None, "page": None, "verified": None, "quote": None} for k in ("free_care", "discount")}
    s = score(reader, parse([{"text": "FREE: NONE\nDISCOUNT: NONE", "citations": []}]))
    assert s["free_care"]["comparable"] is False and s["free_care"]["same_page"] is None


def test_label_and_value_in_separate_blocks_as_the_api_returns_them():
    blocks = [{"text": "FREE: ", "citations": []},
              {"text": "200%", "citations": [_cite("100% discount at or below 200% of FPL", 2, 3)]},
              {"text": " (policy)\nDISCOUNT: ", "citations": []},
              {"text": "400%", "citations": [_cite("67% discount for 201%-400%", 2, 3)]}]
    parsed = parse(blocks)
    assert parsed["free_care"]["percent"] == 200 and parsed["free_care"]["pages"] == [2]
    assert parsed["discount"]["percent"] == 400 and parsed["discount"]["pages"] == [2]


def test_first_stated_value_is_the_answer_and_all_values_are_kept():
    blocks = [{"text": "FREE: under 200% of FPL outside Colorado; up to 250% of FPL in Colorado\nDISCOUNT: NONE",
               "citations": []}]
    parsed = parse(blocks)
    assert parsed["free_care"]["percent"] == 200 and parsed["free_care"]["all_percents"] == [200, 250]
    assert parsed["discount"]["percent"] is None
