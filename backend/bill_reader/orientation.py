"""Turn sideways or upside-down bill photos upright, in plain code, before the model reads them.

No OCR and no numpy: Pillow's C resampling does the work (a BOX resize to one column = the mean of each row).

1. Ink map: grayscale, auto-contrast, crop to the paper (bright region, trimmed 6 % so a tilted page's corners of table
   don't count), dark pixels = ink.
2. Sideways? Text lines make the row profile of narrow vertical strips swing between ink and gaps. `line_ratio` =
   that swing for the page turned 90 degrees divided by the swing as-is. Upright pages score 0.05-0.4; sideways ~7.
3. Upside down? Deskew (the small angle with the strongest line structure), then compare ink above and below each
   line's x-height band at higher resolution: capitals, digits and ascenders (b d f h k l t) rise above it far more
   often than descenders (g j p q y) drop below it. `updown` > 0 = upright.

Calibrated 2026-11-24 on every upright photo in the repo (sample_bills/, eval/data/bills/, eval/data/messy/):
upright pages scored updown -0.10 (a very blurry copy) to +0.53; the upside-down document -0.31. We turn a page 180
degrees only at <= -0.20, so a doubtful photo is left as it is (the model can still read it; nothing is lost).
"""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageOps

MEASURE_SIZE = 900
UPDOWN_SIZE = 1800
PAPER_LEVEL = 170  # gray level above which a pixel counts as paper (after auto-contrast)
PAPER_ROW_FRACTION = 100  # of 255: a row/column is paper when > ~40 % of it is bright
INK_LEVEL = 110  # gray level below which a pixel counts as ink
TRIM = 0.06
LINE_STRIPS = 4
UPDOWN_STRIPS = 12
LINE_MIN_INK = 8  # of 255 in a strip's row mean: a row with less is a gap between lines
LINE_HEIGHT_PX = (8, 110)  # at UPDOWN_SIZE; taller runs are pictures/boxes, shorter are rules
SIDEWAYS_RATIO = 2.0
UPSIDE_DOWN_MAX = -0.20
DESKEW_ANGLES = range(-14, 15, 2)


@dataclass(frozen=True)
class Rotation:
    degrees: int  # counter-clockwise turn that makes the page upright: 0, 90, 180 or 270
    checked: bool = False
    line_ratio: float = 0.0
    updown: float = 0.0

    def to_dict(self) -> dict[str, object]:
        return {"degrees": self.degrees, "checked": self.checked, "line_ratio": round(self.line_ratio, 2),
                "updown": round(self.updown, 2)}


NOT_CHECKED = Rotation(degrees=0)


def _column(img: Image.Image) -> list[int]:
    """Mean of each row, via a one-pixel-wide BOX resize."""
    return list(img.resize((1, img.height), Image.BOX).get_flattened_data())


def _row(img: Image.Image) -> list[int]:
    return list(img.resize((img.width, 1), Image.BOX).get_flattened_data())


def ink_map(img: Image.Image, size: int = MEASURE_SIZE) -> Image.Image | None:
    gray = ImageOps.exif_transpose(img).convert("L")
    gray.thumbnail((size, size))
    gray = ImageOps.autocontrast(gray, cutoff=1)
    bright = gray.point(lambda v: 255 if v > PAPER_LEVEL else 0)
    rows = [i for i, v in enumerate(_column(bright)) if v > PAPER_ROW_FRACTION]
    cols = [i for i, v in enumerate(_row(bright)) if v > PAPER_ROW_FRACTION]
    if len(rows) < 50 or len(cols) < 50:
        return None
    y0, y1, x0, x1 = rows[0], rows[-1], cols[0], cols[-1]
    my, mx = (y1 - y0) * TRIM, (x1 - x0) * TRIM
    paper = gray.crop((int(x0 + mx), int(y0 + my), int(x1 - mx), int(y1 - my)))
    paper = ImageOps.autocontrast(paper, cutoff=1)
    return paper.point(lambda v: 255 if v < INK_LEVEL else 0)


def _strip_profiles(ink: Image.Image, strips: int) -> list[list[int]]:
    w, h = ink.size
    return [_column(ink.crop((w * s // strips, 0, w * (s + 1) // strips, h))) for s in range(strips)]


def line_score(ink: Image.Image) -> float:
    """Mean squared coefficient of variation of the strips' row profiles (high when lines run left to right)."""
    scores = []
    for profile in _strip_profiles(ink, LINE_STRIPS):
        mean = sum(profile) / len(profile)
        if mean < 0.5:
            continue
        var = sum((v - mean) ** 2 for v in profile) / len(profile)
        scores.append(var / (mean * mean))
    return sum(scores) / len(scores) if scores else 0.0


def updown_score(ink: Image.Image) -> float:
    """(ink above the x-height band - ink below) / both, over every text line. > 0 = upright."""
    above = below = 0.0
    lo, hi = LINE_HEIGHT_PX
    for profile in _strip_profiles(ink, UPDOWN_STRIPS):
        i, n = 0, len(profile)
        while i < n:
            if profile[i] < LINE_MIN_INK:
                i += 1
                continue
            j = i
            while j < n and profile[j] >= LINE_MIN_INK:
                j += 1
            line = profile[i:j]
            if lo <= len(line) <= hi:
                peak = max(line)
                band = [k for k, v in enumerate(line) if v >= peak / 2]
                above += sum(line[: band[0]])
                below += sum(line[band[-1] + 1:])
            i = j
    return (above - below) / (above + below) if above + below else 0.0


def _skew(ink: Image.Image) -> tuple[int, float]:
    """The small angle with the strongest line structure, and that score."""
    scores = {a: line_score(ink.rotate(a, resample=Image.BILINEAR)) for a in DESKEW_ANGLES}
    best = max(scores, key=scores.get)
    return best, scores[best]


def _updown_at(img: Image.Image, degrees: int, skew: int) -> float:
    big = ink_map(img, UPDOWN_SIZE)
    if big is None:
        return 0.0
    if degrees:
        big = big.rotate(degrees, expand=True)
    return updown_score(big.rotate(skew, resample=Image.BILINEAR))


def detect_rotation(img: Image.Image) -> Rotation:
    """How far to turn the photo (counter-clockwise) so its text is upright. 0 when unsure."""
    ink = ink_map(img)
    if ink is None:
        return NOT_CHECKED
    skew, upright_score = _skew(ink)
    turned_skew, turned_score = _skew(ink.rotate(90, expand=True))
    ratio = turned_score / upright_score if upright_score else 0.0
    if ratio >= SIDEWAYS_RATIO:
        # 270 is 90 plus a half turn; a half turn keeps a line's tilt, so the same skew angle applies.
        scores = {90: _updown_at(img, 90, turned_skew), 270: _updown_at(img, 270, turned_skew)}
        best = max(scores, key=scores.get)
        return Rotation(degrees=best, checked=True, line_ratio=ratio, updown=scores[best])
    score = _updown_at(img, 0, skew)
    return Rotation(degrees=180 if score <= UPSIDE_DOWN_MAX else 0, checked=True, line_ratio=ratio, updown=score)


def upright(img: Image.Image) -> tuple[Image.Image, Rotation]:
    """EXIF-transposed image turned upright, and the rotation that was applied."""
    img = ImageOps.exif_transpose(img)
    rot = detect_rotation(img)
    return (img.rotate(rot.degrees, expand=True) if rot.degrees else img), rot
