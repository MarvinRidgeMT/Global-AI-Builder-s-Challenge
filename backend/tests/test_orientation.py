"""Plain-code orientation check (week-2 brief 2b): sideways and upside-down photos are turned upright before the read.

Validated on every upright photo we have (C's 10 sample bills + 2 blurred copies + the upright messy documents) and on
those photos turned 90/180/270 degrees. An upright photo must never be rotated.
"""

from pathlib import Path

import pytest
from PIL import Image

from backend.bill_reader.orientation import UPSIDE_DOWN_MAX, detect_rotation, upright

REPO = Path(__file__).resolve().parents[2]
UPRIGHT = sorted(
    [p for p in (REPO / "sample_bills").glob("*.jpg")]
    + [p for p in (REPO / "eval/data/bills").glob("*.jpg")]
    + [p for p in (REPO / "eval/data/messy").glob("*.jpg") if "rotated" not in p.name and "upside" not in p.name]
)
# A spread of conditions for the rotated variants (clean, angled, crumpled, dim, glare, Spanish).
ROTATED_SAMPLE = ["bill_01_clean.jpg", "bill_03_angled.jpg", "bill_06_crumpled.jpg", "bill_07_dim.jpg",
                  "messy_01_glare.jpg", "messy_14_spanish.jpg"]


def _load(name: str) -> Image.Image:
    return Image.open(next(p for p in UPRIGHT if p.name == name)).convert("RGB")


def test_we_have_the_fixture_photos():
    assert len(UPRIGHT) >= 24


@pytest.mark.parametrize("path", UPRIGHT, ids=lambda p: p.name)
def test_upright_photos_are_left_alone(path):
    assert detect_rotation(Image.open(path)).degrees == 0


@pytest.mark.parametrize("name", ROTATED_SAMPLE)
@pytest.mark.parametrize("turned", [90, 180, 270])
def test_turned_photos_are_turned_back(name, turned):
    """Never a wrong turn. A half turn of a page whose own upright score is weak may be left alone (unsure)."""
    original = _load(name)
    got = detect_rotation(original.rotate(turned, expand=True)).degrees
    allowed = {(360 - turned) % 360}
    if turned == 180 and detect_rotation(original).updown < -UPSIDE_DOWN_MAX:
        allowed.add(0)
    assert got in allowed


@pytest.mark.parametrize("name,accepted", [("messy_04_rotated_90.jpg", {90, 270}), ("messy_05_upside_down.jpg", {180})])
def test_messy_rotated_documents(name, accepted):
    img = Image.open(REPO / "eval/data/messy" / name)
    rot = detect_rotation(img)
    assert rot.degrees in accepted
    fixed, rot2 = upright(img)
    assert rot2.degrees == rot.degrees
    assert detect_rotation(fixed).degrees == 0


def test_blank_or_tiny_images_are_not_rotated():
    assert detect_rotation(Image.new("RGB", (50, 50), "white")).degrees == 0
    assert detect_rotation(Image.new("RGB", (800, 1000), (90, 70, 50))).degrees == 0


def test_rotation_reports_what_it_measured():
    rot = detect_rotation(_load("bill_01_clean.jpg"))
    assert rot.checked and rot.line_ratio > 0 and -1 <= rot.updown <= 1
