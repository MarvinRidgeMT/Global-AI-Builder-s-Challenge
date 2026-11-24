"""The server's photo check on the fixtures the in-browser check is also tested on (backend/tests/fixtures/quality).

Both checks must give the same verdict on every case, so a photo the browser lets through isn't then rejected by the
server (or the other way round). The browser half is frontend/tests/photo-check.spec.ts.
"""

import json
from pathlib import Path

import pytest

from backend.bill_reader import quality

REPO = Path(__file__).resolve().parents[2]
CASES = json.loads((REPO / "backend/tests/fixtures/quality/cases.json").read_text())


def test_shared_thresholds_match_the_server_constants():
    t = CASES["thresholds"]
    assert (t["sharpness_min"], t["min_short_side_px"], t["dark_mean_max"], t["measure_width"]) == (
        quality.SHARPNESS_MIN, quality.MIN_SHORT_SIDE_PX, quality.DARK_MEAN_MAX, quality.MEASURE_WIDTH)


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: Path(c["file"]).stem)
def test_server_verdict_on_each_shared_fixture(case):
    got = quality.check_image((REPO / case["file"]).read_bytes())
    assert got.checked
    assert (got.ok, list(got.reasons)) == (case["ok"], case["reasons"]), f"sharpness {got.sharpness}, brightness {got.brightness}"
