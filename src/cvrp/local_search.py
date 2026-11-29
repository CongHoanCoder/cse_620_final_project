"""2-opt local search for CVRP solutions (intra-route segment reversal).

Move operator (neighbourhood): for a single route written as
``depot -> v0 -> v1 -> ... -> vm-1 -> depot``, pick two positions i < j and
reverse the segment ``vi .. vj``:

    ... -> a -> vi -> ... -> vj -> b ...   ==>   ... -> a -> vj -> ... -> vi -> b ...

Removing edges (a, vi) and (vj, b) and inserting (a, vj) and (vi, b) changes
the cost by the O(1) delta

    delta = d[a][vj] + d[vi][b] - d[a][vi] - d[vj][b]

with ``a`` the predecessor of vi (depot if i == 0) and ``b`` the successor of
vj (depot if j is the last position).  Because the move stays inside one
route, feasibility (capacity + coverage) is preserved automatically.

Search strategy: first-improvement; after every accepted move the scan of the
current route restarts (the route changed).  Repeat full sweeps over all
routes until a whole sweep finds no improving move -> 2-opt local optimum.

Complexity: one sweep costs O(sum_r len(r)^2) delta evaluations; the number
of sweeps is instance dependent (each move strictly decreases the cost, and
costs are integers in the benchmarks, so it terminates).
"""
from __future__ import annotations

from .instance import CVRPInstance, solution_cost


def two_opt_route(inst: CVRPInstance, route: list[int]) -> tuple[list[int], int]:
    """Bring one route to a 2-opt local optimum.

    Returns ``(new_route, n_improving_moves)``.  The input list is not
    mutated; a possibly reversed copy is returned.
    """
    d = inst.dist
    route = list(route)
    m = len(route)
    moves = 0
    improved = True
    while improved:
        improved = False
        for i in range(m - 1):
            vi = route[i]
            a = route[i - 1] if i > 0 else 0
            for j in range(i + 1, m):
                vj = route[j]
                b = route[j + 1] if j + 1 < m else 0
                delta = d[a][vj] + d[vi][b] - d[a][vi] - d[vj][b]
                if delta < 0:
                    route[i : j + 1] = route[i : j + 1][::-1]
                    moves += 1
                    improved = True
                    break   # route changed -> restart the i-scan
            if improved:
                break
    return route, moves


def two_opt(inst: CVRPInstance, routes: list[list[int]]) -> tuple[list[list[int]], int]:
    """Apply intra-route 2-opt to every route until a local optimum is reached.

    Returns ``(improved_routes, total_moves)``.  Solution cost never
    increases.
    """
    total_moves = 0
    new_routes: list[list[int]] = []
    for route in routes:
        new_route, moves = two_opt_route(inst, route)
        new_routes.append(new_route)
        total_moves += moves
    return new_routes, total_moves


def improve(inst: CVRPInstance, routes: list[list[int]]) -> tuple[list[list[int]], dict]:
    """Convenience wrapper: 2-opt improvement with a small stats dictionary."""
    before = solution_cost(inst, routes)
    new_routes, moves = two_opt(inst, routes)
    after = solution_cost(inst, new_routes)
    stats = {
        "cost_before": before,
        "cost_after": after,
        "moves": moves,
        "reduced_by": before - after,
    }
    return new_routes, stats
