"""Daily AI spend cap and kill switch for the public demo (S4).

Every AI read reserves a conservative estimate before the model is called, then settles to the real cost from
its token counts x backend/pricing.py. A read that fails keeps its reservation (it still cost something), so a
stream of bad files can't spend past the cap. When the day's total reaches DAILY_AI_BUDGET_USD, or
AI_KILL_SWITCH=1, AI reads pause: the API answers 503 `ai_paused`, and the app falls back to the saved sample
results and manual entry. Nothing else stops working (rules engine, packets, curated policies).

Estimates only (the Anthropic bill shows real spend). In memory, per server instance, reset at 00:00 UTC; on
serverless each warm instance has its own ledger, so the real ceiling is budget x instances: set the provider's
own spend limit too. The ledger holds a date and a number, nothing about any patient or request.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from backend import pricing

DEFAULT_DAILY_BUDGET_USD = 5.00
# Held before each call; upper-end. Measured in eval/results: bill ~$0.010 avg, policy $0.035-0.053 avg.
# The insurance statement reader isn't measured yet; it's held at a bill plus margin.
RESERVE_USD: dict[str, float] = {"bill_read": 0.02, "eob_read": 0.03, "policy_read": 0.06}
PausedReason = Literal["kill_switch", "budget"]


class AiPaused(RuntimeError):
    def __init__(self, reason: PausedReason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Reservation:
    day: str
    kind: str
    amount_usd: float


_lock = threading.Lock()
_ledger: dict[str, float] = {}  # UTC date -> estimated USD spent that day (only today's key is kept)


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def budget_usd() -> float:
    raw = os.getenv("DAILY_AI_BUDGET_USD", "").strip()
    if not raw:
        return DEFAULT_DAILY_BUDGET_USD
    try:
        return max(0.0, float(raw))
    except ValueError:
        return DEFAULT_DAILY_BUDGET_USD


def kill_switch_on() -> bool:
    return os.getenv("AI_KILL_SWITCH", "0").strip().lower() in ("1", "true", "yes", "on")


def _spent(day: str) -> float:
    return _ledger.get(day, 0.0)


def paused_reason() -> Optional[PausedReason]:
    if kill_switch_on():
        return "kill_switch"
    with _lock:
        return "budget" if _spent(_today()) >= budget_usd() else None


def reserve(kind: str) -> Reservation:
    """Hold the estimate for one read, or raise AiPaused if AI is off or this read would pass the budget."""
    if kill_switch_on():
        raise AiPaused("kill_switch")
    amount = RESERVE_USD[kind]
    day = _today()
    with _lock:
        spent = _spent(day)
        if spent + amount > budget_usd():
            raise AiPaused("budget")
        if day not in _ledger:
            _ledger.clear()  # a new day: drop yesterday's total
        _ledger[day] = spent + amount
    return Reservation(day, kind, amount)


def settle(reservation: Reservation, model: str, input_tokens: int, output_tokens: int) -> None:
    """Replace the estimate with the cost from token counts. Unknown model price: the estimate stands."""
    actual = pricing.estimate_cost_usd(model, input_tokens or 0, output_tokens or 0)
    if actual is None:
        return
    with _lock:
        if reservation.day in _ledger:
            _ledger[reservation.day] = max(0.0, _ledger[reservation.day] - reservation.amount_usd + actual)


def status() -> dict[str, Any]:
    day = _today()
    reason = paused_reason()
    with _lock:
        spent = _spent(day)
    return {"day": day, "spent_usd": round(spent, 6), "budget_usd": budget_usd(), "paused": reason is not None,
            "reason": reason}


def reset() -> None:
    with _lock:
        _ledger.clear()
