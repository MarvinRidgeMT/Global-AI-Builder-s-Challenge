import pytest
from fastapi.testclient import TestClient

from backend import app as app_module
from backend.policy_reader import fetch
from backend.policy_reader.reader import ReadResult
from backend.policy_reader.schema import PolicyRules
from backend.tests.pdf_factory import make_pdf
from backend.tests.test_policy_reader import FIXTURE


@pytest.mark.parametrize("url", ["http://127.0.0.1/x.pdf", "http://localhost/x.pdf", "http://169.254.169.254/latest", "file:///etc/passwd", "ftp://example.org/a.pdf"])
def test_fetch_blocks_private_and_non_http(url):
    with pytest.raises(fetch.FetchError):
        fetch.fetch_policy_pdf(url)


def test_policy_pdf_is_chosen_over_the_application_form_listed_first():
    """Brattleboro Memorial (VT), live-mode check on 2026-11-23: the page lists the application form first, so the old
    first-match rule downloaded the form and live mode said "doesn't look like a policy"."""
    html = """
      <a href="https://www.bmhvt.org/wp-content/uploads/Financial-Assistance-Application_Sept-2026.pdf">Apply</a>
      <a href="https://www.bmhvt.org/wp-content/uploads/PATIENT-FINANCIAL-ASSISTANCE-POLICY-updated-08.15.26.pdf">Policy</a>
      <a href="https://www.bmhvt.org/wp-content/uploads/Financial-Assistance-Policy-Plain-Language-Summary-Sept-2026.pdf">Summary</a>
    """
    assert fetch._find_policy_pdf_link(html, "https://www.bmhvt.org/") == \
        "https://www.bmhvt.org/wp-content/uploads/PATIENT-FINANCIAL-ASSISTANCE-POLICY-updated-08.15.26.pdf"


def test_information_in_a_link_is_not_mistaken_for_a_form():
    html = ('<a href="/fap-application-form.pdf">Apply</a>'
            '<a href="/financial-assistance-information.pdf">Info</a>')
    assert fetch._find_policy_pdf_link(html, "https://h.example.org/") == "https://h.example.org/financial-assistance-information.pdf"


def test_application_form_is_still_used_when_it_is_the_only_pdf():
    html = '<a href="/forms/financial-assistance-application.pdf">Apply</a>'
    assert fetch._find_policy_pdf_link(html, "https://h.example.org/") == "https://h.example.org/forms/financial-assistance-application.pdf"


def test_finds_fap_pdf_link_on_html_page():
    html = '<a href="/docs/menu.pdf">menu</a> <a href="/docs/Financial-Assistance-Policy.pdf">FAP</a>'
    assert fetch._find_policy_pdf_link(html, "https://hosp.example.org/billing/") == "https://hosp.example.org/docs/Financial-Assistance-Policy.pdf"


client = TestClient(app_module.app)


def test_api_rejects_non_pdf_upload():
    resp = client.post("/api/policy/read", files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert resp.status_code == 400


def test_api_rejects_bad_content_type():
    resp = client.post("/api/policy/read", content=b"x", headers={"content-type": "text/plain"})
    assert resp.status_code == 415


def test_api_upload_returns_rules_envelope(monkeypatch):
    rules = PolicyRules.model_validate_json(FIXTURE.read_text())
    monkeypatch.setattr(app_module, "read_policy", lambda pdf, **kw: ReadResult(rules=rules, cached=True, seconds=0.0))
    pdf = make_pdf(["Financial assistance policy"])  # a real (tiny) PDF: uploads are checked before reading (S5)
    resp = client.post("/api/policy/read", files={"file": ("p.pdf", pdf, "application/pdf")})
    body = resp.json()
    assert resp.status_code == 200 and body["success"] is True
    assert body["data"]["rules"]["free_care"]["fpl_max_percent"] == 200
