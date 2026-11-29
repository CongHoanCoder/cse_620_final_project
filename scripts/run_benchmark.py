#!/usr/bin/env python3
"""Headline experiment: Clarke-Wright + 2-opt  vs.  Genetic Algorithm.

Runs every instance of the benchmark suite (see src/experiments/config.py):
  * CW + 2-opt  - deterministic, one run per instance
  * GA          - GA_MAIN settings, GA_MAIN_SEEDS independent seeds

Outputs (CSV, one row per run):
  results/raw/benchmark_results.csv
  results/raw/ga_history.csv         (per-generation best/mean for convergence plots)

Usage (from the project root):
  python scripts/run_benchmark.py [--seeds 10]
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
    load_bks,
    load_vrp,
    run_ga,
    solution_cost,
)
from src.cvrp.local_search import two_opt
from src.experiments.config import BENCH_DIR, BKS_DIR, GA_MAIN, GA_MAIN_SEEDS, suite_instances

OUT_DIR = ROOT / "results" / "raw"

COLUMNS = [
    "instance", "n_customers", "method", "seed", "cost", "bks", "gap_pct",
    "runtime_s", "n_routes", "feasible", "cw_raw_cost",
    "pop_size", "mutation_rate", "generations",
]


def run_cw(inst, bks_cost: float) -> dict:
    t0 = time.perf_counter()
    routes_raw = clarke_wright(inst)
    cw_raw = solution_cost(inst, routes_raw)
    routes, _moves = two_opt(inst, routes_raw)
    runtime = time.perf_counter() - t0
    cost = solution_cost(inst, routes)
    return {
        "instance": inst.name,
        "n_customers": inst.n_customers,
        "method": "CW+2opt",
        "seed": None,
        "cost": cost,
        "bks": bks_cost,
        "gap_pct": 100.0 * (cost - bks_cost) / bks_cost,
        "runtime_s": runtime,
        "n_routes": len(routes),
        "feasible": not check_feasibility(inst, routes),
        "cw_raw_cost": cw_raw,
        "pop_size": None,
        "mutation_rate": None,
        "generations": None,
    }


def run_one_ga(inst, bks_cost: float, seed: int, seed_perm) -> tuple[dict, list[dict]]:
    cfg = GAConfig(seed=seed, **GA_MAIN)
    res = run_ga(inst, cfg, seed_permutation=seed_perm)
    row = {
        "instance": inst.name,
        "n_customers": inst.n_customers,
        "method": "GA",
        "seed": seed,
        "cost": res.best_cost,
        "bks": bks_cost,
        "gap_pct": 100.0 * (res.best_cost - bks_cost) / bks_cost,
        "runtime_s": res.runtime_s,
        "n_routes": len(res.best_routes),
        "feasible": not check_feasibility(inst, res.best_routes),
        "cw_raw_cost": None,
        "pop_size": cfg.pop_size,
        "mutation_rate": cfg.mutation_rate,
        "generations": cfg.generations,
    }
    history = [
        {
            "instance": inst.name,
            "seed": seed,
            "generation": h["generation"],
            "best": h["best"],
            "mean": h["mean"],
        }
        for h in res.history
    ]
    return row, history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=len(GA_MAIN_SEEDS),
                        help="number of GA seeds (default: all configured)")
    args = parser.parse_args()
    seeds = GA_MAIN_SEEDS[: args.seeds]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    names = suite_instances()
    rows: list[dict] = []
    histories: list[dict] = []

    print(f"suite: {len(names)} instances | GA seeds: {seeds}")
    for idx, name in enumerate(names, 1):
        inst = load_vrp(BENCH_DIR / f"{name}.vrp")
        bks = load_bks(BKS_DIR / f"{name}.sol").cost

        cw_row = run_cw(inst, bks)
        rows.append(cw_row)
        print(f"[{idx:>2}/{len(names)}] {name:14} CW+2opt={cw_row['cost']:>7.0f} "
              f"gap={cw_row['gap_pct']:6.2f}%  ({cw_row['runtime_s']:.3f}s)", flush=True)

        seed_perm = cw_seed_permutation(inst)  # shared across GA seeds
        for seed in seeds:
            row, hist = run_one_ga(inst, bks, seed, seed_perm)
            rows.append(row)
            histories.extend(hist)
        ga_best = min(r["cost"] for r in rows if r["instance"] == name and r["method"] == "GA")
        ga_gap = 100.0 * (ga_best - bks) / bks
        print(f"{'':>17}GA best={ga_best:>7.0f} gap={ga_gap:6.2f}%  "
              f"(over {len(seeds)} seeds)", flush=True)

    df = pd.DataFrame(rows, columns=COLUMNS)
    out = OUT_DIR / "benchmark_results.csv"
    df.to_csv(out, index=False)
    pd.DataFrame(histories).to_csv(OUT_DIR / "ga_history.csv", index=False)

    print(f"\nwrote {out.relative_to(ROOT)} ({len(df)} rows)")
    print(f"feasible runs: {df['feasible'].sum()}/{len(df)}")
    print("gap summary by method:")
    print(df.groupby("method")["gap_pct"].describe()[["count", "mean", "50%", "max"]])


if __name__ == "__main__":
    main()
