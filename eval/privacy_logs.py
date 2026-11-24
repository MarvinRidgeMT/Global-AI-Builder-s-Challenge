"""Privacy check: run the whole flow on fictional data with every log record captured at DEBUG, and look for
any patient value in the logs (bill fields, a patient name, income). Writes eval/results/privacy_logs.json.

    python eval/privacy_logs.py

No model calls (a fake model client returns the fictional values) and nothing is written except the result file.
Limit: this runs the app in-process (FastAPI TestClient), so a web server's access log (method + path) is not part
of it; no patient value is ever put in a URL (they travel in POST bodies), and test_privacy_logs.py checks that too.
"""

from __future__ import annotations

import io
import json
import logging
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from eval.common import run_meta, save_result  # noqa: E402

# Fictional patient values. Distinctive on purpose, so finding one in a log line can't be a coincidence.
PATIENT = {
    "hospital_address": "4417 Juniper Hollow Rd, Fort Atkinson, WI 53538",
    "amount_due": "$7,319.46",
    "service_date": "03/27/2026",
    "account_number": "ZQ-58301927",
    "patient_name": "Rosalind Q. Testperson",
    "annual_income": 38291.57,
}
# What we search the logs for: each value and the obvious ways it could be re-formatted.
NEEDLES: dict[str, tuple[str, ...]] = {
    "hospital_address": ("4417 Juniper Hollow", "Juniper Hollow"),
    "amount_due": ("7,319.46", "7319.46", "731946"),
    "service_date": ("03/27/2026", "2026-03-27"),
    "account_number": ("ZQ-58301927", "58301927"),
    "patient_name": ("Rosalind", "Testperson"),
    "annual_income": ("38291", "38,291"),
}
HOSPITAL_SLUG = "fort-healthcare-inc"
SAMPLE_PHOTO = REPO / "sample_bills" / "bill_01_clean.jpg"


def _fields(**overrides: Any) -> dict[str, dict[str, Any]]:
    values = {"hospital_name": "Fort HealthCare", "hospital_address": PATIENT["hospital_address"],
              "amount_due": PATIENT["amount_due"], "service_date": PATIENT["service_date"],
              "account_number": PATIENT["account_number"]}
    out = {k: {"value": v, "confidence": 0.95, "note": ""} for k, v in values.items()}
    out["hospital_name"]["note"] = f"statement addressed to {PATIENT['patient_name']}"  # the model ignored the rule
    out.update(overrides)
    return out


class _FakeModel:
    """Returns queued outcomes in order: text, or an exception to raise."""

    def __init__(self, *outcomes: Any):
        self.outcomes = list(outcomes)

    def generate(self, prompt: Any) -> Any:
        from backend.policy_reader.llm_clients import ModelResult

        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return ModelResult(text=outcome, input_tokens=10, output_tokens=10, seconds=0.0, model="fake")


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.lines: list[str] = []
        self.loggers: set[str] = set()

    def emit(self, record: logging.LogRecord) -> None:
        text = record.getMessage()
        if record.exc_info:
            text += "\n" + logging.Formatter().formatException(record.exc_info)
        self.lines.append(f"{record.name} {record.levelname} {text}")
        self.loggers.add(record.name)


@contextmanager
def capture_all_logs() -> Iterator[_Capture]:
    """The root logger at DEBUG into one handler, as an operator turning on DEBUG would. Loggers keep the levels the
    app gives them (backend/security/log_policy.py pins PDF parsers to WARNING); the root level is restored after."""
    root = logging.getLogger()
    handler = _Capture()
    root_level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    try:
        yield handler
    finally:
        root.removeHandler(handler)
        root.setLevel(root_level)


def _text_bill_pdf() -> bytes:
    from backend.tests.pdf_factory import make_pdf

    return make_pdf(["Fort HealthCare  Patient statement",
                     f"Patient: {PATIENT['patient_name']}",
                     f"Mail to: {PATIENT['hospital_address']}",
                     f"Account: {PATIENT['account_number']}   Date of service: {PATIENT['service_date']}",
                     f"Amount due: {PATIENT['amount_due']}"])


def _eob_output() -> str:
    """What the insurance-statement reader's model returns, carrying the patient's own amount and date."""
    def f(value: str) -> dict[str, Any]:
        return {"value": value, "confidence": 0.95, "location": "page 1", "note": ""}

    claim = {name: f("$100.00") for name in ("allowed_amount", "plan_paid", "patient_responsibility", "deductible",
                                            "copay", "coinsurance")}
    claim.update(service_date=f(PATIENT["service_date"]), provider=f("Fort HealthCare"),
                 billed_amount=f(PATIENT["amount_due"]), status="paid", status_confidence=0.95,
                 status_location="page 1", remark_codes=[])
    return json.dumps({"plan_name": f("Fictional Health Plan"), "claims": [claim]})


