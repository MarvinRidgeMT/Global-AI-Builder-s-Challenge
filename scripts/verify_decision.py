#!/usr/bin/env python
"""Replay a BillBack decision record: re-run the plain-code rules engine and print MATCH or MISMATCH.

    python scripts/verify_decision.py BillBack-decision-record.json

The record is the JSON the result screen's "Download decision record" link builds in the browser (or the bare
`decision` object from POST /api/eligibility). Checks, in order:
  1. the rules inside the record still hash to the rules SHA-256 the server recorded (nobody edited them);
  2. for a saved policy, the policy on disk has the same file SHA-256 and rules SHA-256 (the policy data wasn't changed);
  3. re-running the engine on the record's inputs gives the same status and the same rule (limit, comparison, percent).
No AI and no network. Exit code 0 = MATCH, 1 = MISMATCH, 2 = the file can't be read as a record.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import decision, live_session, policies  # noqa: E402
from backend.policy_reader.schema import PolicyRules  # noqa: E402

COMPARED_RULE_KEYS = ("kind", "tier_id", "op", "threshold_percent", "percent_of_fpl")
INPUT_KEYS = ("household_size", "annual_income", "state", "assets_usd", "insurance_status", "residency_state")


class RecordError(ValueError):
    pass


def _decision_part(record: dict[str, Any]) -> dict[str, Any]:
    part = record.get("decision", record)
    if not isinstance(part, dict) or part.get("schema") != decision.RECORD_SCHEMA:
        raise RecordError(f"not a BillBack decision record (expected schema {decision.RECORD_SCHEMA!r})")
    for key in ("status", "rule", "inputs", "policy", "versions"):
        if key not in part:
            raise RecordError(f"record is missing '{key}'")
    return part


def _inputs(record: dict[str, Any], part: dict[str, Any]) -> decision.Inputs:
    """The patient-confirmed answers. The browser record's top-level copy wins: it is what a person would edit."""
    given = {**part["inputs"], **{k: v for k, v in (record.get("inputs") or {}).items() if k in INPUT_KEYS}}
    try:
        return decision.Inputs(
            household_size=int(given["household_size"]),
            annual_income=float(given["annual_income"]),
            state=str(given["state"]),
            assets_usd=given.get("assets_usd"),
            insurance_status=given.get("insurance_status"),
            residency_state=given.get("residency_state"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise RecordError(f"inputs are incomplete: {exc}") from exc


def _short(sha: Optional[str]) -> str:
    return f"{sha[:12]}…" if sha else "none"


def _saved_policy(slug: str) -> Optional[PolicyRules]:
    if live_session.is_live_slug(slug):
        return None  # read during a visit and kept in memory only: the record's own copy is the only one
    try:
        rules, _ = policies.load_policy(slug)
    except (ValueError, LookupError):
        return None
    return rules


def verify(record: dict[str, Any]) -> tuple[bool, list[str]]:
    part = _decision_part(record)
    policy, versions, lines, ok = part["policy"], part["versions"], [], True
    try:
        rules = PolicyRules.model_validate(policy["rules"])
    except Exception as exc:  # pydantic raises ValidationError; anything else is a broken record too
        raise RecordError(f"the policy rules in the record can't be read: {exc}") from exc

    lines.append(f"policy: {policy.get('hospital_name')} ({policy.get('slug')})")
    embedded = decision.rules_sha256(rules)
    if embedded == policy.get("rules_sha256"):
        lines.append(f"rules SHA-256 {_short(embedded)} matches the record")
    else:
        ok = False
        lines.append(f"rules SHA-256 differs: record says {_short(policy.get('rules_sha256'))}, rules hash to {_short(embedded)}")

    saved = _saved_policy(policy.get("slug", ""))
    if saved is None:
        lines.append("saved policy: none on disk (read during a visit); replaying from the rules in the record")
    else:
        saved_file_sha = saved.source.sha256 if saved.source else None
        saved_rules_sha = decision.rules_sha256(saved)
        if saved_file_sha != policy.get("sha256"):
            ok = False
            lines.append(f"policy file SHA-256 differs: record {_short(policy.get('sha256'))}, saved {_short(saved_file_sha)}")
        else:
            lines.append(f"policy file SHA-256 {_short(saved_file_sha)} matches the saved policy")
        if saved_rules_sha != policy.get("rules_sha256"):
            ok = False
            lines.append(f"saved rules hash {_short(saved_rules_sha)}, not {_short(policy.get('rules_sha256'))}")

    if versions.get("engine_source_sha256") != decision.engine_source_sha256():
        lines.append(f"note: rules engine code changed since the record ({versions.get('engine_version')} -> "
                     f"{decision.engine_version()}); replaying with today's engine")
    else:
        lines.append(f"rules engine: same code as the record ({versions.get('engine_version')})")

    replay = decision.evaluate(rules, _inputs(record, part), slug=policy.get("slug", ""),
                               source_url=policy.get("source_url")).response["decision"]
    if replay["versions"]["fpl_table_sha256"] != versions.get("fpl_table_sha256"):
        lines.append(f"note: poverty guideline table differs from the record (year {versions.get('fpl_year')} -> "
                     f"{replay['versions']['fpl_year']})")
    lines.append(f"recorded: {part['rule'].get('text')}")
    lines.append(f"replayed: {replay['rule']['text']}")
    if replay["status"] != part["status"]:
        ok = False
        lines.append(f"status differs: recorded {part['status']}, replayed {replay['status']}")
    for key in COMPARED_RULE_KEYS:
        if replay["rule"].get(key) != part["rule"].get(key):
            ok = False
            lines.append(f"rule.{key} differs: recorded {part['rule'].get(key)!r}, replayed {replay['rule'].get(key)!r}")
    return ok, lines


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("record", type=Path, help="decision record JSON downloaded from the result screen")
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.record.read_text())
        ok, lines = verify(record)
    except (OSError, json.JSONDecodeError, RecordError) as exc:
        print(f"cannot verify: {exc}")
        return 2
    print("BillBack decision replay")
    for line in lines:
        print(f"  {line}")
    print("MATCH" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
