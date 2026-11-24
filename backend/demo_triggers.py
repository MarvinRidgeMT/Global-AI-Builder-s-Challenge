"""Demo/dev-only failure triggers (rubric R3), so a failure can be shown on camera through the REAL code path.

    DEMO_TRIGGERS=1   (server env; off by default, so production ignores everything below)
    ?simulate=ai_down on /api/bill/read or /api/policy/read

The request then uses a model client that fails the way a real outage does (TransientModelError on every try).
Everything after that is the shipping code: backend/llm_retry.py retries with backoff, gives up, and the API answers
`ai_unavailable`, which the front end turns into its usual message, retry button and manual entry. Nothing is faked
past the model call.
"""

from __future__ import annotations

import os
from typing import Optional

from backend.policy_reader.llm_clients import ModelResult, PromptInput, TransientModelError

SIMULATIONS = ("ai_down",)


def enabled() -> bool:
    return os.getenv("DEMO_TRIGGERS", "0").strip().lower() in ("1", "true", "yes", "on")


class SimulatedOutage:
    """Behaves like an API that keeps timing out. Counts tries so the response can say how many were made."""

    model = "simulated-outage"

    def __init__(self) -> None:
        self.tries = 0

    def generate(self, prompt: PromptInput, timeout: Optional[float] = None) -> ModelResult:
        self.tries += 1
        raise TransientModelError("simulated outage (DEMO_TRIGGERS): the AI service did not answer")


def client_for(simulate: Optional[str]) -> Optional[SimulatedOutage]:
    """A failing client when the trigger is on and asked for; None (use the real client) otherwise."""
    if simulate in SIMULATIONS and enabled():
        return SimulatedOutage()
    return None