def _steps() -> list[tuple[str, Any, Any]]:
    """(name, fake model or None, request function taking a TestClient)."""
    from backend.policy_reader.llm_clients import TransientModelError

    good = json.dumps(_fields())
    leaky_invalid = json.dumps({"hospital_address": {"value": PATIENT["hospital_address"], "confidence": "high"},
                                "account_number": PATIENT["account_number"]})
    photo = SAMPLE_PHOTO.read_bytes()
    bill = {"hospital_name": "Fort HealthCare", "hospital_address": PATIENT["hospital_address"],
            "amount_due": PATIENT["amount_due"], "service_date": PATIENT["service_date"],
            "account_number": PATIENT["account_number"]}
    household = {"hospital_slug": HOSPITAL_SLUG, "household_size": 3, "annual_income": PATIENT["annual_income"],
                 "state": "WI"}
    packet = {"bill": bill, "hospital_slug": HOSPITAL_SLUG, "household_size": 3,
              "annual_income": PATIENT["annual_income"],
              "eligibility": {"status": "likely_free", "percent_of_fpl": 141.2, "quote": "", "page": 1,
                              "fpl_year": 2026}}

    def upload(data: bytes, name: str, ctype: str, route: str = "/api/bill/read"):
        return lambda c: c.post(route, files={"file": (name, data, ctype)})

    return [
        ("bill photo read", _FakeModel(good), upload(photo, "bill.jpg", "image/jpeg")),
        ("bill text-PDF read (pdfplumber/pdfminer at DEBUG)", _FakeModel(good),
         upload(_text_bill_pdf(), "bill.pdf", "application/pdf")),
        ("bill read: model busy once, then answers (retry path)", _FakeModel(TransientModelError("429"), good),
         upload(photo, "bill.jpg", "image/jpeg")),
        ("bill read: invalid output twice (schema-retry + error path)", _FakeModel(leaky_invalid, leaky_invalid),
         upload(photo, "bill.jpg", "image/jpeg")),
        ("bill read: refused file", None, upload(b"<html>" + PATIENT["account_number"].encode(), "bill.jpg",
                                                 "image/jpeg")),
        ("insurance statement text-PDF read", _FakeModel(_eob_output()),
         upload(_text_bill_pdf(), "eob.pdf", "application/pdf", "/api/eob/read")),
        ("insurance statement: invalid output twice", _FakeModel(leaky_invalid, leaky_invalid),
         upload(photo, "eob.jpg", "image/jpeg", "/api/eob/read")),
        ("eligibility", None, lambda c: c.post("/api/eligibility", json=household)),
        ("eligibility: invalid input", None,
         lambda c: c.post("/api/eligibility", json={**household, "household_size": 0})),
        ("application packet (EN)", None, lambda c: c.post("/api/packet", json=packet)),
        ("application packet (ES)", None, lambda c: c.post("/api/packet", json={**packet, "lang": "es"})),
        ("appeal letter", None, lambda c: c.post("/api/packet", json={**packet, "kind": "appeal"})),
        ("packet: invalid input", None,
         lambda c: c.post("/api/packet", json={**packet, "annual_income": -PATIENT["annual_income"]})),
        ("hospital match from the bill", None,
         lambda c: c.post("/api/hospitals/match", json={"hospital_name": "Fort HealthCare",
                                                         "hospital_address": PATIENT["hospital_address"]})),
    ]


def find_leaks(lines: list[str]) -> list[dict[str, str]]:
    """Which patient values appear in which log lines (the line itself is not copied into the result)."""
    leaks = []
    for i, line in enumerate(lines):
        low = line.lower()
        for field, needles in NEEDLES.items():
            if any(n.lower() in low for n in needles):
                leaks.append({"field": field, "line_number": str(i), "logger": line.split(" ", 1)[0]})
    return leaks


def check() -> dict[str, Any]:
    from fastapi.testclient import TestClient

    from backend.app import app
    from backend.bill_reader import reader as bill_reader
    from backend.eob_reader import reader as eob_reader

    client = TestClient(app)
    readers = (bill_reader, eob_reader)
    originals = [r.default_client for r in readers]
    steps = []
    try:
        with capture_all_logs() as logs:
            for name, fake, call in _steps():
                for module, original in zip(readers, originals):
                    module.default_client = (lambda f=fake: f) if fake else original
                status = call(client).status_code
                steps.append({"step": name, "http_status": status})
    finally:
        for module, original in zip(readers, originals):
            module.default_client = original
    leaks = find_leaks(logs.lines)
    return {
        "check": "no patient value in any log record with the root logger at DEBUG (PDF parsers pinned to "
                 "WARNING by backend/security/log_policy.py), whole flow on fictional data",
        "level": "DEBUG",
        "steps": steps,
        "log_records": len(logs.lines),
        "loggers_seen": sorted(logs.loggers),
        "fields_checked": sorted(NEEDLES),
        "leaks": leaks,
        "passed": not leaks,
        "limits": "in-process TestClient: a web server's access log (method + path) is not included; "
                  "patient values travel only in POST bodies, never in URLs",
    }


def main(argv: Optional[list[str]] = None) -> dict[str, Any]:
    result = check()
    path = save_result("privacy_logs", run_meta(**result))
    print(f"privacy logs: {len(result['steps'])} steps, {result['log_records']} log records at DEBUG, "
          f"{len(result['leaks'])} leaks -> {path.relative_to(REPO)}")
    if not result["passed"]:
        raise AssertionError(f"patient values found in logs: {sorted({l['field'] for l in result['leaks']})}")
    return result


if __name__ == "__main__":
    main(sys.argv[1:])
