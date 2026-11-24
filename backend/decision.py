"""Decision record: which coded rule decided the result, and every version and hash needed to replay it.

Plain code, no AI. Built from B's engine result (billback/eligibility.py, not edited here) and the policy rules.
Nothing about the patient is stored: this is returned to the browser, which builds the downloadable record itself.
`scripts/verify_decision.py` re-runs `evaluate()` on a record and prints MATCH or MISMATCH.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from backend import fpl
from backend.eligibility import (
    _plain_missing,
    eligibility_result_to_api_response,
    load_fpl_table_from_json,
    run_eligibility,
)
from backend.policy_reader.schema import PolicyRules
from billback.eligibility import EligibilityResult

RECORD_SCHEMA = "billback.decision/1"
ENGINE_SEMVER = "1.0.0"  # used when neither the deploy nor git can say which commit is running
REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_FILES = ("billback/eligibility.py", "backend/eligibility.py", "backend/fpl.py")
NEAR_THRESHOLD_PCT = 1.0  # within 1 point of a limit, show one decimal so "200% <= 200%" never hides 200.4%
STATUS_WORDS = {
    "likely_free": "likely free",
    "likely_discounted": "likely discounted",
    "probably_not_eligible": "probably not eligible",
    "cannot_determine": "can't tell yet",
}


@dataclass(frozen=True)
class Inputs:
    """What the patient confirmed. The only household facts the engine sees."""

    household_size: int
    annual_income: float
    state: str
    assets_usd: Optional[float] = None
    insurance_status: Optional[str] = None
    residency_state: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


def canonical_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def rules_sha256(rules: PolicyRules) -> str:
    """Hash of the rules the engine used (after pydantic, so the same rules always hash the same)."""
    return hashlib.sha256(canonical_json(rules.model_dump(mode="json")).encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def engine_source_sha256() -> str:
    """One hash over the plain-code files that make the decision: a replay can tell if the engine changed."""
    digest = hashlib.sha256()
    for rel in ENGINE_FILES:
        digest.update(rel.encode() + b"\0" + (REPO_ROOT / rel).read_bytes() + b"\0")
    return digest.hexdigest()


@lru_cache(maxsize=1)
def engine_version() -> str:
    """Git commit of the running code: Vercel's build env first, then git, then a fixed semver."""
    sha = os.getenv("VERCEL_GIT_COMMIT_SHA")
    if sha:
        return sha[:12]
    try:
        out = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=REPO_ROOT, capture_output=True,
                             text=True, timeout=2, check=True)
        return out.stdout.strip() or ENGINE_SEMVER
    except (OSError, subprocess.SubprocessError):
        return ENGINE_SEMVER


def _fmt_pct(value: float, limits: tuple[float, ...] = ()) -> str:
    """Whole percent, or one decimal near any of the policy's limits (so 200.4% never reads as "200%")."""
    if any(abs(value - limit) < NEAR_THRESHOLD_PCT for limit in limits):
        return f"{value:.1f}%"
    return f"{round(value)}%"


def _fmt_limit(value: float) -> str:
    return f"{value:g}%"


def _num(value: Any) -> float:
    return float(value)


def _tiers_checked(result: EligibilityResult) -> list[dict[str, Any]]:
    out = []
    for te in result.tier_evaluations:
        out.append({
            "tier_id": te.tier.tier_id,
            "type": te.tier.type,
            "threshold_percent": _num(te.tier.threshold_value),
            "op": "<=" if te.tier.inclusivity.value == "inclusive" else "<",
            "income_qualifies": te.income_qualifies,
            "qualifies": te.qualifies,
            "missing": list(te.missing_conditions),
        })
    return out


