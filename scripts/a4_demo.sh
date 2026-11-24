#!/usr/bin/env bash
# A4 proof for the video (about 15 seconds on screen): a bug in AI-written code, the regression test a person/review
# added, the test FAILING on the code before the fix and PASSING on the fix. Nothing is mocked: both runs check out the
# real commits into a temporary git worktree and run the real test from the fix commit.
#
#   scripts/a4_demo.sh                # default entry: the eval scorer that counted a wrong address as right
#   scripts/a4_demo.sh ocr-money      # OCR baseline crashed on money split across two lines
#   scripts/a4_demo.sh list           # show the entries
#
# Needs: git, and a Python with the repo's requirements (uses $PYTHON, else .venv/bin/python, else python3).
# Leaves nothing behind: the temporary worktree is removed on exit.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENTRY="${1:-address}"

case "$ENTRY" in
  address)
    LOG_ENTRY="9"
    TITLE="The AI-written eval scorer counted \"123 Main St\" and \"125 Main St\" as the same address"
    FOUND_BY="an independent review agent, checked by hand"
    FIX="e07d318"
    TEST_FILE="backend/tests/test_compare.py"
    TEST_NAME="test_one_digit_off_address_is_wrong_even_though_fuzzy_ratio_passes"
    SAYS_BEFORE="the scorer says the two addresses match"
    ;;
  ocr-money)
    LOG_ENTRY="12"
    TITLE="The OCR baseline crashed on an amount split across two lines and lost the whole bill"
    FOUND_BY="Graphify's PR review, reproduced before fixing"
    FIX="5daf9f5"
    TEST_FILE="backend/tests/test_tesseract_baseline.py"
    TEST_NAME="test_money_split_across_lines_does_not_crash"
    SAYS_BEFORE="the baseline crashes reading the bill"
    ;;
  list)
    echo "address    AI dev log entry 9: address scorer (default)"
    echo "ocr-money  AI dev log entry 12: OCR money split across lines"
    exit 0
    ;;
  *)
    echo "unknown entry: $ENTRY (try: $0 list)" >&2
    exit 2
    ;;
esac

if [[ -n "${PYTHON:-}" ]]; then PY="$PYTHON"
elif [[ -x "$REPO/.venv/bin/python" ]]; then PY="$REPO/.venv/bin/python"
else PY="$(command -v python3)"; fi
# The tests run from a temporary folder, so a relative path like .venv/bin/python must be made absolute first.
if [[ "$PY" != /* ]]; then
  PY="$(cd "$(dirname "$PY")" 2>/dev/null && pwd)/$(basename "$PY")" || PY=""
fi
[[ -x "$PY" ]] || { echo "can't find that Python: ${PYTHON:-}" >&2; exit 1; }

if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  B=$'\033[1m'; DIM=$'\033[2m'; RED=$'\033[31m'; GRN=$'\033[32m'; CYN=$'\033[36m'; R=$'\033[0m'
else
  B=""; DIM=""; RED=""; GRN=""; CYN=""; R=""
fi

if ! "$PY" -c "import pytest, rapidfuzz, pydantic" >/dev/null 2>&1; then
  echo "$PY can't import the repo's requirements. Set PYTHON to the project venv, e.g." >&2
  echo "  PYTHON=.venv/bin/python scripts/a4_demo.sh" >&2
  exit 1
fi
git -C "$REPO" cat-file -e "$FIX^{commit}" 2>/dev/null || { echo "commit $FIX not found; run: git fetch origin" >&2; exit 1; }
PRE="$(git -C "$REPO" rev-parse --short "$FIX^")"
POST="$(git -C "$REPO" rev-parse --short "$FIX")"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/billback-a4.XXXXXX")"
cleanup() { git -C "$REPO" worktree remove --force "$TMP/code" >/dev/null 2>&1 || true; rm -rf "$TMP"; }
trap cleanup EXIT

# The regression test as written in the fix commit, run against a given commit's code.
git -C "$REPO" show "$POST:$TEST_FILE" > "$TMP/regression_test.py"
run_test_at() {
  git -C "$REPO" worktree add --quiet --detach "$TMP/code" "$1" >/dev/null 2>&1
  cp "$TMP/regression_test.py" "$TMP/code/$TEST_FILE"
  local out status=0
  out="$(cd "$TMP/code" && "$PY" -m pytest -q -p no:cacheprovider "$TEST_FILE::$TEST_NAME" 2>&1)" || status=$?
  git -C "$REPO" worktree remove --force "$TMP/code" >/dev/null 2>&1
  LAST_LINE="$(printf '%s\n' "$out" | grep -m1 -E '^E ' | sed -E 's/^E +//' || true)"
  return "$status"
}

echo
echo "${B}BillBack: AI-written code, checked by a test${R}   ${DIM}(docs/AI_DEV_LOG.md entry $LOG_ENTRY)${R}"
echo "${CYN}Bug:${R} $TITLE"
echo "${CYN}Found by:${R} $FOUND_BY"
echo "${CYN}Test:${R} $TEST_NAME"
echo

printf "  1. Code before the fix  ${DIM}(%s)${R}  " "$PRE"
status=0; run_test_at "$PRE" || status=$?
if [[ "$status" -eq 0 ]]; then
  echo "${RED}unexpected PASS${R}"; exit 1
elif [[ "$status" -ne 1 ]]; then  # pytest: 1 = a test failed; anything else = it couldn't run (not proof of the bug)
  echo "${RED}could not run the test (pytest exit $status): ${LAST_LINE}${R}"; exit 1
fi
echo "${RED}${B}✗ FAIL${R}  $SAYS_BEFORE"
echo "     ${DIM}${LAST_LINE:0:100}${R}"

printf "  2. Code after the fix   ${DIM}(%s)${R}  " "$POST"
if run_test_at "$POST"; then
  echo "${GRN}${B}✓ PASS${R}"
else
  echo "${RED}unexpected FAIL: ${LAST_LINE}${R}"; exit 1
fi
echo
echo "${DIM}The test stays in the suite, so this bug can't come back unnoticed.${R}"
echo
