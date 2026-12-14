#!/usr/bin/env python3
"""Download and SHA-256-verify the 40 official ACL Anthology PDFs."""

import argparse
import csv
import hashlib
from pathlib import Path
import sys
import urllib.request


ROOT = Path(__file__).resolve().parents[2]
SPLITS = {
    "dev": (ROOT / "data/sources.csv", ROOT / "data"),
    "heldout": (ROOT / "data/heldout/sources.csv", ROOT / "data/heldout"),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_split(name: str, check_only: bool) -> tuple[int, int]:
    csv_path, target_dir = SPLITS[name]
    ok = 0
    failed = 0
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        pid = row["id"]
        dest = target_dir / row["file"]
        expected = row["sha256"].strip().lower()
        if dest.is_file():
            actual = sha256_file(dest)
            if actual == expected:
                print(f"[OK]   {pid} {dest.relative_to(ROOT)}")
                ok += 1
                continue
            if check_only:
                print(f"[FAIL] {pid} hash mismatch ({actual[:12]} != {expected[:12]})", file=sys.stderr)
                failed += 1
                continue
            print(f"[WARN] {pid} existing file hash mismatch; re-downloading...")
        elif check_only:
            print(f"[MISS] {pid} {dest.relative_to(ROOT)}", file=sys.stderr)
            failed += 1
            continue

        url = row["pdf_url"].strip()
        print(f"[GET]  {pid} <- {url}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "paper-insight-nlp/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
        except Exception as exc:
            print(f"[ERR]  {pid} download failed: {exc}", file=sys.stderr)
            failed += 1
            continue

        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            print(f"[ERR]  {pid} downloaded hash mismatch ({actual[:12]} != {expected[:12]})", file=sys.stderr)
            failed += 1
            continue
        dest.write_bytes(data)
        print(f"[OK]   {pid} saved ({len(data):,} bytes, SHA-256 verified)")
        ok += 1
    return ok, failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("all", "dev", "heldout"), default="all")
    parser.add_argument("--check-only", action="store_true", help="Verify local PDFs without downloading")
    args = parser.parse_args()

    selected = ("dev", "heldout") if args.split == "all" else (args.split,)
    total_ok = total_fail = 0
    for split in selected:
        ok, fail = fetch_split(split, args.check_only)
        total_ok += ok
        total_fail += fail
    print(f"Summary: {total_ok} verified, {total_fail} missing/failed.")
    if total_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
