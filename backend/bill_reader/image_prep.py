"""Decode a bill photo in memory, fix EXIF rotation, shrink to <= 1600 px, re-encode as JPEG from pixels only.

The JPEG sent to the model is rebuilt from the decoded pixels, so it carries no EXIF (GPS, camera, time), XMP, ICC
profile or comment from the original file (backend/tests/test_uploads.py checks this on a GPS-tagged photo).
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from backend.policy_reader.llm_clients import ImagePart

from . import orientation

MAX_LONG_EDGE = 1600
JPEG_QUALITY = 85
# Largest photo we decode: above a 48 MP phone photo (8064 x 6048 = 48.8 M pixels), far below a decompression bomb.
# Checked from the header before any pixels are decoded (Pillow itself only refuses at twice this value).
MAX_IMAGE_PIXELS = 60_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

try:  # HEIC from iPhones, if the optional wheel is installed
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIC_SUPPORTED = True
except ImportError:  # pragma: no cover
    HEIC_SUPPORTED = False


class ImageError(ValueError):
    """Not a readable image. Message is safe to show users."""


TOO_BIG_MESSAGE = f"that photo is too large to read (over {MAX_IMAGE_PIXELS // 1_000_000} megapixels); try a smaller photo"


def _open_checked(data: bytes) -> Image.Image:
    """Open lazily and check the pixel count from the header before decoding anything."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            img = Image.open(io.BytesIO(data))
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise ImageError(TOO_BIG_MESSAGE) from exc
    width, height = img.size
    if width * height > MAX_IMAGE_PIXELS:
        raise ImageError(TOO_BIG_MESSAGE)
    return img


def prepare_image(data: bytes) -> ImagePart:
    return prepare_upright(data)[0]


def prepare_upright(data: bytes) -> tuple[ImagePart, orientation.Rotation]:
    """Decode safely, apply EXIF rotation, turn a sideways/upside-down page upright (orientation.py, week 2), shrink,
    and re-encode from pixels only."""
    try:
        img = _open_checked(data)
        img = ImageOps.exif_transpose(img)  # apply the rotation, then forget the EXIF
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ImageError("could not read that image; try a JPG or PNG photo") from exc
    img, rotation = orientation.upright(img)
    img.thumbnail((MAX_LONG_EDGE, MAX_LONG_EDGE))
    clean = Image.frombytes("RGB", img.size, img.tobytes())  # pixels only: no info dict carried over
    out = io.BytesIO()
    clean.save(out, format="JPEG", quality=JPEG_QUALITY)
    return ImagePart(data=out.getvalue(), media_type="image/jpeg"), rotation
