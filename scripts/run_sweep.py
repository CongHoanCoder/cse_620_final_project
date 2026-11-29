#!/usr/bin/env python3
"""GA parameter sweep: population size x mutation rate x generations.

Runs the full factorial grid defined in src/experiments/config.py on a
size-stratified subset of instances with several seeds per configuration.

Output: results/raw/sweep_results.csv (one row per GA run)

Usage (from the project root):
  python scripts/run_sweep.py [--quick]
      --quick   smaller grid (pop 100 only, 2 seeds) for smoke testing
"""
from __future__ import annotations

import argparse
import itertools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.cvrp import (
    GAConfig,
    check_feasibility,
    cw_seed_permutation,
    load_bks,
    load_vrp,
    run_ga,
)
from src.experiments.config import (
    BENCH_DIR,
    BKS_DIR,
    SWEEP_GENERATIONS,
    SWEEP_INSTANCES,
    SWEEP_MUTATION_RATES,
    SWEEP_POP_SIZES,
    SWEEP_SEEDS,
)

OUT = ROOT / "results" / "raw" / "sweep_results.csv"

COLUMNS = [
    "instance", "n_customers", "seed", "pop_size", "mutation_rate",
    "generations", "cost", "bks", "gap_pct", "runtime_s", "feasible",
    "evaluations",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true",
                        help="reduced grid for smoke testing")
    args = parser.parse_args()

    pops = [100] if args.quick else SWEEP_POP_SIZES
    muts = SWEEP_MUTATION_RATES
    gens = [100] if args.quick else SWEEP_GENERATIONS
    seeds = SWEEP_SEEDS[:2] if args.quick else SWEEP_SEEDS

    grid = list(itertools.product(pops, muts, gens))
    total = len(grid) * len(seeds) * len(SWEEP_INSTANCES)
    print(f"instances={len(SWEEP_INSTANCES)} configs={len(grid)} "
          f"seeds={len(seeds)} total runs={total}")

    rows: list[dict] = []
    done = 0
    t_start = time.perf_counter()
    for name in SWEEP_INSTANCES:
        inst = load_vrp(BENCH_DIR / f"{name}.vrp")
        bks = load_bks(BKS_DIR / f"{name}.sol").cost
        seed_perm = cw_seed_permutation(inst)  # shared across configurations
        for pop, mut, gen in grid:
            for seed in seeds:
                cfg = GAConfig(pop_size=pop, mutation_rate=mut, generations=gen,
                               seed=seed, record_history=False)
                res = run_ga(inst, cfg, seed_permutation=seed_perm)
                rows.append({
                    "instance": name,
                    "n_customers": inst.n_customers,
                    "seed": seed,
                    "pop_size": pop,
                    "mutation_rate": mut,
                    "generations": gen,
                    "cost": res.best_cost,
                    "bks": bks,
                    "gap_pct": 100.0 * (res.best_cost - bks) / bks,
                    "runtime_s": res.runtime_s,
                    "feasible": not check_feasibility(inst, res.best_routes),
                    "evaluations": res.evaluations,
                })
                done += 1
                if done % 50 == 0:
                    el = time.perf_counter() - t_start
                    eta = el / done * (total - done)
                    print(f"  {done}/{total} runs | elapsed {el/60:.1f} min "
                          f"| ETA {eta/60:.1f} min", flush=True)

    df = pd.DataFrame(rows, columns=COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    el = time.perf_counter() - t_start
    print(f"\nwrote {OUT.relative_to(ROOT)} ({len(df)} rows) in {el/60:.1f} min")
    print(f"feasible: {df['feasible'].sum()}/{len(df)}")
    print("mean gap by pop/mutation:")
    print(df.groupby(["pop_size", "mutation_rate"])["gap_pct"].mean().round(2))


if __name__ == "__main__":
    main()
