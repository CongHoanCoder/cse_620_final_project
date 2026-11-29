"""Central experiment configuration: instance suite, exclusions, GA settings.

Everything that a reader needs to reproduce the experiments lives here.
"""
from __future__ import annotations

from pathlib import Path

from ..cvrp.instance import CVRPInstance, load_vrp

# --------------------------------------------------------------------------
# benchmark suite
# --------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
BENCH_DIR = DATA_DIR / "benchmark"
BKS_DIR = DATA_DIR / "bks"

# Instances deliberately kept OUT of the experimental suite.
INSTANCE_EXCLUSIONS: dict[str, str] = {
    "E-n30-k3": (
        "Published optimum 534 cannot be reproduced from the distributed data "
        "under any standard TSPLIB rounding (the stored BKS routes evaluate to "
        "537 with nint, 527 with floor, 538.96 with exact Euclidean). "
        "Historical data/value inconsistency in the benchmark collection."
    ),
    # Note: P-n22-k8 is RETAINED.  Our solvers use an unrestricted fleet and
    # legitimately beat the stored value (603, established with exactly the 8
    # vehicles in the instance name) - see README / report footnote.
}


def suite_instances() -> list[str]:
    """Sorted list of instance names in the experimental suite."""
    names = [p.stem for p in sorted(BENCH_DIR.glob("*.vrp"))]
    return [n for n in names if n not in INSTANCE_EXCLUSIONS]


def load_suite() -> list[CVRPInstance]:
    """Load every suite instance."""
    return [load_vrp(BENCH_DIR / f"{name}.vrp") for name in suite_instances()]


# --------------------------------------------------------------------------
# GA configurations
# --------------------------------------------------------------------------
# Headline CW-vs-GA comparison (10 seeds per instance).
GA_MAIN = dict(pop_size=100, mutation_rate=0.05, generations=300, elite_size=2, tournament_k=3)
GA_MAIN_SEEDS = list(range(10))

# Parameter sweep: pop x mutation x generations on a size-stratified subset,
# 5 seeds per configuration.
SWEEP_INSTANCES = ["E-n13-k4", "P-n23-k8", "E-n33-k4", "P-n45-k5", "E-n76-k8", "E-n101-k8"]
SWEEP_POP_SIZES = [50, 100, 200]
SWEEP_MUTATION_RATES = [0.01, 0.05, 0.10]
SWEEP_GENERATIONS = [100, 300, 500]
SWEEP_SEEDS = list(range(5))
