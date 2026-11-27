"""vercel.json gives the Python function enough time for the slowest live policy read, and stays inside the
Hobby plan's Fluid compute maximum (300 s, https://vercel.com/docs/functions/limitations, checked 2026-11-24)."""

import json
from pathlib import Path

from backend.llm_retry import POLICY_TOTAL_TIMEOUT_S
from backend.policy_reader.fetch import FETCH_DEADLINE_S

VERCEL = json.loads((Path(__file__).resolve().parents[2] / "vercel.json").read_text())
HOBBY_MAX_DURATION_S = 300


def test_max_duration_covers_a_slow_live_policy_read():
    fn = VERCEL["functions"]["api/index.py"]
    worst_case = FETCH_DEADLINE_S + POLICY_TOTAL_TIMEOUT_S  # fetch the policy, then the model's whole budget
    assert worst_case < fn["maxDuration"] <= HOBBY_MAX_DURATION_S


def test_function_bundles_the_saved_data():
    assert VERCEL["functions"]["api/index.py"]["includeFiles"] == "{cache,data,backend/prompts}/**"
