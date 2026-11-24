#!/usr/bin/env python3
"""G1 step 1: download the IRS Form 990 bulk XML, keep the latest Form 990 per EIN that carries Schedule H.

Public data only (IRS TEOS bulk downloads + EO BMF). Nothing about any patient.

* One zip at a time in a work dir under /tmp; each zip is deleted after it is scanned.
* Resume: `<work>/checkpoint.json` lists finished zips; a re-run skips them.
* Output (not committed; too large): `<work>/xml/<object_id>.xml.gz` for every kept return, and
  `<work>/harvest_manifest.jsonl` (one line per kept return: object_id, ein, source zip, member, sha256, bytes).
* Progress goes to `data/irs/run.log`; totals (bytes downloaded, wall clock) to `<work>/harvest_summary.json`,
  which `parse_schedule_h.py` copies into the committed meta.

Deflate64 members (most 2025/2026 zips) are decoded with the system `unzip` (Info-ZIP 6.00); Python's zipfile and
bsdtar cannot decode them. Every extracted member is checked against the zip's CRC-32 before it is kept.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.request
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "data" / "irs" / "run.log"
DEFAULT_WORK = Path("/tmp/billback_irs")
USER_AGENT = "BillBack research bot (hackathon project); contact: TODO(A)"
DOWNLOAD_PAGE = "https://www.irs.gov/charities-non-profits/form-990-series-downloads"
BASE = "https://apps.irs.gov/pub/epostcard/990/xml/{year}/"
BMF_URLS = [f"https://www.irs.gov/pub/irs-soi/eo{n}.csv" for n in (1, 2, 3, 4)]
SCHEDULE_H_TAG = b"IRS990ScheduleH"
UNZIP_BATCH = 2000  # members per rebuilt small zip (stays far below the 65,535-entry ZIP64 limit)


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"{stamp} {message}\n")
    print(f"{stamp} {message}", flush=True)


def download(url: str, dest: Path) -> int:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(request, timeout=120) as response, tmp.open("wb") as handle:
        shutil.copyfileobj(response, handle, length=1 << 20)
    tmp.replace(dest)
    return dest.stat().st_size


def zip_urls(years: list[int], page_html: str) -> list[str]:
    urls: list[str] = []
    for year in years:
        found = sorted(set(re.findall(rf"https?://apps\.irs\.gov/pub/epostcard/990/xml/{year}/{year}_TEOS_XML_[0-9A-Z]+\.zip", page_html)))
        urls.extend(found)
    return urls


def latest_990_per_ein(index_paths: dict[int, Path]) -> dict[str, dict]:
    """Latest Form 990 (not EZ/PF/T) per EIN across the given index years: max (TAX_PERIOD, SUB_DATE, RETURN_ID)."""
    latest: dict[str, dict] = {}
    for year, path in index_paths.items():
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("RETURN_TYPE") != "990" or not row.get("OBJECT_ID"):
                    continue
                ein = str(row.get("EIN") or "").zfill(9)
                key = (str(row.get("TAX_PERIOD") or ""), str(row.get("SUB_DATE") or ""), int(row.get("RETURN_ID") or 0))
                current = latest.get(ein)
                if current is None or key > current["_key"]:
                    latest[ein] = {
                        "_key": key,
                        "ein": ein,
                        "object_id": row["OBJECT_ID"],
                        "tax_period": row.get("TAX_PERIOD"),
                        "sub_date": row.get("SUB_DATE"),
                        "taxpayer_name": row.get("TAXPAYER_NAME"),
                        "index_year": year,
                        "xml_batch_id": row.get("XML_BATCH_ID"),
                    }
    return latest


def _object_id(member: str) -> str | None:
    match = re.search(r"(\d{18})_public\.xml$", member)
    return match.group(1) if match else None


def _raw_member(handle, info: zipfile.ZipInfo) -> bytes:
    """The member's compressed bytes, read straight from its local header."""
    handle.seek(info.header_offset)
    header = handle.read(30)
    if len(header) != 30 or header[:4] != b"PK\x03\x04":
        raise zipfile.BadZipFile(f"bad local header for {info.filename}")
    name_length, extra_length = struct.unpack("<2H", header[26:30])
    handle.seek(info.header_offset + 30 + name_length + extra_length)
    return handle.read(info.compress_size)


