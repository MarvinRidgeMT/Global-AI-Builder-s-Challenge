"""Run the rules-engine property tests and save eval/results/engine_properties.json (properties x cases, failures).

    python eval/engine_properties.py              # 300 examples per property (same as CI)
    PROPERTY_EXAMPLES=2000 python eval/engine_properties.py

Plain code only, no model calls, no API key. The properties live in backend/tests/test_engine_properties.py; this
script calls the same Hypothesis functions, counts the examples each one actually checked, and records the minimal
failing example Hypothesis finds (it shrinks a failure to the smallest input that still fails).
"""

from __future__ import annotations

import sys
import time
import traceback
from pathlib import Path
from typing import Any, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from eval.common import run_meta, save_result  # noqa: E402

DESCRIPTIONS = {
    "monotonic": "More income never gives a better status (free > discounted > not eligible).",
    "exact_boundary": "Income exactly at an inclusive X% limit gets that tier; $1 more does not.",
    "free_le_discount": "Free limit <= every discount limit in any policy used without a flag.",
    "household_increment": "Households over 8 add the HHS per-person increment (contiguous, AK, HI).",
    "deterministic": "The same input always gives the same output.",
    "flagged_never_free": "A free-care limit the reader flagged never gives 'likely free' by itself.",
    "flagged_is_named": "A flagged free-care limit is always named in the answer's caveats.",
}


def _failure_text(exc: BaseException) -> str:
    """Hypothesis puts the shrunk example in the exception notes ('Falsifying example: ...')."""
    notes = [n for n in getattr(exc, "__notes__", []) if n.strip()]
    head = f"{type(exc).__name__}: {str(exc).strip().splitlines()[0] if str(exc).strip() else ''}"
    return "\n".join([head, *notes]).strip()


def run_property(name: str, fn) -> dict[str, Any]:
    from backend.tests import test_engine_properties as props

    before = props.CASES[name]
    started = time.perf_counter()
    failure: Optional[str] = None
    try:
        fn()
    except AssertionError as exc:
        failure = _failure_text(exc)
    except Exception as exc:  # a crash inside a property is a failure too, reported with its traceback tail
        failure = _failure_text(exc) + "\n" + "".join(traceback.format_exception(exc)[-3:])
    marks = [m.name for m in getattr(fn, "pytestmark", [])]
    return {
        "property": name,
        "description": DESCRIPTIONS[name],
        "cases_checked": props.CASES[name] - before,
        "passed": failure is None,
        "known_failure_reported_to_B": "xfail" in marks,
        "minimal_failing_example": failure,
        "seconds": round(time.perf_counter() - started, 2),
    }


def main(argv: Optional[list[str]] = None) -> int:
    from backend.tests import test_engine_properties as props

    rows = [run_property(name, fn) for name, fn in props.PROPERTIES.items()]
    for r in rows:
        status = "pass" if r["passed"] else ("FAIL (known, reported to B)" if r["known_failure_reported_to_B"] else "FAIL")
        print(f"{r['property']:22} {r['cases_checked']:6} cases  {status}")
        if r["minimal_failing_example"]:
            print("    " + r["minimal_failing_example"].replace("\n", "\n    "))
    unexpected = [r["property"] for r in rows if not r["passed"] and not r["known_failure_reported_to_B"]]
    summary = run_meta(
        engine="billback/eligibility.py via backend/eligibility.py (plain code, no AI)",
        fpl_table="data/fpl_2026.json",
        examples_per_property=props.MAX_EXAMPLES,
        cached_policies=len(props.CACHED),
        properties=len(rows),
        total_cases=sum(r["cases_checked"] for r in rows),
        failures=sum(not r["passed"] for r in rows),
        unexpected_failures=unexpected,
        rows=rows,
    )
    path = save_result("engine_properties", summary)
    print(f"\n{summary['total_cases']} cases across {len(rows)} properties, {summary['failures']} failing "
          f"({len(unexpected)} unexpected). Wrote {path.relative_to(REPO)}")
    return 1 if unexpected else 0


if __name__ == "__main__":
    raise SystemExit(main())
