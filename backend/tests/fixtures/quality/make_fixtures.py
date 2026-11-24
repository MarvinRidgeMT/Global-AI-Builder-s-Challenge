"""Makes the two generated photo-quality fixtures (fictional sample bill). Run from the repo root:

    python backend/tests/fixtures/quality/make_fixtures.py

The other cases in cases.json are existing fictional bills (sample_bills/, eval/data/bills/).
"""

from pathlib import Path

from PIL import Image, ImageEnhance

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[3] / "sample_bills" / "bill_01_clean.jpg"


def main() -> None:
    img = Image.open(SOURCE).convert("RGB")
    ImageEnhance.Brightness(img).enhance(0.12).save(HERE / "too_dark.jpg", "JPEG", quality=80)
    img.resize((400, round(img.height * 400 / img.width)), Image.Resampling.LANCZOS).save(HERE / "too_small.jpg", "JPEG", quality=85)


if __name__ == "__main__":
    main()