def _small_zip(members: list[tuple[zipfile.ZipInfo, bytes]]) -> bytes:
    """A plain (non-ZIP64) zip holding already-compressed members, so Apple's unzip can decode Deflate64.

    The IRS 2026 05A batch has >65,535 entries (ZIP64), which Apple's unzip 6.00 rejects as a whole."""
    local_parts: list[bytes] = []
    central_parts: list[bytes] = []
    offset = 0
    for info, raw in members:
        name = info.filename.encode("ascii")
        dt = info.date_time
        dosdate = (dt[0] - 1980) << 9 | dt[1] << 5 | dt[2]
        dostime = dt[3] << 11 | dt[4] << 5 | (dt[5] // 2)
        flags = info.flag_bits & ~0x08
        local = struct.pack("<4s5H3L2H", b"PK\x03\x04", 20, flags, info.compress_type, dostime, dosdate,
                            info.CRC, len(raw), info.file_size, len(name), 0) + name
        central = struct.pack("<4s6H3L5H2L", b"PK\x01\x02", 20, 20, flags, info.compress_type, dostime, dosdate,
                              info.CRC, len(raw), info.file_size, len(name), 0, 0, 0, 0, 0, offset) + name
        local_parts.append(local + raw)
        central_parts.append(central)
        offset += len(local) + len(raw)
    central_blob = b"".join(central_parts)
    end = struct.pack("<4s4H2LH", b"PK\x05\x06", 0, 0, len(members), len(members), len(central_blob), offset, 0)
    return b"".join(local_parts) + central_blob + end


def _members_unzip(zip_path: Path, infos: list[zipfile.ZipInfo], out_dir: Path) -> None:
    with zip_path.open("rb") as handle:
        for start in range(0, len(infos), UNZIP_BATCH):
            batch = infos[start : start + UNZIP_BATCH]
            small = out_dir / f"_batch_{start}.zip"
            small.write_bytes(_small_zip([(info, _raw_member(handle, info)) for info in batch]))
            done = subprocess.run(["unzip", "-q", "-o", str(small), "-d", str(out_dir)], capture_output=True)
            small.unlink()
            if done.returncode not in (0, 1):  # 1 = warnings only
                raise OSError(f"unzip failed ({done.returncode}): {done.stderr[:300]!r}")


def scan_zip(zip_path: Path, zip_url: str, wanted: dict[str, dict], xml_dir: Path, manifest) -> dict:
    """Keep wanted (latest-990) members that contain Schedule H. Returns per-zip counts."""
    counts = {"members": 0, "latest_990_members": 0, "schedule_h_kept": 0, "crc_failures": 0}
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        counts["members"] = len(infos)
        pick = [info for info in infos if _object_id(info.filename) in wanted]
        counts["latest_990_members"] = len(pick)
        needs_unzip = [info for info in pick if info.compress_type != zipfile.ZIP_DEFLATED and info.compress_type != zipfile.ZIP_STORED]
        extract_dir = zip_path.parent / (zip_path.stem + "_x")
        if needs_unzip:
            extract_dir.mkdir(exist_ok=True)
            _members_unzip(zip_path, needs_unzip, extract_dir)
        unzip_set = {info.filename for info in needs_unzip}
        for info in pick:
            if info.filename in unzip_set:
                path = extract_dir / info.filename
                data = path.read_bytes() if path.exists() else b""
            else:
                data = archive.read(info)
            if len(data) != info.file_size or zlib.crc32(data) != info.CRC:
                counts["crc_failures"] += 1
                continue
            if SCHEDULE_H_TAG not in data:
                continue
            object_id = _object_id(info.filename)
            (xml_dir / f"{object_id}.xml.gz").write_bytes(gzip.compress(data, compresslevel=6))
            row = wanted[object_id]
            manifest.write(json.dumps({
                "object_id": object_id,
                "ein": row["ein"],
                "tax_period": row["tax_period"],
                "taxpayer_name": row["taxpayer_name"],
                "index_year": row["index_year"],
                "source_zip": zip_url,
                "member": info.filename,
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            }) + "\n")
            counts["schedule_h_kept"] += 1
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", default="2026,2025", help="IRS publication years (latest two)")
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--limit-zips", type=int, default=0, help="debug: stop after N zips")
    args = parser.parse_args()
    years = [int(y) for y in args.years.split(",")]
    work = args.work
    xml_dir = work / "xml"
    xml_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = work / "checkpoint.json"
    checkpoint = json.loads(checkpoint_path.read_text()) if checkpoint_path.exists() else {"done": {}}
    summary_path = work / "harvest_summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {"bytes_downloaded": 0, "seconds": 0.0}
    started = time.time()

    free = shutil.disk_usage(work).free
    log(f"start harvest years={years} work={work} free_disk_gb={free / 1e9:.1f}")
    if free < 15e9:
        log("abort: less than 15 GB free")
        return 2

    page = urllib.request.urlopen(urllib.request.Request(DOWNLOAD_PAGE, headers={"User-Agent": USER_AGENT}), timeout=60).read().decode("utf-8", "replace")
    index_paths: dict[int, Path] = {}
    for year in years:
        dest = work / f"index_{year}.csv"
        if not dest.exists():
            summary["bytes_downloaded"] += download(BASE.format(year=year) + f"index_{year}.csv", dest)
        index_paths[year] = dest
    latest = latest_990_per_ein(index_paths)
    wanted = {row["object_id"]: row for row in latest.values()}
    log(f"index: {len(latest)} EINs with a Form 990; latest-return object ids: {len(wanted)}")

    for url in BMF_URLS:
        dest = work / Path(url).name
        if not dest.exists():
            summary["bytes_downloaded"] += download(url, dest)
    urls = zip_urls(years, page)
    log(f"zips listed on {DOWNLOAD_PAGE}: {len(urls)}")
    summary.update({"years": years, "zip_urls": urls, "index_urls": [BASE.format(year=y) + f"index_{y}.csv" for y in years],
                    "bmf_urls": BMF_URLS, "download_page": DOWNLOAD_PAGE, "latest_990_eins": len(latest)})

    with (work / "harvest_manifest.jsonl").open("a", encoding="utf-8") as manifest:
        for n, url in enumerate(urls, 1):
            if url in checkpoint["done"]:
                continue
            if args.limit_zips and n > args.limit_zips:
                break
            zip_path = work / Path(url).name
            t0 = time.time()
            size = download(url, zip_path)
            summary["bytes_downloaded"] += size
            counts = scan_zip(zip_path, url, wanted, xml_dir, manifest)
            manifest.flush()
            zip_path.unlink()
            counts.update({"bytes": size, "seconds": round(time.time() - t0, 1)})
            checkpoint["done"][url] = counts
            checkpoint_path.write_text(json.dumps(checkpoint, indent=1))
            summary["seconds"] = round(summary.get("seconds", 0) + (time.time() - started), 1)
            started = time.time()
            summary_path.write_text(json.dumps(summary, indent=1))
            log(f"[{n}/{len(urls)}] {Path(url).name}: {counts}")
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    summary["zips_done"] = len(checkpoint["done"])
    summary_path.write_text(json.dumps(summary, indent=1))
    kept = sum(c["schedule_h_kept"] for c in checkpoint["done"].values())
    log(f"done: {len(checkpoint['done'])}/{len(urls)} zips, schedule H returns kept={kept}, "
        f"bytes={summary['bytes_downloaded']}, seconds={summary['seconds']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
