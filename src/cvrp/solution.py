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
    "optimal_split",
    "optimal_split_cost",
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


# --------------------------------------------------------------------------
# optimal split (Gendreau, Potvin & Brumazy, 2000)
# --------------------------------------------------------------------------
def optimal_split_cost(inst: CVRPInstance, permutation) -> float:
    """Minimum total distance over ALL capacity-feasible segmentations.

    Given a customer order, the greedy decoder makes irrevocable "start a new
    route here" decisions.  The optimal split instead solves, by dynamic
    programming, the problem

        min  sum_k  cost(route_k)
        s.t. each route_k is a CONSECUTIVE block of the permutation
             and sum of demands in route_k <= Q

    Recurrence (positions 1..m over the permutation):

        DP[0] = 0
        DP[j] = min over feasible starts i < j of  DP[i] + segcost(i, j)

    where ``segcost(i, j)`` is the depot-to-depot cost of serving permutation
    positions i..j-1 as one route, and ``i`` is feasible iff the cumulative
    demand of positions i..j-1 does not exceed Q.  Segment costs are extended
    incrementally (one edge at a time), so the total work is
    O(m * L) where L is the largest capacity-feasible segment length.

    Because every set of routes induced by the greedy decoder is also a
    candidate segmentation, ``optimal_split_cost <= greedy cost`` always.

    Returns the optimal total distance (use :func:`optimal_split` to also
    recover the routes).
    """
    d = inst.dist
    dem = inst.demands
    Q = inst.capacity
    m = len(permutation)
    if m == 0:
        return 0.0

    # prefix sums of demand -> O(1) segment load queries
    prefix = [0] * (m + 1)
    for t in range(m):
        prefix[t + 1] = prefix[t] + dem[permutation[t]]

    INF = float("inf")
    dp = [0.0] + [INF] * m
    lo = 0  # two-pointer: smallest index with prefix[lo] >= prefix[j] - Q
    for j in range(1, m + 1):
        target = prefix[j] - Q
        while lo < j and prefix[lo] < target:
            lo += 1
        # try every feasible start i in [lo, j-1], extending the segment
        # leftwards one customer at a time
        best = INF
        internal = 0.0  # sum of edges strictly inside the segment
        i = j - 1
        seg = d[0][permutation[i]] + d[permutation[i]][0]
        if dp[i] + seg < best:
            best = dp[i] + seg
        while i > lo:
            i -= 1
            internal += d[permutation[i]][permutation[i + 1]]
            seg = d[0][permutation[i]] + internal + d[permutation[j - 1]][0]
            if dp[i] + seg < best:
                best = dp[i] + seg
        dp[j] = best
    return dp[m]


def optimal_split(inst: CVRPInstance, permutation) -> tuple[list[list[int]], float]:
    """Optimal segmentation; returns ``(routes, total_cost)``.

    Same DP as :func:`optimal_split_cost` but keeps the back-pointers so the
    actual routes can be reconstructed (used for the final solution only).
    """
    d = inst.dist
    dem = inst.demands
    Q = inst.capacity
    m = len(permutation)
    if m == 0:
        return [], 0.0

    prefix = [0] * (m + 1)
    for t in range(m):
        prefix[t + 1] = prefix[t] + dem[permutation[t]]

    INF = float("inf")
    dp = [0.0] + [INF] * m
    choice = [0] * (m + 1)
    lo = 0
    for j in range(1, m + 1):
        target = prefix[j] - Q
        while lo < j and prefix[lo] < target:
            lo += 1
        best = INF
        best_i = lo
        internal = 0.0
        i = j - 1
        seg = d[0][permutation[i]] + d[permutation[i]][0]
        if dp[i] + seg < best:
            best, best_i = dp[i] + seg, i
        while i > lo:
            i -= 1
            internal += d[permutation[i]][permutation[i + 1]]
            seg = d[0][permutation[i]] + internal + d[permutation[j - 1]][0]
            if dp[i] + seg < best:
                best, best_i = dp[i] + seg, i
        dp[j] = best
        choice[j] = best_i

    routes: list[list[int]] = []
    j = m
    while j > 0:
        i = choice[j]
        routes.append(list(permutation[i:j]))
        j = i
    routes.reverse()
    return routes, dp[m]


def is_feasible(inst: CVRPInstance, routes: list[list[int]]) -> bool:
    """True iff routes visit every customer exactly once within capacity."""
    return not check_feasibility(inst, routes)


def total_customers(routes: list[list[int]]) -> int:
    return sum(len(r) for r in routes)
