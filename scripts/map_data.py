"""Data for the home-page map, from the data files (never typed by hand).

    .venv/bin/python scripts/map_data.py            -> frontend/lib/map_data.json
    .venv/bin/python scripts/map_data.py --check    -> exit 1 if the saved file's counts are out of date (no Census files needed)

Run it after `scripts/coverage_counts.py` whenever the policies, the CMS list or the CMS links change.

What it writes:
  states  one entry per state/territory code in the CMS list: `searchable` (CMS hospitals), `covered` (CMS hospitals
          linked to a read policy), `policies` (slugs whose `states` include it), `best_free` (the most generous
          free-care limit among those policies, a percent of the poverty line, or null when none states one) and
          `law` (the state has an entry in data/state_laws.json).
  laws    the entries of data/state_laws.json, keyed by state (summary in English and Spanish, citation, link, the
          day it was checked), so the panel can show them without another request.
  points  one per read policy, at its main hospital: `slug`, `name`, `source_url`, `city`, `state`, `lon`, `lat`, `source`.
  meta    sources, totals and `generated_on`.

Where a point comes from, in this order (`source` says which one was used):
  1. `place`        the policy's `city, state` in cache/policies/index.json, looked up in the Census Gazetteer Places file.
  2. `cms_zip`      no city (or not in the Places file): the city, in the policy's own state, where the policy has the
                    most linked CMS hospitals. Ties go to the city of the lowest CMS number among hospitals named in the
                    policy. The point is the ZIP, in the Gazetteer ZCTA file, of that city's first hospital (named in
                    the policy first, then by CMS number) whose ZIP has a ZCTA (a PO-box ZIP has none).
  3. `policy_zip`   no linked hospital either: the ZIP of the mailing address in the policy's own "how to apply" text.

The Census files are public domain. They are downloaded to a temporary folder (or read from --census-dir) and are
not committed.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any, Optional

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from backend import policies  # noqa: E402

OUT = REPO / "frontend/lib/map_data.json"
GAZETTEER_YEAR = 2025
GAZETTEER_BASE = f"https://www2.census.gov/geo/docs/maps-data/data/gazetteer/{GAZETTEER_YEAR}_Gazetteer"
PLACES_FILE = f"{GAZETTEER_YEAR}_Gaz_place_national"
ZCTA_FILE = f"{GAZETTEER_YEAR}_Gaz_zcta_national"

# Words the Census puts after a place name ("Chillicothe city", "Boys Town village").
_PLACE_KINDS = re.compile(
    r"\s+(city|town|village|borough|CDP|municipality|city and borough|unified government|metro government|"
    r"metropolitan government|consolidated government|urban county|corporation)(\s+\(balance\))?$",
    re.IGNORECASE,
)


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower().replace("saint ", "st ")).strip()


def _title(city: str) -> str:
    """CMS writes cities in capitals ("WINSTON-SALEM"); show them as "Winston-Salem"."""
    return re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), city.strip())


# ---------- counts (no Census files needed) ----------


def _cms_rows() -> list[dict[str, str]]:
    with (REPO / "data/cms_hospitals.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _links() -> dict[str, dict[str, str]]:
    return json.loads((REPO / "data/cms_policy_links.json").read_text())["links"]


def build_laws() -> dict[str, dict[str, str]]:
    keep = ("summary_en", "summary_es", "citation", "url", "checked_on")
    return {s["state"]: {k: s[k] for k in keep} for s in json.loads((REPO / "data/state_laws.json").read_text())["states"]}


def law_states() -> set[str]:
    return set(build_laws())


def build_states() -> dict[str, dict[str, Any]]:
    """Per-state counts, policies and the most generous free-care limit."""
    searchable = Counter(r["state"] for r in _cms_rows())
    covered = Counter(link["state"] for link in _links().values())
    laws = law_states()
    applies: dict[str, list[str]] = defaultdict(list)
    free: dict[str, Optional[float]] = {}
    for h in policies.load_index():
        free[h["slug"]] = next(
            (row["free_max_percent"] for row in policies.list_hospitals() if row["slug"] == h["slug"]), None
        )
        for state in h["states"]:
            applies[state].append(h["slug"])
    out: dict[str, dict[str, Any]] = {}
    for state in sorted(set(searchable) | set(applies) | laws):
        slugs = sorted(applies.get(state, []))
        limits = [free[s] for s in slugs if free[s] is not None]
        out[state] = {
            "searchable": searchable.get(state, 0),
            "covered": covered.get(state, 0),
            "policies": slugs,
            "best_free": max(limits) if limits else None,
            "law": state in laws,
        }
    return out


def totals(states: dict[str, dict[str, Any]]) -> dict[str, Any]:
    free = [h["free_max_percent"] for h in policies.list_hospitals() if h["free_max_percent"] is not None]
    return {
        "policies": len(policies.load_index()),
        "free_min": min(free),
        "free_max": max(free),
        "searchable": sum(s["searchable"] for s in states.values()),
        "covered": sum(s["covered"] for s in states.values()),
    }


# ---------- points (needs the Census Gazetteer files) ----------


def _gazetteer(name: str, census_dir: Path) -> list[dict[str, str]]:
    """Rows of one Gazetteer file, downloaded into census_dir when it isn't there yet."""
    txt = census_dir / f"{name}.txt"
    if not txt.exists():
        url = f"{GAZETTEER_BASE}/{name}.zip"
        print(f"downloading {url}")
        with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 (fixed https census.gov URL)
            archive = zipfile.ZipFile(io.BytesIO(resp.read()))
        txt.write_bytes(archive.read(f"{name}.txt"))
    with txt.open(newline="", encoding="utf-8-sig") as f:
        # The 2025 files are pipe-delimited; earlier years used tabs.
        delimiter = "|" if "|" in f.readline() else "\t"
        f.seek(0)
        reader = csv.DictReader(f, delimiter=delimiter)
        return [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in reader]


