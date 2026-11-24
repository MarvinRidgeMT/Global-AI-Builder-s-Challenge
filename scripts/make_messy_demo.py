"""Demo fixtures for three messy documents (week-2 brief 2c): collections letter, page 2 of 2, several accounts.

Copies each fictional image from eval/data/messy/ to frontend/public/samples/ (the "Try a messy sample" picker
uploads it), stores the app's real read of it from the last messy-document benchmark run in cache/bills/<sha256>.json
(BILL_CACHE_ONLY demo mode answers from there), and writes frontend/lib/messySamples.json for the /states page.
Every value comes from eval/results/bench_messy_bills.json; nothing is typed by hand.

    .venv/bin/python scripts/make_messy_demo.py           # from the saved benchmark run (no model call)
    .venv/bin/python scripts/make_messy_demo.py --live    # also read "page 2, then add page 1" live (~4 cents)

--live covers the video's "Add page 1" moment: the page-2 sample plus page 1 of the two-page document
(eval/data/messy/messy_07_two_pages_p1.jpg, copied to frontend/public/samples/messy-page1.jpg), read together in the
order the app sends them, and saved under the same cache key the API computes (demo_mode.upload_key).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SAMPLES = {"collections": "messy_13_collections", "page2": "messy_06_page2_only", "accounts": "messy_10_several_accounts"}


def add_page_one_live() -> None:
    sys.path.insert(0, str(REPO))
    from backend.bill_reader.pages import read_pages
    from backend.demo_mode import upload_key

    page2 = (REPO / "eval/data/messy/messy_06_page2_only.jpg").read_bytes()
    page1_src = REPO / "eval/data/messy/messy_07_two_pages_p1.jpg"
    shutil.copyfile(page1_src, REPO / "frontend/public/samples/messy-page1.jpg")
    page1 = page1_src.read_bytes()
    read = read_pages([(page2, "image/jpeg"), (page1, "image/jpeg")]).to_dict()
    (REPO / "cache/bills" / f"{upload_key([page2, page1])}.json").write_text(json.dumps(read, indent=2) + "\n")
    print(f"page 2 + page 1: {read['triage']['action']}, amount from page(s) {read['pages']['field_pages']['amount_due']}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="also read page 2 + page 1 together (one model call per page)")
    args = ap.parse_args()
    bench = json.loads((REPO / "eval/results/bench_messy_bills.json").read_text())
    rows = {r["name"]: r for r in bench["rows"]}
    out = {"source": f"eval/results/bench_messy_bills.json (run {bench['meta'].get('generated_at')}, "
                     f"commit {bench['meta'].get('git_commit')})", "samples": []}
    for sample_id, name in SAMPLES.items():
        row = rows[name]
        if "output" not in row:
            raise SystemExit(f"{name} has no saved read; run python -m eval.bench_messy_bills first")
        src = REPO / "eval/data/messy" / f"{name}.jpg"
        dst = REPO / "frontend/public/samples" / f"messy-{sample_id}.jpg"
        shutil.copyfile(src, dst)
        read = row["output"]
        (REPO / "cache/bills" / f"{hashlib.sha256(src.read_bytes()).hexdigest()}.json").write_text(
            json.dumps(read, indent=2) + "\n")
        out["samples"].append({"id": sample_id, "image": f"/samples/messy-{sample_id}.jpg", "read": read})
    (REPO / "frontend/lib/messySamples.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {len(SAMPLES)} messy demo samples")
    if args.live:
        add_page_one_live()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
