#!/usr/bin/env python3
"""G6: fill the numbers in docs/pitch/additions.md from eval/results/ (never typed by hand).

Replaces everything between `<!-- generated:NAME:start -->` and `<!-- generated:NAME:end -->` markers. Run it after
any of the evals below change, then run scripts/check_numbers.py on the file (see --check).

    python scripts/pitch/build_additions.py [--check]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "pitch" / "additions.md"
RESULTS = ROOT / "eval" / "results"


def load(name: str) -> Optional[dict[str, Any]]:
    path = RESULTS / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


def policies_read() -> tuple[Optional[int], str]:
    index = json.loads((ROOT / "cache" / "policies" / "index.json").read_text())["hospitals"]
    bulk = load("bulk_policy_read")
    extra = bulk["policies_read"] if bulk else 0
    return len(index) + extra, f"{len(index)} curated (cache/policies) + {extra} bulk-read (eval/results/bulk_policy_read.json)"


def coverage_block() -> str:
    cov = load("irs_coverage")
    n, how = policies_read()
    if not cov:
        return "_Run `python -m eval.irs_coverage` first._"
    return (f"**Policies read: {n} · hospitals with an IRS-filing estimate: {cov['cms_hospitals_with_numeric_estimate']:,} · "
            f"hospitals searchable: {cov['cms_hospitals']:,}**\n\n"
            f"Sources: policies read = {how}; estimates = `eval/results/irs_coverage.json` "
            f"(`cms_hospitals_with_numeric_estimate`); searchable = the CMS Hospital General Information list "
            f"(`cms_hospitals`, from #17). The bulk reads are not person-checked yet "
            f"(`eval/bulk_spotcheck_TODO.csv`: {(load('bulk_policy_read') or {}).get('person_spot_checked', 'TODO(team)')}), "
            f"so say \"read\", not \"verified\".")


def chatbot_block() -> str:
    cb = load("chatbot_vs_billback")
    if not cb:
        return "_Run `python -m eval.chatbot_vs_billback` first._"
    s = cb["summary"]

    def runs(arm: str, c: str) -> str:
        return "/".join(str(v) for v in s[arm][c]["per_run"])

    bb = lambda c: s["billback"][c]["per_run"][0]  # noqa: E731
    return "\n".join([
        f"- Same 10 fictional households, same facts; the chatbot is `{cb['chatbot_model']}` with no system prompt "
        f"(BillBack's own model), 3 runs each (`eval/results/chatbot_vs_billback.md`, rubric committed first).",
        f"- The chatbot **does** mention financial assistance (runs: {runs('b1', 'C1')} of 10). Say so.",
        f"- Correct free-care limit for this hospital: chatbot alone {runs('b1', 'C3')} of 10 per run; with the policy PDF "
        f"{runs('b2', 'C3')}; BillBack {bb('C3')} of 10 (BillBack states it in its free-care results).",
        f"- Application window: the chatbot with the PDF names it {runs('b2', 'C4')} of 10; BillBack {bb('C4')} of 10. "
        "**A gap to fix or to admit, not to hide.**",
        "- Correct outcome for this patient (C2) and \"gives you something to send\" (C5) are person-scored: "
        "TODO(team) until Anish fills `eval/chatbot_person_scoring_TODO.csv`. Don't quote them before.",
    ])


def proof_block() -> str:
    lines = []
    agree = load("irs_vs_policy")
    if agree:
        f, d = agree["free_care"], agree["discount"]
        lines.append(f"- Two independent sources: the hospital's IRS filing agrees with the policy we read for "
                     f"{f['agree']}/{f['comparable']} free-care limits and {d['agree']}/{d['comparable']} discount limits; "
                     f"every disagreement is listed (`eval/results/irs_vs_policy.md`).")
    cit = load("citations_check")
    if cit:
        f, d = cit["summary"]["free_care"], cit["summary"]["discount"]
        lines.append(f"- A second, independent read with Claude's Citations API agrees with the reader on "
                     f"{f['agree']}/{f['comparable']} free-care and {d['agree']}/{d['comparable']} discount limits "
                     f"(`eval/results/citations_check.md`).")
    link = load("irs_link_check")
    if link:
        lines.append(f"- IRS↔CMS links: {link['checks']['cross_state_links']} cross-state, "
                     f"{link['checks']['distinctive_word_rule_failures']} name-rule failures out of {link['links']:,}; "
                     f"person spot-check: {link['person_checked_links']}.")
    return "\n".join(lines) or "_No proof results yet._"


def build() -> str:
    text = DOC.read_text()
    for name, fn in (("coverage", coverage_block), ("chatbot", chatbot_block), ("proof", proof_block)):
        text = re.sub(rf"(<!-- generated:{name}:start -->).*?(<!-- generated:{name}:end -->)",
                      lambda m, body=fn(): f"{m.group(1)}\n{body}\n{m.group(2)}", text, flags=re.S)
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="also run scripts/check_numbers.py on the file")
    args = ap.parse_args()
    DOC.write_text(build())
    print(f"wrote {DOC.relative_to(ROOT)}")
    if args.check:
        sys.path.insert(0, str(ROOT))
        from scripts.check_numbers import unbacked

        bad = unbacked([DOC])
        if bad:
            print(f"check_numbers: unbacked numbers: {bad}")
            return 1
        print("check_numbers: ok, every score, cost and timing is in docs/RESULTS.md or eval/results/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
