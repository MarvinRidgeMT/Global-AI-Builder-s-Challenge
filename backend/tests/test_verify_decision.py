"""scripts/verify_decision.py: anyone can replay a decision record and get MATCH; any edit gives MISMATCH."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from scripts import verify_decision

MARSHFIELD = "marshfield-clinic-health-system"
client = TestClient(app)


def _browser_record(income: float = 45_000) -> dict:
    """The same shape frontend/lib/decisionRecord.ts builds in the browser."""
    r = client.post("/api/eligibility", json={"hospital_slug": MARSHFIELD, "household_size": 3,
                                              "annual_income": income, "state": "WI"})
    dec = r.json()["data"]["decision"]
    return {
        "schema": "billback.decision-record/1",
        "created_at": "2026-11-24T12:00:00.000Z",
        "inputs": {"household_size": 3, "annual_income": income, "state": "WI",
                   "bill": {"hospital_name": "Lakeside Pretend Medical Center", "amount_due": "$4,812.00",
                            "service_date": "03/14/2026", "account_number_last4": "8213"}},
        "decision": dec,
    }


def _run(tmp_path: Path, record: dict, capsys) -> tuple[int, str]:
    path = tmp_path / "record.json"
    path.write_text(json.dumps(record))
    code = verify_decision.main([str(path)])
    return code, capsys.readouterr().out


def test_real_record_matches(tmp_path, capsys):
    code, out = _run(tmp_path, _browser_record(), capsys)
    assert code == 0 and out.strip().endswith("MATCH")
    assert "matches the saved policy" in out and "recorded: " in out and "replayed: " in out


def test_bare_api_decision_also_matches(tmp_path, capsys):
    code, out = _run(tmp_path, _browser_record()["decision"], capsys)
    assert code == 0 and out.strip().endswith("MATCH")


def test_changed_income_is_a_mismatch(tmp_path, capsys):
    record = _browser_record()
    record["inputs"]["annual_income"] = 46_000  # same status (likely free), different percent of the poverty line
    code, out = _run(tmp_path, record, capsys)
    assert code == 1 and out.strip().endswith("MISMATCH") and "rule.percent_of_fpl differs" in out


def test_changed_policy_hash_is_a_mismatch(tmp_path, capsys):
    record = _browser_record()
    record["decision"]["policy"]["sha256"] = "0" * 64
    code, out = _run(tmp_path, record, capsys)
    assert code == 1 and "policy file SHA-256 differs" in out


def test_edited_rules_inside_the_record_are_a_mismatch(tmp_path, capsys):
    record = _browser_record()
    record["decision"]["policy"]["rules"]["free_care"]["fpl_max_percent"] = 400.0
    code, out = _run(tmp_path, record, capsys)
    assert code == 1 and "rules SHA-256 differs" in out


def test_changed_status_is_a_mismatch(tmp_path, capsys):
    record = _browser_record()
    record["decision"]["status"] = "likely_discounted"
    code, out = _run(tmp_path, record, capsys)
    assert code == 1 and "status differs" in out


def test_not_a_record_exits_2(tmp_path, capsys):
    code, out = _run(tmp_path, {"hello": "world"}, capsys)
    assert code == 2 and "not a BillBack decision record" in out


@pytest.mark.parametrize("income", [20_000, 60_000, 250_000])
def test_every_status_replays(tmp_path, capsys, income):
    code, _ = _run(tmp_path, copy.deepcopy(_browser_record(income)), capsys)
    assert code == 0
