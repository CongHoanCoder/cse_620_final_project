"""Clarke-Wright savings algorithm (parallel variant) for the CVRP.

Reference: Clarke, G., Wright, J.W. (1964), "Scheduling of Vehicles from a
Central Depot to a Number of Delivery Points", Operations Research 12(4).

Parallel variant: savings s(i,j) = d(0,i) + d(0,j) - d(i,j) are sorted in
descending order and merged greedily; a merge is applied immediately if,
at that moment:
  * i and j belong to two different routes,
  * i is an endpoint (first/last customer) of its route,
  * j is an endpoint of its route,
  * the combined load does not exceed the vehicle capacity Q.

Complexity: O(n^2 log n) time (sorting the O(n^2) savings), O(n) memory.
"""
from __future__ import annotations

from .instance import CVRPInstance


def compute_savings(inst: CVRPInstance) -> list[tuple[float, int, int]]:
    """All savings s(i,j) for 0 < i < j < n, sorted descending.

    Ties are broken deterministically by (i, j) so runs are reproducible.
    """
    d = inst.dist
    savings: list[tuple[float, int, int]] = []
    for i in inst.customers:
        di0 = d[i][0]
        for j in range(i + 1, inst.n):
            s = di0 + d[0][j] - d[i][j]
            savings.append((s, i, j))
    savings.sort(key=lambda t: (-t[0], t[1], t[2]))
    return savings


def _merge(route_a: list[int], route_b: list[int], i: int, j: int) -> list[int]:
    """Join two routes so that customers i and j become adjacent.

    ``i`` must be an endpoint of ``route_a`` and ``j`` an endpoint of
    ``route_b``. Orientation is chosen so that i ends up immediately before j.
    """
    # orient route A so that i is its LAST element
    a = route_a if route_a[-1] == i else route_a[::-1]
    # orient route B so that j is its FIRST element
    b = route_b if route_b[0] == j else route_b[::-1]
    return a + b


def clarke_wright(inst: CVRPInstance) -> list[list[int]]:
    """Solve the CVRP with the parallel Clarke-Wright savings heuristic.

    Returns a feasible solution (list of routes).  The result is
    deterministic: identical input -> identical output.
    """
    # Each customer starts in its own route (depot-only route).
    route_of: dict[int, int] = {c: c for c in inst.customers}
    routes: dict[int, list[int]] = {c: [c] for c in inst.customers}
    load: dict[int, int] = {c: inst.demands[c] for c in inst.customers}

    for _s, i, j in compute_savings(inst):
        ri, rj = route_of[i], route_of[j]
        if ri == rj:
            continue                       # already in the same route
        route_a, route_b = routes[ri], routes[rj]
        # both customers must sit at a route end
        if route_a[-1] != i and route_a[0] != i:
            continue
        if route_b[-1] != j and route_b[0] != j:
            continue
        if load[ri] + load[rj] > inst.capacity:
            continue                       # capacity would be violated
        merged = _merge(route_a, route_b, i, j)
        # re-point every customer of route_b to route_ri
        for node in route_b:
            route_of[node] = ri
        routes[ri] = merged
        load[ri] += load[rj]
        del routes[rj], load[rj]

    # Deterministic ordering of routes for reproducibility.
    result = sorted(routes.values(), key=lambda r: (r[0], len(r)))
    return result
