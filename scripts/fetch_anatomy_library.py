#!/usr/bin/env python3
"""Anatomy Builder 3D — Open-Source Z-Anatomy 9-System GLB Library Fetcher & Part Searcher.

Downloads and caches the CC BY-SA 4.0 Z-Anatomy 9-system `.glb` release
(`MJunJunJun/anatomy-digital-models` v1.0 quest release, ~90 MB) once into a local cache
so any body part (knee, shoulder, elbow, hand, ankle, spine, heart, brain...) can be
extracted in seconds with zero modeling cost!

Usage:
  python scripts/fetch_anatomy_library.py
  python scripts/fetch_anatomy_library.py --search meniscus
  python scripts/fetch_anatomy_library.py --search ulnar --cache-dir ./z_anatomy
"""

from __future__ import annotations

import argparse
import re
import urllib.request
import zipfile
from pathlib import Path

RELEASE_URL = (
    "https://github.com/MJunJunJun/anatomy-digital-models/releases/download/v1.0/"
    "anatomy-digital-models-v1.0-quest.zip"
)


def default_cache_dir() -> Path:
    return Path.home() / ".cache" / "anatomy-builder-3d"


def ensure_library(cache_dir: Path) -> Path:
    glb_dir = cache_dir / "glb"
    if glb_dir.exists() and list(glb_dir.rglob("01_skeletal.glb")):
        return glb_dir

    cache_dir.mkdir(parents=True, exist_ok=True)
    zip_path = cache_dir / "anatomy-digital-models-v1.0-quest.zip"
    if not zip_path.exists() or zip_path.stat().st_size < 50_000_000:
        print(f"Downloading Z-Anatomy 9-system GLB atlas (~90 MB, CC BY-SA 4.0)...")
        print(f"  URL -> {RELEASE_URL}")
        req = urllib.request.Request(RELEASE_URL, headers={"User-Agent": "anatomy-builder-3d/1.0"})
        with urllib.request.urlopen(req, timeout=180) as resp, open(zip_path, "wb") as out:
            total = int(resp.headers.get("Content-Length", "0") or 0)
            done = 0
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if total > 0 and done % (10 * 1024 * 1024) < 1024 * 256:
                    print(f"  {done / 1048576:.1f} / {total / 1048576:.1f} MB", flush=True)
        print(f"Downloaded -> {zip_path} ({zip_path.stat().st_size / 1048576:.1f} MB)")

    print(f"Extracting GLBs & CSV manifests -> {glb_dir} ...")
    glb_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(glb_dir)
    print(f"Ready! Cached 9-system anatomy atlas at: {glb_dir}")
    return glb_dir


def search_parts(glb_dir: Path, pattern: str, limit: int = 40) -> None:
    rx = re.compile(pattern, re.IGNORECASE)
    hits = 0
    for csv_file in sorted(glb_dir.rglob("*_manifest.csv")):
        for line in csv_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if rx.search(line):
                print(f"  [{csv_file.name.replace('_manifest.csv', '.glb')}] {line}")
                hits += 1
                if hits >= limit:
                    print(f"... stopped at {limit} matches (refine --search keyword)")
                    return
    print(f"Found {hits} matching part(s) for '{pattern}'.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Download/cache Z-Anatomy GLB library and search anatomical part names")
    ap.add_argument("--cache-dir", type=Path, default=default_cache_dir(), help="Local cache directory")
    ap.add_argument("--search", type=str, default=None, help="Case-insensitive regex/keyword to search part names")
    ap.add_argument("--limit", type=int, default=40, help="Max search hits to display")
    args = ap.parse_args()

    glb_dir = ensure_library(args.cache_dir.resolve())
    if args.search:
        search_parts(glb_dir, args.search, args.limit)
    else:
        glbs = sorted(glb_dir.rglob("*.glb"))
        print(f"\nCached {len(glbs)} system GLB files in {glb_dir}:")
        for g in glbs:
            print(f"  - {g.name:28s} ({g.stat().st_size / 1048576:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
