"""Unit tests for the optimal-split decoder (Gendreau-style DP).

Run with:  python -m pytest tests/ -v
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from src.cvrp import (
    check_feasibility,
    clarke_wright,
    cw_seed_permutation,
    load_vrp,
    optimal_split,
    optimal_split_cost,
    solution_cost,
)
from src.cvrp.local_search import two_opt
from src.cvrp.solution import decode_permutation
from src.experiments.config import suite_instances

DATA = Path(__file__).resolve().parent.parent / "data"
BENCH = DATA / "benchmark"

SUBSET = ["E-n13-k4", "P-n16-k8", "E-n33-k4", "P-n45-k5", "E-n76-k8", "E-n101-k8"]


def _inst(name: str):
    return load_vrp(BENCH / f"{name}.vrp")


@pytest.mark.parametrize("name", SUBSET)
def test_optimal_split_never_worse_than_greedy(name: str):
    """The DP segmentation dominates the greedy decoder on random orders."""
    inst = _inst(name)
    rng = np.random.default_rng(0)
    for _ in range(25):
        perm = rng.permutation(list(inst.customers))
        opt = optimal_split_cost(inst, perm)
        greedy = solution_cost(inst, decode_permutation(inst, perm))
        assert opt <= greedy + 1e-9


@pytest.mark.parametrize("name", SUBSET)
def test_optimal_split_routes_feasible_and_consistent(name: str):
    inst = _inst(name)
    rng = np.random.default_rng(1)
    for _ in range(10):
        perm = rng.permutation(list(inst.customers))
        routes, cost = optimal_split(inst, perm)
        assert check_feasibility(inst, routes) == []
        assert solution_cost(inst, routes) == pytest.approx(cost, abs=1e-6)
        # reconstruction must cover exactly the permutation, order-preserving
        assert [c for r in routes for c in r] == list(perm)


@pytest.mark.parametrize("name", SUBSET)
def test_cw_seed_decodes_to_at_least_baseline_quality(name: str):
    """Seeding with the CW+2opt order must never be worse than CW+2opt itself.

    The baseline routes are one candidate segmentation of their own
    concatenation, so the optimal split of the seed is <= CW+2opt cost.
    """
    inst = _inst(name)
    cw_routes, _ = two_opt(inst, clarke_wright(inst))
    cw_cost = solution_cost(inst, cw_routes)
    seed = cw_seed_permutation(inst)
    routes, split_cost = optimal_split(inst, seed)
    assert check_feasibility(inst, routes) == []
    assert split_cost <= cw_cost + 1e-9, (
        f"{name}: seed decodes to {split_cost} > CW+2opt {cw_cost}"
    )


def test_empty_permutation():
    inst = _inst("E-n13-k4")
    assert optimal_split_cost(inst, []) == 0.0
    assert optimal_split(inst, []) == ([], 0.0)
