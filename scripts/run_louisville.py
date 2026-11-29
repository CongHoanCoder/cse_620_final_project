#!/usr/bin/env python3
"""Run both solvers on the real-world Louisville instance.

Outputs:
  results/raw/louisville_results.csv   (one row per run)
  results/raw/louisville_routes.txt    (best routes of each method)

Usage (from the project root):
  python scripts/run_louisville.py [--seeds 10]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.cvrp import (
    GAConfig,
    check_feasibility,
    clarke_wright,
    cw_seed_permutation,
    load_vrp,
    run_ga,
    solution_cost,
)
from src.cvrp.local_search import two_opt
from src.experiments.config import GA_MAIN, GA_MAIN_SEEDS

INSTANCE = ROOT / "data" / "louisville" / "Louisville-n23.vrp"
OUT_DIR = ROOT / "results" / "raw"

COLUMNS = [
    "instance", "n_customers", "method", "seed", "cost_m", "runtime_s",
    "n_routes", "feasible", "pop_size", "mutation_rate", "generations",
]


def fmt_route(inst, route) -> str:
    names = pd.read_csv(ROOT / "data" / "louisville" / "sites.csv")
    lookup = dict(zip(names["node"], names["name"]))
    stops = " -> ".join(lookup[c] for c in route)
    load = sum(inst.demands[c] for c in route)
    return f"  {stops}  [load {load} lb]"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=len(GA_MAIN_SEEDS))
    args = parser.parse_args()
    seeds = GA_MAIN_SEEDS[: args.seeds]

    inst = load_vrp(INSTANCE)
    print(f"{inst.name}: {inst.n_customers} customers, capacity {inst.capacity} lb")

    rows: list[dict] = []
    route_lines: list[str] = []

    # --- baseline: CW + 2-opt ------------------------------------------
    t0 = time.perf_counter()
    routes_raw = clarke_wright(inst)
    cw_raw = solution_cost(inst, routes_raw)
    routes, _ = two_opt(inst, routes_raw)
    cw_time = time.perf_counter() - t0
    cw_cost = solution_cost(inst, routes)
    rows.append({
        "instance": inst.name, "n_customers": inst.n_customers,
        "method": "CW+2opt", "seed": None, "cost_m": cw_cost,
        "runtime_s": cw_time, "n_routes": len(routes),
        "feasible": not check_feasibility(inst, routes),
        "pop_size": None, "mutation_rate": None, "generations": None,
    })
    route_lines.append(f"CW+2opt: {cw_cost:,.0f} m, {len(routes)} routes, "
                       f"{cw_time:.3f} s  (raw CW {cw_raw:,.0f} m)")
    route_lines += [fmt_route(inst, r) for r in routes]
    print(f"CW+2opt      : {cw_cost:,.0f} m  {len(routes)} routes  {cw_time:.3f}s")

    # --- GA --------------------------------------------------------------
    seed_perm = cw_seed_permutation(inst)
    ga_routes = None
    ga_cost = float("inf")
    for seed in seeds:
        cfg = GAConfig(seed=seed, **GA_MAIN)
        res = run_ga(inst, cfg, seed_permutation=seed_perm)
        rows.append({
            "instance": inst.name, "n_customers": inst.n_customers,
            "method": "GA", "seed": seed, "cost_m": res.best_cost,
            "runtime_s": res.runtime_s, "n_routes": len(res.best_routes),
            "feasible": not check_feasibility(inst, res.best_routes),
            "pop_size": cfg.pop_size, "mutation_rate": cfg.mutation_rate,
            "generations": cfg.generations,
        })
        if res.best_cost < ga_cost:
            ga_cost, ga_routes = res.best_cost, res.best_routes
        print(f"  GA seed {seed:>2}: {res.best_cost:,.0f} m  "
              f"{len(res.best_routes)} routes  {res.runtime_s:.1f}s")

    assert ga_routes is not None
    ga_mean = sum(r["cost_m"] for r in rows if r["method"] == "GA") / len(seeds)
    ga_min = min(r["cost_m"] for r in rows if r["method"] == "GA")
    ga_std = pd.Series([r["cost_m"] for r in rows if r["method"] == "GA"]).std()
    print(f"GA best {ga_min:,.0f} m | mean {ga_mean:,.0f} | std {ga_std:,.0f} "
          f"| vs CW {100 * (ga_min - cw_cost) / cw_cost:+.1f}%")

    route_lines.append("")
    route_lines.append(f"GA (best of {len(seeds)} seeds): {ga_cost:,.0f} m, "
                       f"{len(ga_routes)} routes")
    route_lines += [fmt_route(inst, r) for r in ga_routes]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=COLUMNS)
    df.to_csv(OUT_DIR / "louisville_results.csv", index=False)
    (OUT_DIR / "louisville_routes.txt").write_text("\n".join(route_lines) + "\n")
    print(f"wrote {OUT_DIR.relative_to(ROOT)}/louisville_results.csv and louisville_routes.txt")


if __name__ == "__main__":
    main()
