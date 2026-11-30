"""Aggregation of experiment results into report-ready tables.

All functions operate on the CSVs written by the run_*.py scripts and return
plain pandas DataFrames suitable for ``to_markdown()`` / plotting.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[2] / "results" / "raw"


def load_benchmark(path: Path | None = None) -> pd.DataFrame:
    """One row per run of the headline CW-vs-GA comparison."""
    return pd.read_csv(path or RAW / "benchmark_results.csv")


def load_sweep(path: Path | None = None) -> pd.DataFrame:
    """One row per GA run of the parameter sweep."""
    return pd.read_csv(path or RAW / "sweep_results.csv")


def load_history(path: Path | None = None) -> pd.DataFrame:
    """Per-generation best/mean fitness of every GA run."""
    return pd.read_csv(path or RAW / "ga_history.csv")


def per_instance_table(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Headline table: one row per instance, CW vs GA (best/mean/std of 10 seeds).

    Columns: n, BKS, CW cost & gap, GA best/mean/std & gaps, runtimes,
    feasibility rate.
    """
    df = load_benchmark() if df is None else df
    rows = []
    for name, g in df.groupby("instance", sort=False):
        cw = g[g["method"] == "CW+2opt"].iloc[0]
        ga = g[g["method"] == "GA"]
        bks = float(cw["bks"])
        ga_best = ga["cost"].min()
        rows.append({
            "instance": name,
            "n": int(cw["n_customers"]),
            "bks": bks,
            "cw_cost": cw["cost"],
            "cw_gap_pct": 100.0 * (cw["cost"] - bks) / bks,
            "cw_runtime_s": cw["runtime_s"],
            "ga_best": ga_best,
            "ga_mean": ga["cost"].mean(),
            "ga_std": ga["cost"].std(ddof=0),
            "ga_best_gap_pct": 100.0 * (ga_best - bks) / bks,
            "ga_mean_gap_pct": 100.0 * (ga["cost"].mean() - bks) / bks,
            "ga_runtime_s": ga["runtime_s"].mean(),
            "ga_feas_rate": ga["feasible"].mean(),
            "n_ga_seeds": len(ga),
        })
    return pd.DataFrame(rows)


def overall_summary(t: pd.DataFrame | None = None) -> pd.DataFrame:
    """Across-instance summary (one row per method): mean/median/max gap,
    mean runtime, feasibility rate."""
    t = per_instance_table() if t is None else t
    rows = []
    for method, gap_col, rt_col in [
        ("CW+2opt", "cw_gap_pct", "cw_runtime_s"),
        ("GA (best of 10)", "ga_best_gap_pct", "ga_runtime_s"),
        ("GA (mean of 10)", "ga_mean_gap_pct", "ga_runtime_s"),
    ]:
        rows.append({
            "method": method,
            "mean_gap_pct": t[gap_col].mean(),
            "median_gap_pct": t[gap_col].median(),
            "max_gap_pct": t[gap_col].max(),
            "min_gap_pct": t[gap_col].min(),
            "mean_runtime_s": t[rt_col].mean(),
        })
    return pd.DataFrame(rows)


def sweep_summary(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Mean gap (%) of every sweep configuration, aggregated over seeds+instances."""
    df = load_sweep() if df is None else df
    return (
        df.groupby(["pop_size", "mutation_rate", "generations"])["gap_pct"]
        .agg(["mean", "std", "count"])
        .round(2)
        .reset_index()
    )


def best_sweep_config(df: pd.DataFrame | None = None) -> pd.Series:
    """Configuration with the lowest mean gap over the whole sweep."""
    s = sweep_summary(df)
    return s.loc[s["mean"].idxmin()]


if __name__ == "__main__":  # pragma: no cover
    t = per_instance_table()
    print(t.round(2).to_string(index=False))
    print()
    print(overall_summary(t).round(2).to_string(index=False))
