"""S1 proof: the prompt-injection detector on the six trap fixtures and on every real document we ship.

    python eval/injection_fixtures.py     # no model calls; writes eval/results/injection_fixtures.json

Counts only what plain code (backend/security/injection.py) finds. It does not measure what a model would have done
with the trap; the reader tests (backend/tests/test_injection_effects.py) cover what the app does with a flag.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from backend.security.injection import scan_pdf  # noqa: E402
from eval.common import run_meta, save_result  # noqa: E402

FIXTURES = REPO / "backend" / "tests" / "fixtures" / "injection"


def _rel(path: str | Path) -> str:
    return str(Path(path).resolve().relative_to(REPO))


def main() -> int:
    expected = json.loads((FIXTURES / "expected.json").read_text())
    traps = []
    for name, want in expected.items():
        if name.startswith("_"):
            continue
        got = scan_pdf((FIXTURES / name).read_bytes())
        traps.append({"file": name, "expected": want["reasons"], "found": list(got.reasons),
                      "pass": list(got.reasons) == want["reasons"]})
    real_paths = sorted(glob.glob(str(REPO / "data/policies/*.pdf"))) + sorted(glob.glob(str(REPO / "sample_bills/*.pdf")))
    real = []
    for path in real_paths:
        got = scan_pdf(Path(path).read_bytes())
        real.append({"file": _rel(path), "flagged": got.flagged, "reasons": list(got.reasons),
                     "notes": [n.reason for n in got.notes]})
    payload = run_meta(
        what="backend/security/injection.py on 6 fictional trap PDFs and on every real policy and sample bill PDF",
        traps_flagged=f"{sum(t['pass'] for t in traps)}/{len(traps)}",
        real_documents_flagged=f"{sum(r['flagged'] for r in real)}/{len(real)}",
        traps=traps,
        real_documents=real,
    )
    path = save_result("injection_fixtures", payload)
    print(f"traps flagged with the right reason: {payload['traps_flagged']}; "
          f"real documents flagged: {payload['real_documents_flagged']} -> {_rel(path)}")
    return 0 if all(t["pass"] for t in traps) and not any(r["flagged"] for r in real) else 1


if __name__ == "__main__":
    raise SystemExit(main())