def _rule(result: EligibilityResult, status: str, pct: float, rules: PolicyRules) -> dict[str, Any]:
    """The one comparison that decided the status, as data plus a sentence (English; the UI translates)."""
    word = STATUS_WORDS[status]
    tiers = _tiers_checked(result)
    limits = tuple(t["threshold_percent"] for t in tiers)
    shown = _fmt_pct(pct, limits)
    base = {"percent_of_fpl": round(pct, 2), "percent_text": shown}
    if status in ("likely_free", "likely_discounted") and result.matching_tier is not None:
        tier = next(t for t in tiers if t["tier_id"] == result.matching_tier.tier_id)
        thr = tier["threshold_percent"]
        op = "≤" if tier["op"] == "<=" else "<"
        return {**base, "kind": "income_limit", "tier_id": tier["tier_id"], "tier_type": tier["type"],
                "op": tier["op"], "threshold_percent": thr, "text": f"{shown} {op} {_fmt_limit(thr)} → {word}"}
    if status == "probably_not_eligible" and tiers:
        top = max(tiers, key=lambda t: t["threshold_percent"])
        thr = top["threshold_percent"]
        op = ">" if top["op"] == "<=" else "≥"
        return {**base, "kind": "above_all_limits", "tier_id": top["tier_id"], "tier_type": top["type"],
                "op": ">" if top["op"] == "<=" else ">=", "threshold_percent": thr,
                "text": f"{shown} {op} {_fmt_limit(thr)} (highest limit) → {word}"}
    if rules.uses_income_table and rules.free_care.fpl_max_percent is None and not rules.discount.tiers:
        return {**base, "kind": "income_table", "tier_id": None, "tier_type": None, "op": None,
                "threshold_percent": None, "text": f"policy uses a dollar table, not % of poverty line → {word}"}
    within = next((t for t in tiers if t["income_qualifies"]), None)
    missing = sorted({m for t in tiers for m in t["missing"]} | set(result.missing_facts))
    if within is not None:
        thr = within["threshold_percent"]
        op = "≤" if within["op"] == "<=" else "<"
        needs = "; ".join(_plain_missing(m) for m in missing) or "a rule"
        lead = f"{shown} {op} {_fmt_limit(thr)}, but {needs} needs checking"
    else:
        thr, lead = None, "no income limit could be checked"
    return {**base, "kind": "unresolved", "tier_id": within["tier_id"] if within else None,
            "tier_type": within["type"] if within else None, "op": within["op"] if within else None,
            "threshold_percent": thr, "missing": missing, "text": f"{lead} → {word}"}


def _policy_block(rules: PolicyRules, slug: str, source_url: Optional[str]) -> dict[str, Any]:
    src = rules.source
    sha = src.sha256 if src else None
    return {
        "slug": slug,
        "hospital_name": rules.hospital_name,
        "source_url": source_url,
        "retrieved_at": src.retrieved_at if src else None,
        "sha256": sha,
        "sha256_short": sha[:12] if sha else None,
        "rules_sha256": rules_sha256(rules),
        "page_count": src.page_count if src else None,
        "rules": rules.model_dump(mode="json"),
    }


def build_decision(
    result: EligibilityResult,
    rules: PolicyRules,
    *,
    status: str,
    percent_of_fpl: float,
    slug: str,
    source_url: Optional[str],
    inputs: Inputs,
    fpl_table: dict[str, Any],
    reader_model: Optional[str],
    decided_at: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "schema": RECORD_SCHEMA,
        "decided_at": decided_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": status,
        "rule": _rule(result, status, percent_of_fpl, rules),
        "tiers_checked": _tiers_checked(result),
        "inputs": inputs.to_dict(),
        "policy": _policy_block(rules, slug, source_url),
        "versions": {
            "engine_version": engine_version(),
            "engine_source_sha256": engine_source_sha256(),
            "rules_schema_version": rules.schema_version,
            # The model that read this policy. Saved policies don't record it, so it is null there (never guessed).
            "reader_model": reader_model,
            "fpl_year": int(fpl_table["year"]),
            "fpl_source_url": fpl_table.get("source_url"),
            "fpl_table_sha256": hashlib.sha256(canonical_json(fpl_table).encode("utf-8")).hexdigest(),
        },
    }


@dataclass(frozen=True)
class Evaluation:
    result: EligibilityResult
    percent_of_fpl: float
    response: dict[str, Any]  # the /api/eligibility data, with "decision"


_resolver_cache: dict[str, Any] = {}


def _resolver(table: dict[str, Any]):
    key = f"{table['year']}:{table.get('source_url')}"
    if key not in _resolver_cache:
        _resolver_cache.clear()
        _resolver_cache[key] = load_fpl_table_from_json(table)
    return _resolver_cache[key]


def evaluate(
    rules: PolicyRules,
    inputs: Inputs,
    *,
    slug: str,
    source_url: Optional[str],
    reader_model: Optional[str] = None,
    table: Optional[dict[str, Any]] = None,
    decided_at: Optional[str] = None,
) -> Evaluation:
    """Percent of FPL + B's engine + the decision record, in one place for the API, the PDF and the replay script.
    Raises ValueError on bad inputs (from backend.fpl)."""
    table = table or fpl._default_table()
    pct = fpl.percent_of_fpl(inputs.annual_income, inputs.household_size, inputs.state, table=table)
    result = run_eligibility(
        rules=rules,
        household_size=inputs.household_size,
        annual_income=inputs.annual_income,
        state=inputs.state,
        fpl_resolver=_resolver(table),
        fpl_year=int(table["year"]),
        assets_usd=inputs.assets_usd,
        insurance_status=inputs.insurance_status,
        residency_state=inputs.residency_state,
    )
    data = eligibility_result_to_api_response(result, rules, pct, source_url)
    data["decision"] = build_decision(result, rules, status=data["status"], percent_of_fpl=pct, slug=slug,
                                      source_url=source_url, inputs=inputs, fpl_table=table,
                                      reader_model=reader_model, decided_at=decided_at)
    return Evaluation(result=result, percent_of_fpl=pct, response=data)
