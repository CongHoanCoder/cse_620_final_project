"""Unit tests for instance parsing, feasibility checking and BKS validation.

Run with:  python -m pytest tests/ -v
"""
from __future__ import annotations

from pathlib import Path

import pytest

from src.cvrp import (
    check_feasibility,
    decode_permutation,
    load_bks,
    load_vrp,
    solution_cost,
)
from src.experiments.config import INSTANCE_EXCLUSIONS, suite_instances

DATA = Path(__file__).resolve().parent.parent / "data"
BENCH = DATA / "benchmark"
BKS_DIR = DATA / "bks"

ALL_INSTANCES = sorted(p.stem for p in BENCH.glob("*.vrp"))
# instances with a valid BKS (excludes the documented data inconsistency)
SUITE = suite_instances()


def _inst(name: str):
    return load_vrp(BENCH / f"{name}.vrp")


# --------------------------------------------------------------------------
# parsing
# --------------------------------------------------------------------------
def test_benchmark_files_present():
    assert len(ALL_INSTANCES) >= 22, f"expected 22+ instances, found {len(ALL_INSTANCES)}"


@pytest.mark.parametrize("name", ALL_INSTANCES)
def test_instance_validates(name: str):
    inst = _inst(name)
    assert inst.validate() == []
    assert inst.demands[0] == 0
    assert inst.n == int(name.split("-")[1][1:])


@pytest.mark.parametrize("name", SUITE)
def test_bks_routes_are_feasible_and_match_cost(name: str):
    """Recomputing the cost of the BKS routes must reproduce the stored cost."""
    inst = _inst(name)
    bks = load_bks(BKS_DIR / f"{name}.sol")
    assert check_feasibility(inst, bks.routes) == []
    recomputed = solution_cost(inst, bks.routes)
    assert recomputed == pytest.approx(bks.cost, abs=1e-6), (
        f"{name}: BKS routes cost {recomputed} but .sol says {bks.cost}"
    )


def test_excluded_instance_documented():
    """Every exclusion must carry a written justification (report appendix)."""
    assert INSTANCE_EXCLUSIONS, "exclusion policy must not be empty"
    for name, reason in INSTANCE_EXCLUSIONS.items():
        assert (BENCH / f"{name}.vrp").exists(), f"{name} excluded but file missing"
        assert len(reason) > 40, f"{name}: exclusion reason too short"
    assert "E-n30-k3" in INSTANCE_EXCLUSIONS


def test_e_n13_known_optimum():
    """E-n13-k4 has published optimum 247 - anchors our distance convention."""
    inst = _inst("E-n13-k4")
    bks = load_bks(BKS_DIR / "E-n13-k4.sol")
    assert bks.cost == 247
    assert solution_cost(inst, bks.routes) == 247


def test_p_n16_euc_2d_rounding():
    """P-set uses EUC_2D with TSPLIB nint rounding; optimum is 450."""
    inst = _inst("P-n16-k8")
    bks = load_bks(BKS_DIR / "P-n16-k8.sol")
    assert inst.edge_weight_type == "EUC_2D"
    assert bks.cost == 450
    assert solution_cost(inst, bks.routes) == 450


# --------------------------------------------------------------------------
# feasibility checker
# --------------------------------------------------------------------------
def test_checker_flags_capacity_violation():
    inst = _inst("E-n13-k4")
    bks = load_bks(BKS_DIR / "E-n13-k4.sol")
    # stuff every customer into one route -> must exceed capacity
    everything = [list(inst.customers)]
    assert any("load" in p for p in check_feasibility(inst, everything))


def test_checker_flags_missing_customer():
    inst = _inst("E-n13-k4")
    assert any("coverage" in p for p in check_feasibility(inst, [[1, 2, 3]]))


def test_checker_flags_duplicate():
    inst = _inst("E-n13-k4")
    bad = [list(inst.customers[:-1]) + [1]]  # customer 1 twice, last missing
    assert any("duplicate" in p for p in check_feasibility(inst, bad))


# --------------------------------------------------------------------------
# decoder
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", ALL_INSTANCES)
def test_decoder_always_feasible(name: str):
    inst = _inst(name)
    import numpy as np

    rng = np.random.default_rng(0)
    perm = rng.permutation(list(inst.customers))
    routes = decode_permutation(inst, perm)
    assert check_feasibility(inst, routes) == []
