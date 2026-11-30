"""Fail if a measured number in the Devpost draft or README isn't backed by docs/RESULTS.md or eval/results/.

    .venv/bin/python scripts/check_numbers.py            # exit 1 and list every unbacked number

What counts as a measured number: scores ("57/60", "57 of 60"), costs ("$0.0098") and timings ("2.8 s", "9.7 seconds").
Each must appear in docs/RESULTS.md or in a text/CSV/JSON file under eval/results/. Facts from outside sources (poverty
percentages, dollar totals from news reports) aren't checked here; they're in docs/research/week2-facts.md with links.
A number that is legitimately from elsewhere goes in ALLOWED with where it comes from, never silently.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[1]
CHECKED = [REPO / "docs" / "DEVPOST.md", REPO / "README.md"]
SOURCES = [REPO / "docs" / "RESULTS.md", *sorted((REPO / "eval" / "results").glob("*.*")),
           REPO / "eval" / "cross_check" / "README.md"]

# number -> where it comes from (not a script run in eval/results)
ALLOWED = {
    "11/12": "hand spot-check of 2 policies in the first version (README 'Policy reader accuracy')",
    "29/30": "first-version re-run of 2 policies (README, history section)",
    "35/36": "B's AI-written six-policy key, reported as a cross-check (eval/cross_check/README.md)",
    "17/20": "policies readable out of B's list (eval/verify/README.md)",
    "3/20": "policies not readable out of B's list (eval/verify/README.md)",
    "8.1 s": "first live read of Mad River in the app, Nov 23 (docs/AI_DEV_LOG.md entry 10)",
    "0/5": "OCR baseline on bill_12_very_blurry: all 5 checks false in eval/results/bench_bill_reader.json (methods.B.rows)",
    "30 s": "a setting, not a measurement: BILL_TOTAL_TIMEOUT_S in backend/llm_retry.py",
    "20 s": "an estimate of time per field in the verification pack (eval/verify/README.md), not a measurement",
    "$0.10": "an estimate of the older single evals' cost in the README's run instructions, not a result",
}

FRACTION = re.compile(r"(?<![\d/.$])(\d{1,4})\s*(?:/|\bof\b)\s*(\d{1,4})(?![\d/])")
MONEY = re.compile(r"\$0\.\d{2,4}\b")
SECONDS = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d)?)\s?(?:s|seconds)\b")
DATE_LIKE = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}")


def _corpus() -> str:
    parts = []
    for path in SOURCES:
        if path.exists() and path.suffix in {".md", ".json", ".csv", ".txt"}:
            parts.append(path.read_text(errors="ignore"))
    text = "\n".join(parts)
    return text + "\n" + re.sub(r"\s+", " ", text)


def numbers_in(text: str) -> list[str]:
    text = DATE_LIKE.sub(" ", text)
    out = [f"{a}/{b}" for a, b in FRACTION.findall(text) if int(a) <= int(b)]
    out += MONEY.findall(text)
    out += [f"{v} s" for v in SECONDS.findall(text)]
    return sorted(set(out))


def backed(token: str, corpus: str) -> bool:
    if token in ALLOWED:
        return True
    if token.endswith(" s"):
        value = token[:-2]
        return bool(re.search(rf"(?<![\d.]){re.escape(value)}\s?s\b", corpus))
    if "/" in token:
        a, b = token.split("/")
        return bool(re.search(rf"(?<![\d.]){a}/{b}(?!\d)|(?<![\d.]){a} of {b}(?!\d)", corpus))
    return token in corpus or token.rstrip("0") in corpus


def _without_commit_list(text: str) -> str:
    """The generated git-log block quotes commit subjects, which aren't claims."""
    return re.sub(r"<!-- changes:start.*?<!-- changes:end -->", " ", text, flags=re.S)


def unbacked(paths: Optional[list[Path]] = None) -> dict[str, list[str]]:
    corpus = _corpus()
    out = {}
    for path in paths or CHECKED:
        missing = [t for t in numbers_in(_without_commit_list(path.read_text())) if not backed(t, corpus)]
        if missing:
            out[path.relative_to(REPO).as_posix()] = missing
    return out


def main() -> int:
    bad = unbacked()
    if not bad:
        print(f"ok: every score, cost and timing in {', '.join(p.name for p in CHECKED)} is in docs/RESULTS.md or eval/results/")
        return 0
    for path, tokens in bad.items():
        print(f"{path}: not found in docs/RESULTS.md or eval/results/: {', '.join(tokens)}")
    print("Fix the text from RESULTS.md, re-run the eval, or add the number to ALLOWED with its source.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
