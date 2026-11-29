#!/usr/bin/env python3
"""Re-download the benchmark instances and best-known solutions.

Source: https://github.com/vidalt/CVRPLIB  (mirror of CVRPLIB, PUC-Rio).
The files are committed to the repository, so this script only needs to run
when the data directory is missing or must be refreshed.

Usage:  python scripts/download_data.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com/repos/vidalt/CVRPLIB/contents/"
RAW = "https://raw.githubusercontent.com/vidalt/CVRPLIB/master/"
HEADERS = {"User-Agent": "cse620-cvrp-study"}

# P-set instances used in the suite (the E set is taken completely).
P_SUBSET = [
    "P-n16-k8", "P-n19-k2", "P-n20-k2", "P-n21-k2", "P-n22-k2",
    "P-n22-k8", "P-n23-k8", "P-n40-k5", "P-n45-k5", "P-n101-k4",
]


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def _get_json(url: str):
    return json.loads(_get(url))


def download() -> None:
    for dataset, subset in [("E", None), ("P", P_SUBSET)]:
        for kind, outdir in [("Instances", "data/benchmark"), ("Solutions", "data/bks")]:
            dest_dir = ROOT / outdir
            dest_dir.mkdir(parents=True, exist_ok=True)
            listing = _get_json(f"{API}{dataset}/{kind}")
            names = [entry["name"] for entry in listing]
            if subset:
                names = [n for n in names if Path(n).stem in subset]
            for name in names:
                dest = dest_dir / name
                if dest.exists():
                    continue
                dest.write_bytes(_get(f"{RAW}{dataset}/{kind}/{name}"))
                print(f"downloaded {dest.relative_to(ROOT)}")
    print("done.")


if __name__ == "__main__":
    if not os.environ.get("HOME") and sys.version_info < (3, 10):  # pragma: no cover
        raise SystemExit("unsupported environment")
    download()