def load_places(census_dir: Path) -> dict[tuple[str, str], tuple[float, float]]:
    """(state, normalized place name) -> (lon, lat). When a name appears twice in a state, the larger place wins."""
    best: dict[tuple[str, str], tuple[int, float, float]] = {}
    for row in _gazetteer(PLACES_FILE, census_dir):
        key = (row["USPS"], _norm(_PLACE_KINDS.sub("", row["NAME"])))
        land = int(row["ALAND"])
        if key not in best or land > best[key][0]:
            best[key] = (land, float(row["INTPTLONG"]), float(row["INTPTLAT"]))
    return {key: (lon, lat) for key, (_, lon, lat) in best.items()}


def load_zctas(census_dir: Path) -> dict[str, tuple[float, float]]:
    return {r["GEOID"]: (float(r["INTPTLONG"]), float(r["INTPTLAT"])) for r in _gazetteer(ZCTA_FILE, census_dir)}


def main_hospital(
    slug: str, state: str, links: dict[str, dict[str, str]], zips: dict[str, str], zctas: dict[str, Any]
) -> Optional[tuple[str, dict[str, str]]]:
    """(ccn, link) of the hospital that stands for a policy with no usable city. None when nothing usable is linked."""
    here = sorted((ccn, link) for ccn, link in links.items() if link["slug"] == slug and link["state"] == state)
    if not here:
        return None
    # Hospitals named in the policy first, then by CMS number.
    ordered = sorted(here, key=lambda item: (item[1]["evidence"] != "named_in_policy", item[0]))
    per_city = Counter(link["city"] for _, link in here)
    most = max(per_city.values())
    city = next(link["city"] for _, link in ordered if per_city[link["city"]] == most)
    # A PO-box ZIP (Novant Presbyterian, 28233) has no ZCTA: take the next hospital in the same city.
    return next(((ccn, link) for ccn, link in ordered if link["city"] == city and zips.get(ccn, "")[:5] in zctas), None)


_ADDRESS_ZIP = r"([A-Z][A-Za-z .'-]+?),\s*{state}\s+(\d{{5}})\b"


