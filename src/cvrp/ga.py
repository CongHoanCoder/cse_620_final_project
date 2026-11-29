"""Genetic algorithm for the CVRP with an order-based (permutation) encoding.

Chromosome  : a permutation of the customer indices 1..n-1 (order-based
              encoding; the permutation implicitly defines which customers
              share a vehicle).
Decoder     : greedy capacity-aware split (see ``solution.decode_permutation``)
              -> every individual decodes to a feasible solution.
Fitness     : total travel distance of the decoded routes (minimised).
Selection   : tournament selection with tournament size ``tournament_k``.
Crossover   : Order Crossover (OX, Davis 1985): copy a random slice from
              parent 1, fill the remaining positions with parent 2's order.
Mutation    : swap mutation - with probability ``mutation_rate`` swap two
              uniformly chosen chromosome positions.
Replacement : generational; the ``elite_size`` best individuals survive
              unchanged (elitism), the rest are replaced by offspring.

Complexity per generation: O(pop_size * n) for decoding/fitness plus
O(pop_size * n) for the genetic operators.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .instance import CVRPInstance, solution_cost
from .solution import decode_permutation


@dataclass
class GAConfig:
    """All tunable GA parameters (kept in one place for reproducibility)."""

    pop_size: int = 100
    mutation_rate: float = 0.05
    generations: int = 300
    elite_size: int = 2
    tournament_k: int = 3
    seed: int = 0
    # optional per-generation bookkeeping for convergence plots
    record_history: bool = True


@dataclass
class GAResult:
    """Outcome of one GA run."""

    best_cost: float
    best_routes: list[list[int]]
    generations_run: int
    evaluations: int
    runtime_s: float
    history: list[dict] = field(default_factory=list)  # gen, best, mean


# --------------------------------------------------------------------------
# genetic operators
# --------------------------------------------------------------------------
def order_crossover(p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """OX (order crossover): keep a random slice of p1, complete with p2's order."""
    n = len(p1)
    a, b = sorted(rng.integers(0, n, size=2))
    child = np.full(n, -1, dtype=np.int64)
    child[a : b + 1] = p1[a : b + 1]
    taken = set(child[a : b + 1].tolist())
    filler = (x for x in p2 if x not in taken)
    for pos in range(n):
        if child[pos] == -1:
            child[pos] = next(filler)
    return child


def swap_mutation(ind: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """With the caller-decided probability, swap two random positions."""
    n = len(ind)
    i, j = rng.integers(0, n, size=2)
    ind[i], ind[j] = ind[j], ind[i]
    return ind


def tournament_select(
    fitness: list[float], k: int, rng: np.random.Generator
) -> int:
    """Index of the fittest of k randomly drawn competitors (minimisation)."""
    idx = rng.integers(0, len(fitness), size=k)
    best = idx[0]
    for candidate in idx[1:]:
        if fitness[candidate] < fitness[best]:
            best = candidate
    return int(best)


# --------------------------------------------------------------------------
# main loop
# --------------------------------------------------------------------------
def run_ga(inst: CVRPInstance, cfg: GAConfig) -> GAResult:
    """Run the GA on ``inst`` and return the best solution found."""
    import time

    rng = np.random.default_rng(cfg.seed)
    customers = np.asarray(list(inst.customers), dtype=np.int64)

    # --- initialisation: random permutations ----------------------------
    pop = [rng.permutation(customers) for _ in range(cfg.pop_size)]
    fitness = [solution_cost(inst, decode_permutation(inst, ind)) for ind in pop]

    history: list[dict] = []
    evaluations = len(pop)
    best_idx = int(np.argmin(fitness))
    best_cost = fitness[best_idx]
    best_ind = pop[best_idx].copy()

    t0 = time.perf_counter()
    for gen in range(1, cfg.generations + 1):
        if cfg.record_history:
            history.append(
                {
                    "generation": gen,
                    "best": min(fitness),
                    "mean": float(np.mean(fitness)),
                }
            )

        # --- survivor selection: elitism -------------------------------
        order = sorted(range(cfg.pop_size), key=lambda i: fitness[i])
        elite_ids = order[: cfg.elite_size]
        new_pop = [pop[i].copy() for i in elite_ids]
        new_fitness = [fitness[i] for i in elite_ids]

        # --- create offspring until the population is full -------------
        while len(new_pop) < cfg.pop_size:
            p1 = pop[tournament_select(fitness, cfg.tournament_k, rng)]
            p2 = pop[tournament_select(fitness, cfg.tournament_k, rng)]
            child = order_crossover(p1, p2, rng)
            if rng.random() < cfg.mutation_rate:
                child = swap_mutation(child, rng)
            new_pop.append(child)
            new_fitness.append(
                solution_cost(inst, decode_permutation(inst, child))
            )
            evaluations += 1

        pop, fitness = new_pop, new_fitness

        # --- track the all-time best (elitism already carries it, but be safe)
        gen_idx = int(np.argmin(fitness))
        if fitness[gen_idx] < best_cost:
            best_cost = fitness[gen_idx]
            best_ind = pop[gen_idx].copy()

    runtime = time.perf_counter() - t0
    best_routes = decode_permutation(inst, best_ind)
    return GAResult(
        best_cost=best_cost,
        best_routes=best_routes,
        generations_run=cfg.generations,
        evaluations=evaluations,
        runtime_s=runtime,
        history=history,
    )
