"""Every environment variable the code reads, generated from the code (not typed), diffed against .env.example.

    python scripts/env_audit.py            # table + drift report; exit 1 if a variable is missing from an example
    python scripts/env_audit.py --markdown # just the table, for docs/DEPLOY.md

Backend: os.getenv / os.environ[...] / demo_mode._flag(<name>) in backend/, api/, eval/, scripts/.
Front end: process.env.NAME in frontend/ (app, components, lib, proxy.ts, next.config.ts).
WHERE and SECRET come from the small table below (a person's call, reviewed by the release captain); a variable the
code reads that is not in the table is printed as "UNCLASSIFIED" so a new one can't slip through.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PY_DIRS = ("backend", "api", "eval", "scripts")
TS_DIRS = ("frontend/app", "frontend/components", "frontend/lib", "frontend/proxy.ts", "frontend/next.config.ts")
EXAMPLES = {"backend": REPO / ".env.example", "frontend": REPO / "frontend" / ".env.example"}

PY_PATTERNS = (
    re.compile(r"""os\.(?:getenv|environ\.get)\(\s*["']([A-Z][A-Z0-9_]+)["']"""),
    re.compile(r"""os\.environ\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
    re.compile(r"""_flag\(\s*["']([A-Z][A-Z0-9_]+)["']"""),
)
# os.getenv(FLAG) where FLAG = "NAME" is a constant in the same file (backend/bill_reader/second_opinion.py)
PY_INDIRECT = re.compile(r"""(?:os\.getenv|os\.environ\.get|_flag)\(\s*([A-Z][A-Z0-9_]*)\s*[,)]""")
PY_CONSTANT = r"""^\s*{name}\s*(?::\s*str\s*)?=\s*["']([A-Z][A-Z0-9_]+)["']"""
TS_PATTERN = re.compile(r"process\.env\.([A-Z][A-Z0-9_]+)")

# Set by the platform or only by test runners: never in .env.example, never set by hand on Vercel.
PLATFORM = {"VERCEL_ENV", "VERCEL_GIT_COMMIT_SHA", "NODE_ENV"}
TEST_ONLY = {"PW_PRODUCTION", "PROPERTY_EXAMPLES"}

# name -> (production, preview, local, secret, note). "unset" means it must NOT be set there.
CLASSIFIED: dict[str, tuple[str, str, str, bool, str]] = {
    "ANTHROPIC_API_KEY": ("set", "set (or unset: cache only)", "optional", True, "backend project only"),
    "ANTHROPIC_MODEL": ("optional", "optional", "optional", False, "default claude-sonnet-5-5"),
    "ANTHROPIC_EFFORT": ("optional", "optional", "optional", False, "default medium"),
    "LLM_PROVIDER": ("optional", "optional", "optional", False, "default anthropic"),
    "GEMINI_API_KEY": ("unset", "unset", "optional", True, "only with LLM_PROVIDER=gemini"),
    "GEMINI_MODEL": ("unset", "unset", "optional", False, "only with LLM_PROVIDER=gemini"),
    "PRICE_IN_PER_M": ("unset", "unset", "optional", False, "cost-estimate override"),
    "PRICE_OUT_PER_M": ("unset", "unset", "optional", False, "cost-estimate override"),
    "DEMO_CACHE_ONLY": ("decide", "1", "optional", False, "1 = policies only from cache"),
    "BILL_CACHE_ONLY": ("decide", "1", "optional", False, "1 = only the sample bills (no model call at all)"),
    "LIVE_MODE": ("optional", "optional", "optional", False, "0 = no reading a policy from a URL"),
    "DEMO_TRIGGERS": ("unset", "unset", "optional", False, "must be unset in production"),
    "DAILY_AI_BUDGET_USD": ("set", "set", "optional", False, "default 5.00 per instance per UTC day"),
    "AI_KILL_SWITCH": ("unset", "optional", "optional", False, "1 = AI reads off now"),
    "RATE_LIMIT_CLIENT_IP_HEADER": ("set", "set", "unset", False, "x-vercel-forwarded-for on Vercel"),
    "BILLBACK_ENV": ("unset", "unset", "optional", False, "production headers off Vercel; Vercel uses VERCEL_ENV"),
    "BULK_BUDGET_USD": ("unset", "unset", "optional", False, "local eval script only (scripts/bulk), default 15"),
    "CITATIONS_BUDGET_USD": ("unset", "unset", "optional", False, "local eval script only (eval/citations_check), default 5"),
    "CHATBOT_EVAL_BUDGET_USD": ("unset", "unset", "optional", False, "local eval script only (eval/chatbot_vs_billback), default 5"),
    "OCR_SECOND_OPINION": ("unset", "unset", "optional", False, "needs the tesseract binary: off on Vercel"),
    "IRS_ESTIMATES": ("decide", "optional", "optional", False, "PR #53: IRS-filing estimate for hospitals with no read policy; 1 only after B's OK"),
    "BACKEND_URL": ("set", "set", "optional", False, "front-end project; baked in at build time"),
    "NEXT_PUBLIC_DEMO_MODE": ("decide", "optional", "optional", False, "front end; 1 = labeled sample if the API is down"),
    "NEXT_PUBLIC_SHOW_STATES": ("unset", "optional", "optional", False, "front end; must be unset in production"),
    "NEXT_PUBLIC_DEMO_TRIGGERS": ("unset", "unset", "optional", False, "front end; must be unset in production"),
}


def _files(roots: tuple[str, ...], suffixes: tuple[str, ...]) -> list[Path]:
    out: list[Path] = []
    for root in roots:
        path = REPO / root
        if path.is_file():
            out.append(path)
        elif path.is_dir():
            out += [p for p in path.rglob("*") if p.suffix in suffixes and "node_modules" not in p.parts
                    and "tests" not in p.parts and not p.name.startswith("test_") and ".test." not in p.name]
    return sorted(out)


def read_by_code() -> dict[str, dict[str, set[str]]]:
    """{name: {"side": {"backend"|"frontend"}, "files": {relative paths}}}"""
    found: dict[str, dict[str, set[str]]] = {}

    def add(name: str, side: str, path: Path) -> None:
        entry = found.setdefault(name, {"side": set(), "files": set()})
        entry["side"].add(side)
        entry["files"].add(str(path.relative_to(REPO)))

    for path in _files(PY_DIRS, (".py",)):
        text = path.read_text(errors="ignore")
        for pattern in PY_PATTERNS:
            for name in pattern.findall(text):
                add(name, "backend", path)
        for const in set(PY_INDIRECT.findall(text)):
            for name in re.findall(PY_CONSTANT.format(name=re.escape(const)), text, flags=re.M):
                add(name, "backend", path)
    for path in _files(TS_DIRS, (".ts", ".tsx", ".mjs")):
        for name in TS_PATTERN.findall(path.read_text(errors="ignore")):
            add(name, "frontend", path)
    return found


def in_example(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return set(re.findall(r"^\s*#?\s*([A-Z][A-Z0-9_]+)=", path.read_text(), flags=re.M))


def audit() -> tuple[list[dict], list[str], list[str]]:
    code = read_by_code()
    examples = {side: in_example(path) for side, path in EXAMPLES.items()}
    rows, problems, notes = [], [], []
    for name in sorted(code):
        sides = sorted(code[name]["side"])
        if name in PLATFORM or name in TEST_ONLY:
            continue
        documented = [side for side in sides if name in examples[side]]
        missing = [side for side in sides if name not in examples[side]]
        for side in missing:
            problems.append(f"{name} is read by the {side} code but missing from {EXAMPLES[side].relative_to(REPO)}")
        prod, preview, local, secret, note = CLASSIFIED.get(name, ("UNCLASSIFIED",) * 3 + (False, "add to CLASSIFIED"))
        if name not in CLASSIFIED:
            problems.append(f"{name} is read by the code but not classified in scripts/env_audit.py")
        rows.append({"name": name, "side": "/".join(sides), "production": prod, "preview": preview, "local": local,
                     "secret": secret, "note": note, "documented": not missing})
    for side, names in examples.items():
        for name in sorted(names - set(code) - PLATFORM):
            notes.append(f"{name} is in {EXAMPLES[side].relative_to(REPO)} but no code on this branch reads it")
    return rows, problems, notes


def markdown(rows: list[dict]) -> str:
    lines = ["| Variable | Project | Production | Preview | Local | Secret | Note |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| `{r['name']}` | {r['side']} | {r['production']} | {r['preview']} | {r['local']} | "
                     f"{'**yes**' if r['secret'] else 'no'} | {r['note']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--markdown", action="store_true", help="print only the table")
    args = ap.parse_args(argv)
    rows, problems, notes = audit()
    print(markdown(rows))
    if args.markdown:
        return 0
    print()
    print("\n".join(f"DRIFT: {p}" for p in problems) if problems else "No drift: every variable the code reads is documented.")
    print("\n".join(f"NOTE: {n}" for n in notes))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
