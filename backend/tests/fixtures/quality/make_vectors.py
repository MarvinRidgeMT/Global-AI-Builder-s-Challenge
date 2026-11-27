"""Pillow's own numbers on small gray images, so the browser port can be checked step by step (no resize involved):

    PYTHONPATH=. python backend/tests/fixtures/quality/make_vectors.py   ->  vectors.json (read by frontend/lib/photoCheck.test.mjs)
"""

import json
import random
from pathlib import Path

from PIL import Image, ImageOps, ImageStat

from backend.bill_reader.quality import _LAPLACIAN

HERE = Path(__file__).resolve().parent


def vectors() -> list[dict]:
    rng = random.Random(7)
    w, h = 64, 48
    shapes = {
        "noise": [rng.randrange(256) for _ in range(w * h)],
        "gradient": [int(255 * x / (w - 1)) for _ in range(h) for x in range(w)],
        "checker": [255 if (x // 4 + y // 4) % 2 else 0 for y in range(h) for x in range(w)],
        "dim_text": [40 + (90 if (x % 9 < 2 and y % 7 < 5) else 0) + rng.randrange(6) for y in range(h) for x in range(w)],
        "flat": [128] * (w * h),
    }
    out = []
    for name, px in shapes.items():
        img = Image.frombytes("L", (w, h), bytes(px))
        contrasted = ImageOps.autocontrast(img, cutoff=1)
        out.append({
            "name": name, "width": w, "height": h, "gray": px,
            "autocontrast": list(contrasted.tobytes()),
            "sharpness": ImageStat.Stat(contrasted.filter(_LAPLACIAN)).var[0],
        })
    return out


if __name__ == "__main__":
    (HERE / "vectors.json").write_text(json.dumps({"source": "Pillow, backend/bill_reader/quality.py kernel", "vectors": vectors()}) + "\n")