def policy_address(slug: str, state: str) -> Optional[tuple[str, str]]:
    """(city, zip) from the mailing address in the policy's "how to apply" text, in the policy's own state."""
    rules, _ = policies.load_policy(slug)
    match = re.search(_ADDRESS_ZIP.format(state=re.escape(state)), rules.how_to_apply or "")
    if not match:
        return None
    return match.group(1).split(",")[-1].strip(), match.group(2)


def build_points(census_dir: Path) -> list[dict[str, Any]]:
    places = load_places(census_dir)
    zctas = load_zctas(census_dir)
    links = _links()
    zips = {r["ccn"]: r["zip"] for r in _cms_rows()}
    points = []
    for h in policies.load_index():
        slug, state = h["slug"], h["state"]
        point: dict[str, Any] = {"slug": slug, "name": h["hospital_name"], "state": state,
                                 "source_url": h.get("source_url")}
        hit = places.get((state, _norm(h["city"]))) if h.get("city") else None
        if hit:
            point |= {"city": h["city"], "lon": hit[0], "lat": hit[1], "source": "place"}
        elif hospital := main_hospital(slug, state, links, zips, zctas):
            ccn, link = hospital
            lon, lat = zctas[zips[ccn][:5]]
            point |= {"city": _title(link["city"]), "lon": lon, "lat": lat, "source": "cms_zip",
                      "ccn": ccn, "hospital": link["cms_name"], "zip": zips[ccn][:5]}
        elif (address := policy_address(slug, state)) and address[1] in zctas:
            lon, lat = zctas[address[1]]
            point |= {"city": address[0], "lon": lon, "lat": lat, "source": "policy_zip", "zip": address[1]}
        else:
            raise SystemExit(f"no location for {slug}: add a city to cache/policies/index.json")
        point["lon"], point["lat"] = round(point["lon"], 4), round(point["lat"], 4)
        points.append(point)
    return points


def build(census_dir: Path) -> dict[str, Any]:
    states = build_states()
    return {
        "meta": {
            "generated_on": date.today().isoformat(),
            "generated_by": "scripts/map_data.py",
            "totals": totals(states),
            "source": {
                "counts": "data/cms_hospitals.csv, data/cms_policy_links.json, cache/policies/index.json, data/state_laws.json",
                "best_free": "free_max_percent of each saved policy (backend/policies.py), the same value /api/hospitals returns",
                "place": f"US Census Bureau, {GAZETTEER_YEAR} Gazetteer Files, Places ({PLACES_FILE}.txt)",
                "cms_zip": f"US Census Bureau, {GAZETTEER_YEAR} Gazetteer Files, ZIP Code Tabulation Areas ({ZCTA_FILE}.txt), "
                           "for the ZIP of the linked CMS hospital",
                "policy_zip": f"US Census Bureau, {GAZETTEER_YEAR} Gazetteer Files, ZIP Code Tabulation Areas ({ZCTA_FILE}.txt), "
                              "for the ZIP of the mailing address in the policy's own text",
                "gazetteer_url": GAZETTEER_BASE,
            },
        },
        "states": states,
        "laws": build_laws(),
        "points": build_points(census_dir),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--census-dir", type=Path, help="folder holding (or to receive) the two Gazetteer .txt files")
    parser.add_argument("--check", action="store_true", help="compare the saved file's counts with the data; write nothing")
    args = parser.parse_args()

    if args.check:
        saved = json.loads(OUT.read_text())
        states = build_states()
        if saved["states"] != states or saved["meta"]["totals"] != totals(states) or saved["laws"] != build_laws():
            print("frontend/lib/map_data.json is out of date: run scripts/map_data.py")
            return 1
        print("frontend/lib/map_data.json matches the data files")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        census_dir = args.census_dir or Path(tmp)
        census_dir.mkdir(parents=True, exist_ok=True)
        out = build(census_dir)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(out["meta"]["totals"], f"{len(out['points'])} points -> {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
