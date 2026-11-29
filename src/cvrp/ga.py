"""Genetic algorithm for the CVRP with an order-based (permutation) encoding.

Chromosome  : a permutation of the customer indices 1..n-1 (order-based
              encoding; the permutation implicitly defines which customers
              share a vehicle).
Decoder     : optimal split - the capacity-feasible segmentation of the
              permutation with the smallest total distance, computed by
              dynamic programming (see ``solution.optimal_split_cost``).
Fitness     : total travel distance returned by the decoder (minimised).
Initialisation
            : one heuristic-seeded individual (the customer order induced by
              the Clarke-Wright + 2-opt solution - see
              ``cw_seed_permutation``) plus random permutations for the rest
              of the population.
Selection   : tournament selection with tournament size ``tournament_k``.
Crossover   : Order Crossover (OX, Davis 1985): copy a random slice from
              parent 1, fill the remaining positions with parent 2's order.
Mutation    : swap mutation - with probability ``mutation_rate`` swap two
              uniformly chosen chromosome positions.
Replacement : generational; the ``elite_size`` best individuals survive
              unchanged (elitism), ``immigrant_rate`` of the population is
              replaced by fresh random permutations each generation
              (random immigrants, to counteract premature convergence), the
              remaining slots are filled by offspring.

Complexity per generation: O(pop_size * m * L) for decoding/fitness
(m = n-1 customers, L = capacity-feasible segment length) plus
O(pop_size * n) for the genetic operators.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import time

import numpy as np

from .instance import CVRPInstance, solution_cost
from .local_search import two_opt
from .clarke_wright import clarke_wright
from .solution import optimal_split, optimal_split_cost


@dataclass
class GAConfig:
    """All tunable GA parameters (kept in one place for reproducibility)."""

    pop_size: int = 200
    mutation_rate: float = 0.10
    generations: int = 500
    elite_size: int = 2
    tournament_k: int = 2
    immigrant_rate: float = 0.05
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
# initialisation helper
# --------------------------------------------------------------------------
def cw_seed_permutation(inst: CVRPInstance) -> np.ndarray:
    """Customer order induced by the classical CW + 2-opt solution.

    Concatenating the routes of the baseline solution gives a permutation
    whose *optimal* segmentation is never worse than the baseline itself
    (the baseline routes are one candidate segmentation of that order), so
    the seeded individual gives the GA a competitive starting point.
    """
    routes, _ = two_opt(inst, clarke_wright(inst))
    order = [customer for route in routes for customer in route]
    return np.asarray(order, dtype=np.int64)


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
    """Swap two randomly chosen positions of the chromosome (in place)."""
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
def run_ga(inst: CVRPInstance, cfg: GAConfig, seed_permutation: np.ndarray | None = None) -> GAResult:
    """Run the GA on ``inst`` and return the best solution found.

    Parameters
    ----------
    inst : CVRPInstance
    cfg : GAConfig
    seed_permutation : optional customer order injected as individual 0 of
        the initial population (e.g. from :func:`cw_seed_permutation`).
        Pass ``None`` for a purely random initialisation.
    """
    rng = np.random.default_rng(cfg.seed)
    customers = np.asarray(list(inst.customers), dtype=np.int64)

    # --- initialisation: random permutations (+ optional heuristic seed) --
    pop = [rng.permutation(customers) for _ in range(cfg.pop_size)]
    if seed_permutation is not None:
        pop[0] = np.asarray(seed_permutation, dtype=np.int64)
    fitness = [optimal_split_cost(inst, ind) for ind in pop]

    history: list[dict] = []
    evaluations = len(pop)
    best_idx = int(np.argmin(fitness))
    best_cost = fitness[best_idx]
    best_ind = pop[best_idx].copy()

    n_immigrants = int(cfg.immigrant_rate * cfg.pop_size)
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

        # --- survivor selection: elitism + offspring + random immigrants --
        order = sorted(range(cfg.pop_size), key=lambda i: fitness[i])
        elite_ids = order[: cfg.elite_size]
        new_pop = [pop[i].copy() for i in elite_ids]
        new_fitness = [fitness[i] for i in elite_ids]

        offspring_slots = cfg.pop_size - cfg.elite_size - n_immigrants
        while len(new_pop) - cfg.elite_size < offspring_slots:
            p1 = pop[tournament_select(fitness, cfg.tournament_k, rng)]
            p2 = pop[tournament_select(fitness, cfg.tournament_k, rng)]
            child = order_crossover(p1, p2, rng)
            if rng.random() < cfg.mutation_rate:
                child = swap_mutation(child, rng)
            new_pop.append(child)
            new_fitness.append(optimal_split_cost(inst, child))
            evaluations += 1

        # random immigrants: inject fresh diversity every generation
        for _ in range(n_immigrants):
            immigrant = rng.permutation(customers)
            new_pop.append(immigrant)
            new_fitness.append(optimal_split_cost(inst, immigrant))
            evaluations += 1

        pop, fitness = new_pop, new_fitness

        # --- track the all-time best (elitism carries it, but be safe) ---
        gen_idx = int(np.argmin(fitness))
        if fitness[gen_idx] < best_cost:
            best_cost = fitness[gen_idx]
            best_ind = pop[gen_idx].copy()

    runtime = time.perf_counter() - t0
    best_routes, split_cost = optimal_split(inst, best_ind)
    # defensive consistency check (split_cost must equal the tracked fitness)
    assert abs(split_cost - best_cost) < 1e-6, (split_cost, best_cost)
    return GAResult(
        best_cost=best_cost,
        best_routes=best_routes,
        generations_run=cfg.generations,
        evaluations=evaluations,
        runtime_s=runtime,
        history=history,
    )
