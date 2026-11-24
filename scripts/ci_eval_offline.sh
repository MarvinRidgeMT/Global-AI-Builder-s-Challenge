#!/usr/bin/env bash
# Run the offline evals and fail if any step failed.
# eval/run_all.py reports a broken step as "<name> FAILED: ..." in its output and RESULTS.md but still exits 0
# (on purpose: one broken step must not hide the others). CI needs a red X instead, so this wrapper checks the log.
# Remove this once run_all.py has a --strict flag (requested in docs/SESSIONS.md).
set -euo pipefail
cd "$(dirname "$0")/.."

log="$(mktemp)"
python eval/run_all.py --offline 2>&1 | tee "$log"

if grep -E "^[^ ].* FAILED: " "$log" > /dev/null; then
  echo "::error title=Offline eval step failed::$(grep -E '^[^ ].* FAILED: ' "$log" | head -3 | tr '\n' ' ')"
  exit 1
fi
if grep -E "^[0-9]+ failed" "$log" > /dev/null; then
  echo "::error title=pytest failed inside run_all.py::$(grep -E '^[0-9]+ failed' "$log")"
  exit 1
fi
echo "Offline evals: every step ran."
