"""L2: "your hospital may have to screen you automatically". Information only; never part of the eligibility call.

A state's `presumptive` block reaches the result screen and the cover letter only when a person has verified it
(`verified_by` set) and it is already in effect (`effective` <= today). Everything else stays hidden.
"""

from datetime import date

import pdfplumber
import io
import pytest
from fastapi.testclient import TestClient

from backend import packet, policy_facts
from backend.app import app

client = TestClient(app)
TODAY = date(2026, 11, 24)
NC_SLUG = "duke-university-health-system"
SENTENCE_EN = "Please also screen my account for presumptive eligibility under"


def _block(**over: str) -> dict[str, str]:
    base = {
        "summary_en": "Fixture summary",
        "summary_es": "Resumen de prueba",
        "citation": "Fixture Code §1",
        "url": "https://example.gov/fixture",
        "effective": "2026-01-01",
        "checked_on": "2026-11-24",
        "verified_by": "B, 2026-11-24",
    }
    return {**base, **over}


def _rows(block: dict[str, str]) -> dict[str, dict]:
    return {
        "NC": {"state": "NC", "name_en": "North Carolina", "name_es": "Carolina del Norte", "presumptive_only": True,
               "presumptive": block},
        "MD": {"state": "MD", "name_en": "Maryland", "name_es": "Maryland", "summary_en": "s", "summary_es": "s",
               "citation": "c", "url": "https://example.gov", "checked_on": "2026-11-22", "presumptive": block},
    }


@pytest.fixture
def laws(monkeypatch):
    def use(block: dict[str, str]) -> None:
        monkeypatch.setattr(policy_facts, "_state_laws", lambda: _rows(block))
    return use


def test_unverified_entry_is_hidden(laws):
    laws(_block(verified_by=""))
    assert policy_facts.state_law("MD", today=TODAY)["presumptive"] is None
    assert policy_facts.state_law("NC", today=TODAY) is None  # nothing else to show for a presumptive-only row


def test_future_effective_date_is_hidden(laws):
    laws(_block(effective="2027-07-01"))
    assert policy_facts.state_law("MD", today=TODAY)["presumptive"] is None
    assert policy_facts.state_law("MD", today=date(2027, 7, 1))["presumptive"]["citation"] == "Fixture Code §1"


def test_verified_entry_is_shown(laws):
    laws(_block())
    law = policy_facts.state_law("NC", today=TODAY)
    assert law["presumptive_only"] is True
    assert law["presumptive"]["citation"] == "Fixture Code §1"
    assert law["presumptive"]["verified_by"] == "B, 2026-11-24"


def test_missing_or_bad_dates_are_hidden(laws):
    laws(_block(effective=""))
    assert policy_facts.state_law("MD", today=TODAY)["presumptive"] is None
    laws(_block(effective="TODO(B)"))
    assert policy_facts.state_law("MD", today=TODAY)["presumptive"] is None


def test_state_law_does_not_mutate_the_cached_rows(laws):
    laws(_block(verified_by=""))
    rows = policy_facts._state_laws()
    policy_facts.state_law("MD", today=TODAY)
    assert rows["MD"]["presumptive"]["summary_en"] == "Fixture summary"


def test_live_file_shows_only_verified_and_in_effect_blocks():
    today = date.today()
    for code, row in policy_facts._state_laws().items():
        block = row.get("presumptive")
        shown = policy_facts.state_law(code, today=today)
        expected = bool(block and block["verified_by"].strip() and block["effective"] and
                        date.fromisoformat(block["effective"]) <= today)
        assert (shown is not None and shown.get("presumptive") is not None) == expected, code


def test_facts_api_hides_unverified_screening(laws):
    laws(_block(verified_by=""))
    assert client.get("/api/policy/facts", params={"slug": NC_SLUG}).json()["data"]["state_law"] is None
    laws(_block())
    law = client.get("/api/policy/facts", params={"slug": NC_SLUG}).json()["data"]["state_law"]
    assert law["presumptive"]["citation"] == "Fixture Code §1"


def _pdf_text(pdf: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        return " ".join(" ".join((page.extract_text() or "") for page in doc.pages).split())


BILL = {"hospital_name": "Duke", "hospital_address": "", "amount_due": "$100.00", "service_date": "Feb 2, 2026",
        "account_number": "FAKE1"}


@pytest.mark.parametrize("lang,sentence", [
    ("en", "Please also screen my account for presumptive eligibility under Fixture Code §1."),
    ("es", "Por favor, revisen también mi cuenta para la elegibilidad presunta según Fixture Code §1."),
])
def test_cover_letter_sentence_only_with_a_citation(lang, sentence):
    kwargs = dict(bill=BILL, hospital_name="Duke", household_size=2, annual_income=1, percent_of_fpl=1,
                  fpl_year=2026, quote="", page=None, source_url=None, how_to_apply=None, lang=lang)
    assert sentence in _pdf_text(packet.build_packet(**kwargs, presumptive_citation="Fixture Code §1"))
    assert "presumptive" not in _pdf_text(packet.build_packet(**kwargs)).lower()
    assert "presunta" not in _pdf_text(packet.build_packet(**kwargs)).lower()


PACKET_BODY = {
    "bill": BILL,
    "hospital_slug": NC_SLUG,
    "household_size": 2,
    "annual_income": 20000,
    "eligibility": {"status": "likely_free", "percent_of_fpl": 98.0, "quote": "", "page": None, "fpl_year": 2026},
}


def test_packet_api_adds_the_sentence_only_when_verified(laws):
    laws(_block(verified_by=""))
    res = client.post("/api/packet", json=PACKET_BODY)
    assert res.status_code == 200
    assert SENTENCE_EN not in _pdf_text(res.content)
    laws(_block())
    assert SENTENCE_EN in _pdf_text(client.post("/api/packet", json=PACKET_BODY).content)
