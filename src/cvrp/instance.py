"""Parsing of CVRP benchmark instances (VRPLIB/TSP `.vrp` format) and their
best-known solutions (`.sol` format).

Supported instance flavours (all present in our benchmark suite):
  * ``EDGE_WEIGHT_TYPE : EUC_2D``            - 2-D coordinates; distances are
    the TSPLIB ``nint()`` rounded Euclidean values (must match the way the
    best-known solutions were evaluated).
  * ``EDGE_WEIGHT_TYPE : EXPLICIT`` with
    ``EDGE_WEIGHT_FORMAT: LOWER_ROW``        - pre-computed symmetric distance
    matrix given as the lower triangle, row by row without the diagonal.

Node convention: index ``0`` is the depot, customers are ``1 .. n-1``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


def nint(x: float) -> int:
    """TSPLIB rounding rule: round(x + 0.5) == floor(x + 0.5) for x >= 0."""
    return int(np.floor(x + 0.5))


@dataclass
class CVRPInstance:
    """A fully materialised CVRP instance.

    Attributes
    ----------
    name : str
        Instance name, e.g. ``E-n13-k4``.
    n : int
        Number of nodes including the depot (``DIMENSION`` in the file).
    capacity : int
        Vehicle capacity Q.
    demands : list[int]
        Demands of all n nodes; ``demands[0] == 0`` (depot).
    dist : list[list[float]]
        Symmetric n x n distance matrix (as plain Python lists for fast
        indexing inside the GA fitness loop).
    coords : list[tuple[float, float]] | None
        Node coordinates when the file provides them (EUC_2D), else None.
    edge_weight_type : str
        ``EUC_2D`` or ``EXPLICIT``.
    source_path : str
        File the instance was loaded from (for provenance in reports).
    """

    name: str
    n: int
    capacity: int
    demands: list[int]
    dist: list[list[float]]
    coords: list[tuple[float, float]] | None = None
    edge_weight_type: str = ""
    source_path: str = ""
    # numpy view of the distance matrix (created lazily, kept in sync by
    # construction) - convenient for vectorised post-processing / plotting.
    _dist_np: np.ndarray | None = field(default=None, repr=False, compare=False)

    @property
    def dist_np(self) -> np.ndarray:
        """Read-only numpy view of the distance matrix."""
        if self._dist_np is None:
            self._dist_np = np.asarray(self.dist, dtype=float)
        return self._dist_np

    @property
    def customers(self) -> range:
        """Range over customer node indices (excludes the depot)."""
        return range(1, self.n)

    @property
    def n_customers(self) -> int:
        return self.n - 1

    @property
    def max_demand(self) -> int:
        return max(self.demands)

    def validate(self) -> list[str]:
        """Structural sanity checks; returns a list of problems (empty = ok)."""
        problems = []
        if len(self.demands) != self.n:
            problems.append(f"demand vector has {len(self.demands)} entries, expected {self.n}")
        if self.demands[0] != 0:
            problems.append(f"depot demand is {self.demands[0]}, expected 0")
        if len(self.dist) != self.n or any(len(r) != self.n for r in self.dist):
            problems.append("distance matrix is not n x n")
        if self.max_demand > self.capacity:
            problems.append(
                f"max demand {self.max_demand} exceeds vehicle capacity {self.capacity}"
            )
        # symmetry check (sampled, cheap)
        for i in range(self.n):
            for j in range(i + 1, self.n):
                if abs(self.dist[i][j] - self.dist[j][i]) > 1e-9:
                    problems.append(f"distance matrix not symmetric at ({i},{j})")
                    break
        return problems


def load_vrp(path: str | Path) -> CVRPInstance:
    """Parse a VRPLIB-style ``.vrp`` file into a :class:`CVRPInstance`."""
    path = Path(path)
    lines = path.read_text().splitlines()

    meta: dict[str, str] = {}
    coords_raw: list[tuple[int, float, float]] = []
    weights: list[float] = []
    demands_raw: list[tuple[int, int]] = []
    section: str | None = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.endswith("SECTION"):
            section = line
            continue
        if line == "EOF":
            break
        if section is None:
            # header line such as "NAME : X-n101-k25" (colon optional)
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip().upper()] = value.strip()
            else:
                parts = line.split(None, 1)
                if len(parts) == 2:
                    meta[parts[0].upper()] = parts[1].strip()
            continue
        tokens = line.split()
        if section == "NODE_COORD_SECTION":
            coords_raw.append((int(tokens[0]), float(tokens[1]), float(tokens[2])))
        elif section == "EDGE_WEIGHT_SECTION":
            weights.extend(float(t) for t in tokens)
        elif section == "DEMAND_SECTION":
            demands_raw.append((int(tokens[0]), int(tokens[1])))
        elif section == "DEPOT_SECTION":
            pass  # depot is node 1 in every instance we use
        else:  # pragma: no cover - unknown section, ignore
            continue

    name = meta.get("NAME", path.stem)
    n = int(meta["DIMENSION"])
    capacity = int(meta["CAPACITY"])
    ewt = meta.get("EDGE_WEIGHT_TYPE", "")

    # --- demands (re-indexed so that index 0 = depot) ---------------------
    demands = [0] * n
    for idx, dem in demands_raw:
        demands[idx - 1] = dem
    if len(demands_raw) != n:
        raise ValueError(f"{path.name}: expected {n} demand entries, got {len(demands_raw)}")

    # --- distance matrix ---------------------------------------------------
    if ewt == "EUC_2D":
        coords_by_id = {i: (x, y) for i, x, y in coords_raw}
        coords = [coords_by_id[i] for i in range(1, n + 1)]
        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            xi, yi = coords[i]
            for j in range(i + 1, n):
                xj, yj = coords[j]
                d = nint(np.hypot(xi - xj, yi -yj))
                dist[i][j] = dist[j][i] = float(d)
        coords_out: list[tuple[float, float]] | None = coords
    elif ewt == "EXPLICIT":
        expected = n * (n - 1) // 2
        if len(weights) != expected:
            raise ValueError(
                f"{path.name}: LOWER_ROW needs {expected} values, got {len(weights)}"
            )
        dist = [[0.0] * n for _ in range(n)]
        pos = 0
        for i in range(1, n):          # row i holds (i,0) ... (i,i-1)
            for j in range(i):
                dist[i][j] = dist[j][i] = weights[pos]
                pos += 1
        # coordinates are optional for EXPLICIT matrices (our Louisville
        # instance carries lat/lon for plotting even though distances come
        # from the pre-computed road matrix)
        coords_out = None
        if coords_raw:
            coords_by_id = {i: (x, y) for i, x, y in coords_raw}
            coords_out = [coords_by_id[i] for i in range(1, n + 1)]
    else:
        raise ValueError(f"{path.name}: unsupported EDGE_WEIGHT_TYPE {ewt!r}")

    inst = CVRPInstance(
        name=name,
        n=n,
        capacity=capacity,
        demands=demands,
        dist=dist,
        coords=coords_out,
        edge_weight_type=ewt,
        source_path=str(path),
    )
    problems = inst.validate()
    if problems:
        raise ValueError(f"{path.name}: " + "; ".join(problems))
    return inst


@dataclass
class BKS:
    """Best-known solution loaded from a CVRPLIB ``.sol`` file."""

    cost: float
    routes: list[list[int]]  # node ids without the depot


def load_bks(path: str | Path) -> BKS:
    """Parse a ``.sol`` file: ``Route #k: i j k`` lines plus a ``Cost N`` line."""
    routes: list[list[int]] = []
    cost: float | None = None
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("route"):
            _, _, nodes = line.partition(":")
            routes.append([int(t) for t in nodes.split()])
        elif line.lower().startswith("cost"):
            _, _, value = line.partition(":")
            cost = float(value.strip() or line.split()[-1])
    if cost is None:
        raise ValueError(f"{path}: no 'Cost' line found")
    return BKS(cost=cost, routes=routes)


def solution_cost(inst: CVRPInstance, routes: list[list[int]]) -> float:
    """Total travel distance of a set of routes (depot start + depot end)."""
    d = inst.dist
    total = 0.0
    for route in routes:
        prev = 0
        for node in route:
            total += d[prev][node]
            prev = node
        total += d[prev][0]
    return total


def check_feasibility(inst: CVRPInstance, routes: list[list[int]]) -> list[str]:
    """Verify coverage (each customer exactly once) and capacity; returns problems."""
    problems: list[str] = []
    seen: list[int] = [node for route in routes for node in route]
    expected = set(inst.customers)
    if len(seen) != len(set(seen)):
        problems.append("duplicate customer visits")
    if set(seen) != expected:
        missing = expected - set(seen)
        extra = set(seen) - expected
        problems.append(f"coverage mismatch (missing={sorted(missing)[:5]}, extra={sorted(extra)[:5]})")
    for k, route in enumerate(routes, start=1):
        load = sum(inst.demands[node] for node in route)
        if load > inst.capacity:
            problems.append(f"route {k} load {load} > capacity {inst.capacity}")
    return problems
