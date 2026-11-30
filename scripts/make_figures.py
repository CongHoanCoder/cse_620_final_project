#!/usr/bin/env python3
"""Generate every figure used in the report and slides.

Inputs  : results/raw/{benchmark_results,ga_history,sweep_results,louisville_results}.csv
          data/louisville/sites.csv
Outputs : results/figures/fig_*.png   (and matching .pdf vectors)

Usage (from the project root):
  python scripts/make_figures.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.experiments.metrics import load_benchmark, load_history, load_sweep

FIG_DIR = ROOT / "results" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

BLUE = "#1f77b4"
ORANGE = "#ff7f0e"
GREEN = "#2ca02c"
GRAY = "#7f7f7f"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 220,
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "legend.fontsize": 9.5,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def save(fig, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(FIG_DIR / f"{name}.{ext}", bbox_inches="tight")
    plt.close(fig)
    print(f"wrote results/figures/{name}.png/.pdf")


# --------------------------------------------------------------------------
# 1. convergence curves of the GA
# --------------------------------------------------------------------------
def fig_convergence() -> None:
    hist = load_history()
    # small / medium / large + the hard outlier instance
    picks = ["E-n13-k4", "E-n76-k8", "P-n101-k4", "E-n31-k7"]
    from src.experiments.metrics import per_instance_table

    bench = per_instance_table()

    fig, axes = plt.subplots(1, 4, figsize=(13.5, 3.2), sharey=False)
    for ax, name in zip(axes, picks):
        g = hist[hist["instance"] == name]
        piv_best = g.pivot_table(index="generation", columns="seed", values="best")
        piv_mean = g.pivot_table(index="generation", columns="seed", values="mean")
        gens = piv_best.index.to_numpy()

        bmean = piv_best.mean(axis=1).to_numpy()
        bstd = piv_best.std(axis=1).to_numpy()
        mmean = piv_mean.mean(axis=1).to_numpy()

        ax.fill_between(gens, bmean - bstd, bmean + bstd, color=BLUE, alpha=0.18)
        ax.plot(gens, mmean, color=GRAY, lw=1.0, label="population mean")
        ax.plot(gens, bmean, color=BLUE, lw=1.6, label="best (mean of 10 seeds)")

        row = bench[bench["instance"] == name].iloc[0]
        bks, cw = row["bks"], row["cw_cost"]
        ax.axhline(bks, color=GREEN, ls=":", lw=1.4, label="best known")
        ax.axhline(cw, color=ORANGE, ls="--", lw=1.4, label="CW+2opt")
        n = int(row["n"])
        ax.set_title(f"{name}  (n={n})")
        ax.set_xlabel("generation")
    axes[0].set_ylabel("total distance")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 1.10))
    fig.tight_layout()
    save(fig, "fig_convergence")


# --------------------------------------------------------------------------
# 2. optimality gap vs instance size
# --------------------------------------------------------------------------
def fig_gap_vs_n() -> None:
    from src.experiments.metrics import per_instance_table

    t = per_instance_table().sort_values("n")
    fig, ax = plt.subplots(figsize=(7.2, 4.2))

    # GA seed spread shown as a vertical bar per instance
    ga = load_benchmark()
    ga = ga[ga["method"] == "GA"]
    spread = ga.groupby("instance")["gap_pct"].agg(["min", "max"])
    t2 = t.set_index("instance").join(spread)
    for _, r in t2.iterrows():
        ax.plot([r["n"], r["n"]], [r["min"], r["max"]], color=BLUE, lw=2.2,
                alpha=0.35, solid_capstyle="round", zorder=3)
    ax.scatter(t2["n"], t2["cw_gap_pct"], marker="o", color=ORANGE, s=48,
               label="CW + 2-opt", zorder=5)
    ax.scatter(t2["n"], t2["ga_best_gap_pct"], marker="s", color=BLUE, s=48,
               label="GA (best of 10 seeds)", zorder=6)

    # annotate the two interesting outliers
    for name, dx, dy in [("E-n31-k7", 4, -14), ("P-n22-k8", 4, 4)]:
        r = t[t["instance"] == name].iloc[0]
        ax.annotate(name, (r["n"], r["cw_gap_pct"]), xytext=(r["n"] + dx, r["cw_gap_pct"] + dy),
                    fontsize=8.5, color=GRAY)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlabel("number of customers  $n$")
    ax.set_ylabel("optimality gap vs best known (%)")
    ax.set_title("Solution quality against instance size (22 instances)")
    ax.legend(loc="upper left", frameon=True, framealpha=0.9)
    save(fig, "fig_gap_vs_n")


# --------------------------------------------------------------------------
# 3. runtime vs instance size (log-log)
# --------------------------------------------------------------------------
def fig_runtime() -> None:
    from src.experiments.metrics import per_instance_table

    t = per_instance_table()
    fig, ax = plt.subplots(figsize=(6.6, 4.2))

    ns = t["n"].to_numpy()
    cw_s = t["cw_runtime_s"].to_numpy()
    ga_s = t["ga_runtime_s"].to_numpy()

    # power-law fits  t = c * n^p  (log-log least squares)
    p_cw, c_cw = np.polyfit(np.log(ns), np.log(cw_s), 1)
    p_ga, c_ga = np.polyfit(np.log(ns), np.log(ga_s), 1)
    xline = np.linspace(ns.min(), ns.max(), 50)
    ax.plot(xline, np.exp(c_cw) * xline ** p_cw, color=ORANGE, lw=1.2, alpha=0.75)
    ax.plot(xline, np.exp(c_ga) * xline ** p_ga, color=BLUE, lw=1.2, alpha=0.75)

    ax.scatter(ns, cw_s, marker="o", color=ORANGE, s=45,
               label="CW + 2-opt", zorder=3)
    ax.scatter(ns, ga_s, marker="s", color=BLUE, s=45,
               label="GA (mean over 10 seeds)", zorder=3)

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("number of customers  $n$")
    ax.set_ylabel("runtime (s)")
    ax.set_title("Runtime scaling (log-log)")
    handles, labels = ax.get_legend_handles_labels()
    handles += [
        plt.Line2D([], [], color=ORANGE, lw=1.2,
                   label=fr"fit $t \propto n^{{{p_cw:.2f}}}$"),
        plt.Line2D([], [], color=BLUE, lw=1.2,
                   label=fr"fit $t \propto n^{{{p_ga:.2f}}}$"),
    ]
    labels += ["CW fit", "GA fit"]
    ax.legend(handles, labels, loc="upper left", frameon=True, framealpha=0.9)
    save(fig, "fig_runtime")


# --------------------------------------------------------------------------
# 4. parameter sweep sensitivity
# --------------------------------------------------------------------------
def fig_sensitivity() -> None:
    sw = load_sweep()
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 3.6), sharey=True)

    for ax, col, title, labels in [
        (axes[0], "pop_size", "Population size", [50, 100, 200]),
        (axes[1], "mutation_rate", "Mutation rate", [0.01, 0.05, 0.10]),
        (axes[2], "generations", "Generations", [100, 300, 500]),
    ]:
        data = [sw[sw[col] == v]["gap_pct"].to_numpy() for v in labels]
        bp = ax.boxplot(data, tick_labels=[str(v) for v in labels], showfliers=False,
                        patch_artist=True, widths=0.6,
                        medianprops=dict(color="k", lw=1.3))
        for patch in bp["boxes"]:
            patch.set_facecolor(BLUE)
            patch.set_alpha(0.45)
        means = [d.mean() for d in data]
        ax.scatter(range(1, len(labels) + 1), means, marker="D", color=ORANGE, s=28,
                   zorder=3, label="mean")
        ax.set_title(title)
        ax.set_xlabel(col.replace("_", " "))
    axes[0].set_ylabel("optimality gap vs best known (%)")
    axes[2].legend(loc="upper right", frameon=True, framealpha=0.9)
    fig.suptitle("GA parameter sweep (27 configurations x 5 seeds x 6 instances)",
                 y=1.04, fontsize=12)
    fig.tight_layout()
    save(fig, "fig_sensitivity")


# --------------------------------------------------------------------------
# 5. Louisville route map
# --------------------------------------------------------------------------
def fig_louisville() -> None:
    from src.cvrp import clarke_wright, cw_seed_permutation, load_vrp, run_ga, solution_cost
    from src.cvrp import GAConfig
    from src.cvrp.local_search import two_opt
    from src.experiments.config import GA_MAIN

    inst = load_vrp(ROOT / "data" / "louisville" / "Louisville-n23.vrp")
    sites = pd.read_csv(ROOT / "data" / "louisville" / "sites.csv")
    lon = sites["longitude"].to_numpy()
    lat = sites["latitude"].to_numpy()

    cw_routes, _ = two_opt(inst, clarke_wright(inst))
    # best GA run over the same 10 seeds as the benchmark experiments
    ga_cost, ga_routes = float("inf"), None
    for seed in range(10):
        res = run_ga(inst, GAConfig(seed=seed, **GA_MAIN),
                     seed_permutation=cw_seed_permutation(inst))
        if res.best_cost < ga_cost:
            ga_cost, ga_routes = res.best_cost, res.best_routes
    assert ga_routes is not None

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.0))
    for ax, routes, title, cost in [
        (axes[0], cw_routes, "CW + 2-opt  (baseline)", solution_cost(inst, cw_routes)),
        (axes[1], ga_routes, "Genetic algorithm  (best of 10 seeds)", ga_cost),
    ]:
        cmap = plt.get_cmap("tab20")
        for k, route in enumerate(routes):
            xs = np.concatenate(([lon[0]], lon[route], [lon[0]]))
            ys = np.concatenate(([lat[0]], lat[route], [lat[0]]))
            ax.plot(xs, ys, lw=1.4, color=cmap(k % 20), alpha=0.85,
                    marker="o", ms=3.5, label=f"R{k + 1}")
        ax.scatter(lon[0], lat[0], marker="*", s=280, color="crimson",
                   zorder=5, edgecolor="k", linewidth=0.6, label="depot")
        ax.scatter(lon[1:], lat[1:], s=26, color="k", zorder=4, alpha=0.55)
        ax.set_title(f"{title}\n{cost / 1000:.1f} km, {len(routes)} routes")
        ax.set_xlabel("longitude")
        ax.set_ylabel("latitude")
        ax.set_aspect(1 / np.cos(np.radians(38.2)))
        ax.grid(alpha=0.25)
    axes[1].legend(ncol=2, fontsize=7.5, frameon=True, framealpha=0.9,
                   loc="lower right")
    fig.suptitle("Louisville food-pantry delivery routes (road-distance solution; "
                 "straight lines connect real site coordinates)", y=1.02, fontsize=11.5)
    fig.tight_layout()
    save(fig, "fig_louisville")


# --------------------------------------------------------------------------
# 6. method flowchart (used in slides)
# --------------------------------------------------------------------------
def fig_flowchart() -> None:
    fig, ax = plt.subplots(figsize=(9.5, 5.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    def box(x, y, w, h, text, fc, fs=9.5):
        ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=fc,
                                   ec="k", lw=1.1, zorder=3, alpha=0.92))
        ax.text(x, y, text, ha="center", va="center", fontsize=fs, zorder=4)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", lw=1.3, color="k"))

    box(5, 6.1, 7.5, 0.6, "CVRP instance: n sites, road-distance matrix, capacity Q", "#dfe6ee")
    box(1.9, 4.9, 3.0, 0.85, "Method A (classical)\nClarke-Wright savings\n+ intra-route 2-opt", "#ffe6cc")
    box(8.1, 4.9, 3.0, 0.85, "Method B (metaheuristic)\nGenetic algorithm\nOX crossover + swap", "#d9f2d9")
    box(1.9, 3.4, 3.0, 0.7, "construction: O(n\u00b2)\ngreedy route merging", "#fff6e6")
    box(8.1, 3.5, 3.1, 0.9, "order chromosome \u2192 optimal\nsplit (DP) \u2192 fitness;\ntournament + elitism + immigrants", "#eaf7ea")
    box(5, 2.2, 6.8, 0.62, "feasible route set  \u2192  total distance", "#dfe6ee")
    box(5, 1.15, 8.2, 0.72, "evaluate: distance, gap vs best known, runtime,\nfeasibility rate, convergence \u2014 22 benchmark + 1 real instance", "#f3e6f7")

    for args in [(4.2, 5.85, 3.0, 5.35), (5.8, 5.85, 7.0, 5.35)]:
        ax.annotate("", xy=(args[2], args[3]), xytext=(args[0], args[1]),
                    arrowprops=dict(arrowstyle="-|>", lw=1.3, color="k"))
    arrow(1.9, 4.45, 1.9, 3.78)
    arrow(8.1, 4.45, 8.1, 4.0)
    arrow(1.9, 3.03, 3.4, 2.4)
    arrow(8.1, 3.03, 6.6, 2.4)
    arrow(5, 1.87, 5, 1.55)
    ax.text(2.6, 4.28, "", fontsize=8)
    fig.tight_layout()
    save(fig, "fig_flowchart")


def main() -> None:
    fig_convergence()
    fig_gap_vs_n()
    fig_runtime()
    fig_sensitivity()
    fig_louisville()
    fig_flowchart()
    print("all figures written to results/figures/")


if __name__ == "__main__":
    main()
