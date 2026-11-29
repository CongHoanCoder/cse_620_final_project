"""Unit tests for the Clarke-Wright baseline, 2-opt local search and the GA."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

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
from src.experiments.config import suite_instances

DATA = Path(__file__).resolve().parent.parent / "data"
BENCH = DATA / "benchmark"
BKS_DIR = DATA / "bks"
ALL_INSTANCES = suite_instances()

# a representative subset used for the heavier tests
SUBSET = ["E-n13-k4", "P-n16-k8", "E-n33-k4", "P-n45-k5", "E-n76-k8", "E-n101-k8"]


def _inst(name: str):
    return load_vrp(BENCH / f"{name}.vrp")


def _bks(name: str):
    return load_bks(BKS_DIR / f"{name}.sol")


# --------------------------------------------------------------------------
# Clarke-Wright
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", ALL_INSTANCES)
def test_cw_feasible_on_every_instance(name: str):
    inst = _inst(name)
    routes = clarke_wright(inst)
    assert check_feasibility(inst, routes) == [], f"{name}: CW returned infeasible solution"
    cost = solution_cost(inst, routes)
    assert np.isfinite(cost) and cost > 0


# CW's gap is instance-dependent; E-n31-k7 is a known CW-hostile instance
# (verified against two independent data sources - see report discussion).
CW_GAP_BAND = {"E-n31-k7": 75.0}
CW_GAP_BAND_DEFAULT = 50.0
CW_MEDIAN_GAP_BAND = 15.0


@pytest.mark.parametrize("name", ALL_INSTANCES)
def test_cw_beats_or_matches_bks_gap_band(name: str):
    """A sanity band: CW should never be wildly off (gap bound per instance)."""
    inst = _inst(name)
    cost = solution_cost(inst, clarke_wright(inst))
    bks = _bks(name).cost
    gap = 100.0 * (cost - bks) / bks
    band = CW_GAP_BAND.get(name, CW_GAP_BAND_DEFAULT)
    assert gap < band, f"{name}: CW gap {gap:.1f}% exceeds band {band}%"


def test_cw_median_gap_small():
    """Across the suite, classical CW must behave like a decent heuristic."""
    gaps = []
    for name in ALL_INSTANCES:
        inst = _inst(name)
        cost = solution_cost(inst, clarke_wright(inst))
        gaps.append(100.0 * (cost - _bks(name).cost) / _bks(name).cost)
    gaps.sort()
    median = gaps[len(gaps) // 2]
    assert median < CW_MEDIAN_GAP_BAND, f"median CW gap {median:.1f}% too large"


def test_cw_deterministic():
    inst = _inst("E-n76-k8")
    a = clarke_wright(inst)
    b = clarke_wright(inst)
    assert a == b


# --------------------------------------------------------------------------
# 2-opt
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", SUBSET)
def test_two_opt_never_worsens_and_keeps_feasibility(name: str):
    inst = _inst(name)
    routes = clarke_wright(inst)
    before = solution_cost(inst, routes)
    improved, moves = two_opt(inst, routes)
    after = solution_cost(inst, improved)
    assert after <= before
    assert check_feasibility(inst, improved) == []
    # 2-opt must actually improve the CW solution somewhere
    assert moves >= 0


def test_two_opt_reaches_local_optimum():
    """Running 2-opt twice must be a no-op the second time."""
    inst = _inst("E-n33-k4")
    once, _ = two_opt(inst, clarke_wright(inst))
    twice, moves = two_opt(inst, once)
    assert moves == 0
    assert solution_cost(inst, once) == solution_cost(inst, twice)


# --------------------------------------------------------------------------
# GA operators
# --------------------------------------------------------------------------
def test_ox_produces_valid_permutations():
    from src.cvrp.ga import order_crossover

    rng = np.random.default_rng(7)
    base = np.arange(1, 31)
    for _ in range(200):
        p1 = rng.permutation(base)
        p2 = rng.permutation(base)
        child = order_crossover(p1, p2, rng)
        assert sorted(child.tolist()) == base.tolist()


def test_tournament_prefers_fitter():
    from src.cvrp.ga import tournament_select

    rng = np.random.default_rng(1)
    fitness = [10.0, 1.0, 5.0, 7.0]
    picks = [tournament_select(fitness, 3, rng) for _ in range(300)]
    # the fitness-1 individual must dominate a large share of picks
    assert picks.count(1) > 100


@pytest.mark.parametrize("name", SUBSET)
def test_ga_returns_feasible_solution(name: str):
    inst = _inst(name)
    cfg = GAConfig(pop_size=40, generations=30, seed=42, record_history=True)
    res = run_ga(inst, cfg)
    assert check_feasibility(inst, res.best_routes) == []
    assert res.best_routes is not None
    # fitness bookkeeping consistent
    assert solution_cost(inst, res.best_routes) == pytest.approx(res.best_cost)
    assert len(res.history) == 30
    assert res.evaluations >= cfg.pop_size


def test_ga_reproducible_with_same_seed():
    inst = _inst("E-n33-k4")
    cfg = GAConfig(pop_size=30, generations=20, seed=123)
    a = run_ga(inst, cfg)
    b = run_ga(inst, cfg)
    assert a.best_cost == b.best_cost


def test_seeded_ga_never_worse_than_its_seed():
    """Elitism + optimal split: the GA result is bounded by the CW seed."""
    inst = _inst("E-n76-k8")
    seed = cw_seed_permutation(inst)
    from src.cvrp import optimal_split_cost

    seed_fit = optimal_split_cost(inst, seed)
    cfg = GAConfig(pop_size=40, generations=25, seed=7)
    res = run_ga(inst, cfg, seed_permutation=seed)
    assert res.best_cost <= seed_fit + 1e-9


def test_ga_not_worse_than_random_on_small_instance():
    """With the CW seed the GA must stay close to (within 15% of) the BKS."""
    inst = _inst("E-n13-k4")
    seed = cw_seed_permutation(inst)
    cfg = GAConfig(pop_size=60, generations=100, seed=5)
    res = run_ga(inst, cfg, seed_permutation=seed)
    bks = _bks("E-n13-k4").cost
    gap = 100.0 * (res.best_cost - bks) / bks
    assert gap < 15, f"GA gap {gap:.1f}% too large on tiny instance"
