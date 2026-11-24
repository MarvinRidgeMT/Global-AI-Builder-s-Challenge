"""One-screen benchmark card for the video (rubric A1, the 2:50 shot), drawn only from eval/results/*.json.

    .venv/bin/python scripts/benchmark_card.py          -> docs/img/benchmark.svg (open it full screen in a browser)

No number is typed in here: every figure comes from bench_bill_reader.json and bench_policy_reader.json through the same
code that writes docs/RESULTS.md. Plain SVG, no plotting library.
"""

from __future__ import annotations

import sys
from html import escape
from pathlib import Path
from typing import Any, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from eval import run_all  # noqa: E402
from eval.common import load_result  # noqa: E402

OUT = REPO / "docs" / "img" / "benchmark.svg"
W, H = 1600, 900
AI, OCR, INK, MUTED, LINE, BG = "#0f766e", "#a8a29e", "#1c1917", "#57534e", "#e7e5e4", "#fafaf9"
CONDITIONS = ("clean", "angled", "crumpled", "dim", "blurry")


def _text(x: float, y: float, s: str, size: int = 24, color: str = INK, weight: int = 400, anchor: str = "start") -> str:
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def _bars(a: dict[str, Any], b: dict[str, Any], x0: int, y0: int, height: int) -> list[str]:
    out, group, bar, gap = [], 150, 54, 12
    for i, cond in enumerate(CONDITIONS):
        x = x0 + i * group
        for j, (stats, color) in enumerate(((a, AI), (b, OCR))):
            ok, total = stats["by_condition"].get(cond, [0, 0])
            frac = ok / total if total else 0
            h = height * frac
            bx = x + j * (bar + gap)
            out.append(f'<rect x="{bx}" y="{y0 + height - h:.0f}" width="{bar}" height="{h:.0f}" rx="4" fill="{color}"/>')
            out.append(_text(bx + bar / 2, y0 + height - h - 10, f"{round(frac * 100)}%", 18, color if j == 0 else MUTED, 600, "middle"))
        out.append(_text(x + bar + gap / 2, y0 + height + 32, cond, 20, MUTED, 400, "middle"))
    out.append(f'<line x1="{x0 - 10}" y1="{y0 + height}" x2="{x0 + group * len(CONDITIONS) - 20}" y2="{y0 + height}" stroke="{LINE}" stroke-width="2"/>')
    return out


def card(bench: dict[str, Any], pb: Optional[dict[str, Any]]) -> str:
    _, stats = run_all.bill_section(bench)
    a, b = stats["a"], stats["b"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'font-family="Inter, -apple-system, Segoe UI, Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{BG}"/>',
         _text(80, 100, "Why an AI reads the bill, and code decides", 46, INK, 700),
         _text(80, 145, "Same 12 fictional bills, same scoring rules. AI = Claude Sonnet 5.5 (the reader the app ships). "
               "OCR = Tesseract + text rules.", 22, MUTED)]
    # left: bill photos
    s += [f'<rect x="60" y="185" width="900" height="650" rx="20" fill="white" stroke="{LINE}" stroke-width="2"/>',
          _text(100, 240, "Bill fields read correctly", 30, INK, 700),
          _text(100, 330, f"{a['correct']}/{a['total']}", 84, AI, 800),
          _text(100, 368, "AI", 24, AI, 600),
          _text(420, 330, f"{b['correct']}/{b['total']}", 84, MUTED, 800),
          _text(420, 368, "OCR baseline", 24, MUTED, 600),
          *_bars(a, b, 110, 430, 300),
          _text(100, 815, "By photo condition. They tie on clean bills; the gap is on the photos patients actually take.", 20, MUTED)]
    # right: wrong values + policy
    wrong_a, wrong_b = a.get("wrong_values_returned"), b.get("wrong_values_returned")
    s += [f'<rect x="1000" y="185" width="540" height="300" rx="20" fill="white" stroke="{LINE}" stroke-width="2"/>',
          _text(1040, 240, "Wrong values returned", 30, INK, 700),
          _text(1040, 330, f"{wrong_a}", 84, AI, 800), _text(1040, 368, "AI", 24, AI, 600),
          _text(1260, 330, f"{wrong_b}", 84, MUTED, 800), _text(1260, 368, "OCR baseline", 24, MUTED, 600),
          _text(1040, 420, "A value, but the wrong one. The AI's misses were", 20, MUTED),
          _text(1040, 448, "blanks marked unsure, so the patient checks them.", 20, MUTED)]
    s += [f'<rect x="1000" y="515" width="540" height="320" rx="20" fill="white" stroke="{LINE}" stroke-width="2"/>',
          _text(1040, 570, "Policy income limits", 30, INK, 700)]
    if pb:
        summ, acc = pb["summary"], pb["accuracy"]
        s += [_text(1040, 650, f"{summ['agree']}/{summ['fields_compared']}", 72, INK, 800),
              _text(1040, 690, f"fields where AI and a regex baseline agree ({summ['policies_compared']} policies)", 20, MUTED)]
        if acc["status"] == "pending":
            s += [_text(1040, 750, "Which one is right: being checked by a person.", 22, INK, 600),
                  _text(1040, 782, "Agreement isn't accuracy, so no number is claimed yet.", 20, MUTED)]
        else:
            s += [_text(1040, 750, f"Person-verified: AI {acc['ai_correct']}/{acc['verified_fields']}, "
                       f"regex {acc['baseline_correct']}/{acc['verified_fields']}", 24, INK, 600)]
    else:
        s += [_text(1040, 650, "not run yet", 30, MUTED)]
    when_a = ((bench.get("methods") or {}).get("A", {}).get("meta") or {}).get("generated_at", "?")[:10]
    s += [_text(80, 875, f"Source: eval/results/bench_bill_reader.json (AI run {when_a}), bench_policy_reader.json · "
               "full tables and every miss: docs/RESULTS.md", 18, MUTED), "</svg>"]
    return "\n".join(s) + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    bench = load_result("bench_bill_reader")
    if not bench:
        print("no eval/results/bench_bill_reader.json; run python eval/run_all.py first")
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(card(bench, load_result("bench_policy_reader")))
    print(f"wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
