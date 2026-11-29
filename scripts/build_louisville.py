#!/usr/bin/env python3
"""Build the real-world Louisville CVRP instance.

Steps
  1. Geocode a curated list of REAL Louisville-area food pantries / community
     ministries (Dare to Care partner agencies and similar; addresses collected
     from daretocare.org, louisvilleministries.org, Metro United Way and other
     public directories - see data/louisville/README.md) with the Nominatim
     geocoder (OpenStreetMap).  Results are cached in geocode_cache.json.
  2. Fetch a road-distance matrix (metres) between all sites from the OSRM
     public demo server (`/table/v1/driving/`).  Cached in osrm_matrix.json.
     The raw matrix is slightly asymmetric (one-way streets); we symmetrise it
     as the mean of both directions because the Clarke-Wright savings
     algorithm assumes a symmetric matrix.
  3. Assign each pantry an ASSUMED weekly demand: households served x 30 lb
     (one standard emergency food box).  These are realistic but invented
     values - real per-site demand data is not published.  Vehicle capacity is
     4,000 lb per route.
  4. Emit data/louisville/Louisville-n23.vrp (VRPLIB format, EXPLICIT
     LOWER_ROW road matrix + lat/lon coordinates) and sites.csv.

Usage (from the project root; network required on first run):
  python scripts/build_louisville.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "louisville"
OUT_DIR.mkdir(parents=True, exist_ok=True)

GEOCODE_CACHE = OUT_DIR / "geocode_cache.json"
MATRIX_CACHE = OUT_DIR / "osrm_matrix.json"
VRP_OUT = OUT_DIR / "Louisville-n23.vrp"
SITES_CSV = OUT_DIR / "sites.csv"

UA = "cse620-cvrp-study/1.0 (CSE 620 student project; contact: via course)"

# (name, street address, zip, assumed households served per week)
# All locations are real Jefferson County, KY food-distribution sites.
SITES = [
    ("Dare to Care Food Bank (depot)", "5803 Fern Valley Road, Louisville, KY 40228", "40228", 0),
    ("St. Vincent de Paul Food Pantry", "415 E St Catherine St, Louisville, KY 40203", "40203", 55),
    ("Neighborhood House Food Pantry", "201 N 25th St, Louisville, KY 40212", "40212", 70),
    ("Sister Visitor Center", "2235 W Market St, Louisville, KY 40212", "40212", 45),
    ("Newburg Community Center", "4810 Exeter Ave, Louisville, KY 40218", "40218", 60),
    ("Southwest Community Ministries", "8504 Terry Rd, Louisville, KY 40258", "40258", 75),
    ("Shively Area Ministries", "4415 Dixie Hwy, Louisville, KY 40216", "40216", 40),
    ("South Louisville Community Ministries", "415 W Ashland Ave, Louisville, KY 40214", "40214", 50),
    ("Central Louisville Community Ministries", "821 S 4th St, Louisville, KY 40203", "40203", 65),
    ("Highlands Community Ministries", "1228 E Breckenridge St, Louisville, KY 40204", "40204", 35),
    ("United Crescent Hill Ministries", "150 State St, Louisville, KY 40206", "40206", 30),
    ("Eastern Area Community Ministries", "9104 Westport Rd, Louisville, KY 40242", "40242", 60),
    ("St. Matthews Area Ministries", "201 Biltmore Rd, Louisville, KY 40207", "40207", 45),
    ("Fern Creek/Highview United Ministries", "9300 Beulah Church Rd, Louisville, KY 40291", "40291", 40),
    ("Jeffersontown Area Ministries", "10617 Taylorsville Rd, Jeffersontown, KY 40299", "40299", 50),
    ("Fairdale Area Community Ministries", "10616 W Manslick Rd, Fairdale, KY 40118", "40118", 35),
    ("West Louisville Community Ministries", "3146 W Broadway, Louisville, KY 40211", "40211", 70),
    ("First Lutheran Church", "417 E Broadway, Louisville, KY 40202", "40202", 40),
    ("Bethlehem Baptist Special Ministries", "5708 Preston Hwy, Louisville, KY 40219", "40219", 55),
    ("St. John Paul II Mustard Seed Pantry", "3539 Goldsmith Ln, Louisville, KY 40220", "40220", 45),
    ("Father Jack Jones Food Pantry", "2914 S 3rd St, Louisville, KY 40208", "40208", 60),
    ("St. George's Community Center", "1205 S 26th St, Louisville, KY 40210", "40210", 50),
    ("Spiritlife Church of God", "6901 Outer Loop, Louisville, KY 40228", "40228", 35),
]

LB_PER_HOUSEHOLD = 30      # one emergency food box
CAPACITY_LB = 4000         # usable payload per route (assumed)

# rough bounding box of Jefferson County, KY (sanity check on geocoding)
LAT_MIN, LAT_MAX = 37.90, 38.55
LON_MIN, LON_MAX = -85.95, -85.25


def _http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def geocode(address: str) -> tuple[float, float]:
    """Return (lat, lon) for an address via Nominatim, with Photon fallback."""
    q = urllib.parse.quote(address)
    url = f"https://nominatim.openstreetmap.org/search?format=json&limit=1&q={q}"
    data = json.loads(_http_get(url))
    if data:
        return float(data[0]["lat"]), float(data[0]["lon"])
    # fallback: Photon (another OSM-based geocoder, no strict rate limit)
    url = f"https://photon.komoot.io/api/?limit=1&q={q}"
    data = json.loads(_http_get(url))
    if data.get("features"):
        lon, lat = data["features"][0]["geometry"]["coordinates"]
        return float(lat), float(lon)
    raise RuntimeError(f"geocoding failed for: {address}")


def load_geocodes() -> list[tuple[float, float]]:
    cache: dict[str, list[float]] = {}
    if GEOCODE_CACHE.exists():
        cache = json.loads(GEOCODE_CACHE.read_text())
    coords: list[tuple[float, float]] = []
    for i, (name, address, _zip, _hh) in enumerate(SITES):
        if address in cache:
            lat, lon = cache[address]
        else:
            print(f"geocoding [{i + 1}/{len(SITES)}] {name} ...", flush=True)
            lat, lon = geocode(address)
            cache[address] = [lat, lon]
            GEOCODE_CACHE.write_text(json.dumps(cache, indent=1))
            time.sleep(1.1)  # Nominatim usage policy: max 1 request/second
        if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
            raise RuntimeError(
                f"{name}: geocode ({lat:.5f}, {lon:.5f}) outside Jefferson County bbox"
            )
        coords.append((lat, lon))
    # no two sites may share exact coordinates
    if len(set(coords)) != len(coords):
        dupes = [c for c in set(coords) if coords.count(c) > 1]
        raise RuntimeError(f"duplicate geocodes: {dupes}")
    return coords


def load_matrix(coords: list[tuple[float, float]]) -> list[list[int]]:
    """Road distance matrix (integer metres, symmetric) via OSRM table API."""
    if MATRIX_CACHE.exists():
        m = json.loads(MATRIX_CACHE.read_text())
        if len(m) == len(coords):
            return m
    coord_str = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in coords)
    url = (
        "https://router.project-osrm.org/table/v1/driving/"
        f"{coord_str}?annotations=distance"
    )
    data = json.loads(_http_get(url, timeout=60))
    if data.get("code") != "Ok":
        raise RuntimeError(f"OSRM table failed: {data}")
    raw = data["distances"]
    n = len(coords)
    # symmetrise (one-way streets) and round to integer metres
    sym = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = (raw[i][j] + raw[j][i]) / 2.0
            sym[i][j] = sym[j][i] = int(round(d))
    MATRIX_CACHE.write_text(json.dumps(sym))
    return sym


def write_vrp(coords, matrix, demands) -> None:
    n = len(coords)
    lines = [
        "NAME : Louisville-n23",
        "COMMENT : Real Louisville-area food pantries (Dare to Care partner sites); "
        "road distances from OSRM (symmetrised, metres); demands are ASSUMED "
        "households x 30 lb",
        "TYPE : CVRP",
        f"DIMENSION : {n}",
        "EDGE_WEIGHT_TYPE : EXPLICIT",
        "EDGE_WEIGHT_FORMAT : LOWER_ROW",
        f"CAPACITY : {CAPACITY_LB}",
        "NODE_COORD_SECTION",
    ]
    # x = longitude, y = latitude (map convention)
    for i, (lat, lon) in enumerate(coords, start=1):
        lines.append(f"{i} {lon:.6f} {lat:.6f}")
    lines.append("EDGE_WEIGHT_SECTION")
    row: list[str] = []
    for i in range(1, n):
        for j in range(i):
            row.append(str(matrix[i][j]))
    # wrap the lower row into lines of 20 values
    for k in range(0, len(row), 20):
        lines.append(" ".join(row[k : k + 20]))
    lines.append("DEMAND_SECTION")
    for i, dem in enumerate(demands, start=1):
        lines.append(f"{i} {dem}")
    lines += ["DEPOT_SECTION", "1", "-1", "EOF", ""]
    VRP_OUT.write_text("\n".join(lines))


def write_sites_csv(coords, demands) -> None:
    rows = ["node,name,address,latitude,longitude,assumed_households,assumed_demand_lb"]
    for i, ((name, address, _zip, hh), (lat, lon)) in enumerate(zip(SITES, coords)):
        rows.append(f'{i + 1},"{name}","{address}",{lat:.6f},{lon:.6f},{hh},{demands[i]}')
    SITES_CSV.write_text("\n".join(rows) + "\n")


def main() -> None:
    print(f"building {len(SITES)} sites (1 depot + {len(SITES) - 1} customers)")
    coords = load_geocodes()
    print("all geocodes inside Jefferson County bbox")

    demands = [hh * LB_PER_HOUSEHOLD for _n, _a, _z, hh in SITES]
    assert demands[0] == 0, "depot demand must be 0"
    total = sum(demands)
    assert max(demands) <= CAPACITY_LB, "a single demand exceeds capacity"
    print(f"total demand {total} lb -> at least {-(-total // CAPACITY_LB)} routes "
          f"(capacity {CAPACITY_LB} lb)")

    matrix = load_matrix(coords)
    n = len(coords)
    assert all(matrix[i][i] == 0 for i in range(n)), "non-zero diagonal"
    assert all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n)), "asymmetric"
    assert all(matrix[i][j] > 0 for i in range(n) for j in range(n) if i != j), "zero edge"
    print(f"road matrix: {n}x{n}, "
          f"min edge {min(matrix[i][j] for i in range(n) for j in range(n) if i != j)} m, "
          f"max edge {max(max(r) for r in matrix)} m")

    write_vrp(coords, matrix, demands)
    write_sites_csv(coords, demands)
    print(f"wrote {VRP_OUT.relative_to(ROOT)} and {SITES_CSV.relative_to(ROOT)}")

    # verify the emitted file round-trips through the project parser
    sys.path.insert(0, str(ROOT))
    from src.cvrp import check_feasibility, load_vrp, solution_cost  # noqa: E402

    inst = load_vrp(VRP_OUT)
    assert inst.validate() == [], inst.validate()
    # trivial sanity solution: every customer on their own route
    solo = [[i] for i in inst.customers]
    assert check_feasibility(inst, solo) == []
    print(f"parser round-trip OK: {inst.name}, n={inst.n}, "
          f"capacity={inst.capacity}, trivial tour cost={solution_cost(inst, solo):,.0f} m")


if __name__ == "__main__":
    main()
