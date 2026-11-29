"""Solution utilities: decoding a GA chromosome (customer permutation) into a
feasible set of routes, plus small helpers shared by all solvers.

A CVRP solution is represented everywhere as ``list[list[int]]``: an ordered
list of routes, each route being the ordered list of customer node ids
(the depot at both ends is implicit).
"""
from __future__ import annotations

from .instance import CVRPInstance, check_feasibility, solution_cost

__all__ = [
    "decode_permutation",
    "solution_cost",
    "check_feasibility",
    "is_feasible",
    "total_customers",
]


def decode_permutation(inst: CVRPInstance, permutation) -> list[list[int]]:
    """Greedy capacity-aware split of a customer order into routes (GA decoder).

    Walk the permutation left to right and keep appending customers to the
    current route; when adding the next customer would exceed the vehicle
    capacity Q, close the current route and start a new one.

    This is the classic *sequential* decoder for order-based CVRP
    representations; it guarantees feasibility as long as every individual
    demand is <= Q (checked when the instance is loaded).

    Parameters
    ----------
    inst : CVRPInstance
    permutation : sequence of customer node ids (each customer exactly once)

    Returns
    -------
    list[list[int]] - routes, each starting a new vehicle tour from the depot
    """
    capacity = inst.capacity
    demands = inst.demands
    routes: list[list[int]] = []
    current: list[int] = []
    load = 0
    for node in permutation:
        dem = demands[node]
        if current and load + dem > capacity:
            routes.append(current)
            current = [node]
            load = dem
        else:
            current.append(node)
            load += dem
    if current:
        routes.append(current)
    return routes


def is_feasible(inst: CVRPInstance, routes: list[list[int]]) -> bool:
    """True iff routes visit every customer exactly once within capacity."""
    return not check_feasibility(inst, routes)


def total_customers(routes: list[list[int]]) -> int:
    return sum(len(r) for r in routes)
