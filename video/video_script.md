# 5-Minute Video Script — CSE 620 Final Project

**Title:** Solving the Capacitated Vehicle Routing Problem for Food-Bank Last-Mile
Deliveries: Clarke-Wright + 2-opt vs. a Genetic Algorithm
**Team:** Cong Hoan Nguyen (c0nguy10@louisville.edu), Anesa Hozdic (a0hozd01@louisville.edu)
· CSE 620, University of Louisville, Fall 2026
**Total runtime:** 5:00 (hard limit) · **Recording suggestion:** one screen recording of
the slide deck (`slides/CSE_620_Cong_Hoan_&_Hozdic_Anesa_Fall_2026_Combination_&_Optimization.pptx`)
with live terminal demos inserted, plus a
short face-cam intro. Narrate from this script; keep within the time budget per section.

---

## Segment 1 — Hook & problem (0:00–0:45) [slides 1–2]

> "Every week, the Dare to Care food bank here in Louisville must decide which truck
> visits which partner pantries, in what order, starting and ending at their warehouse —
> without any truck exceeding its payload. That is the **Capacitated Vehicle Routing
> Problem**: find depot-to-depot routes that cover every customer exactly once, keep each
> route's load ≤ Q, and minimise total driving distance. It's NP-hard — even with one
> unlimited truck it contains the Traveling Salesman Problem, whose search space is
> (n−1)!/2. Our goal: compare a classical heuristic against a genetic algorithm on this
> problem, on public benchmarks **and** on a real Louisville delivery instance."

## Segment 2 — Methods (0:45–2:15) [slides 5–8]

> "We test two methods through one shared pipeline *(show flowchart, slide 5)*.
>
> **Method A — Clarke-Wright savings with 2-opt** *(slide 6)*: compute the savings
> s(i,j) = d(0,i) + d(0,j) − d(i,j) for every pair, sort descending, and greedily merge
> two routes when i and j are endpoints of *different* routes and the combined load
> fits capacity. Every merge is irrevocable — O(n² log n). Then **2-opt** repeatedly
> reverses an intra-route segment when the O(1) delta is negative, until no move
> improves. Deterministic, milliseconds, no parameters.
>
> **Method B — a genetic algorithm** *(slide 7)*: a chromosome is a permutation of the
> n customers. Initial population = one CW+2opt-seeded individual plus random
> permutations. Each generation: keep the 2 best (elitism), fill the rest by tournament
> selection (k=2), **order crossover**, **swap mutation** with probability 0.10, and
> inject 5% random immigrants so the population never converges prematurely.
>
> The key design choice is the **fitness decoder** *(slide 8)*: instead of greedily
> cutting the permutation into routes, a dynamic program finds the **optimal**
> capacity-feasible split for that order in O(n·L). We learned the hard way — greedy
> decoding made even the CW-seeded individual decode *worse* than CW itself; with the
> optimal split, the seed can never be worse than CW."

## Segment 3 — Methodology (2:15–3:00) [slides 3, 4, 9, 10]

> "We evaluate on **22 CVRPLIB benchmark instances** — the full E set plus a
> size-stratified P set, 12 to 100 customers — measuring optimality gap against the
> published best-known solutions, runtime, and feasibility rate. Two data caveats we
> found and documented: E-n30-k3's published optimum **cannot be reproduced from the
> distributed data**, so we exclude it; and P-n22-k8 shows a negative gap because its
> benchmark fixes exactly 8 vehicles while our fleet is unrestricted.
>
> We also build a **real-world instance**: the Dare to Care depot plus 22 real Jefferson
> County pantry addresses, geocoded with Nominatim, with **road distances from OSRM**
> rather than straight lines, and clearly documented *assumed* demands (households ×
> 30 lb, capacity 4,000 lb).
>
> Headline GA budget: population 200, 500 generations, 10 seeds per instance — plus a
> **sweep of 810 runs** over population × mutation × generations to justify those
> settings. Everything is seeded and reproducible; our **158 unit tests** pass."

## Segment 4 — Results (3:00–4:15) [slides 11–15]

> "The headline table *(slide 11)*: **CW+2opt averages a 9.63% gap** in under a
> millisecond; **the GA averages 5.66%** — better on 17 of 22 instances, equal on 5,
> **worse on none**, and it hits the best-known solution exactly on 4 instances.
>
> *(slide 12, convergence)* The GA drops steeply in the first 50 generations, then
> refines slowly; elitism keeps the population mean glued to the best, immigrants keep a
> little spread that occasionally buys a late improvement.
>
> *(slide 13, sweep)* The sweep says bigger populations and higher mutation help —
> 4.78% → 4.15% from pop 50 to 200 — with diminishing returns past 300 generations;
> our headline setting is the best of the 27 tested.
>
> *(slide 14, runtime)* Nothing is free: CW scales as ~n^1.9 and finishes in
> milliseconds; the GA's fixed budget scales as ~n^1.25 but takes 2.5–66 seconds — the
> GA buys ~4 accuracy points for ~15,000× the compute.
>
> *(slide 15, Louisville)* On the real Louisville instance with road distances, CW
> delivers 354.9 km over 10 routes and the GA edges it out at 351.6 km — 0.9% better,
> 100% feasible — a modest but real gain, exactly matching the small-n benchmark picture.
>
> The honest failure case is **E-n31-k7**: its gateway-cluster structure destroys the
> greedy savings heuristic — 66.8% above optimum — and even the GA only recovers to
> 24.5%."

## Segment 5 — Conclusions (4:15–5:00) [slide 16]

> "Conclusions: the GA is **never worse** than the classical baseline and is 4 points
> better on average, while CW answers in under a millisecond — so in practice you'd run
> CW for an instant daily draft and the GA for the weekly plan. Limitations: assumed
> demands on the real instance, parameters tuned on 6 instances, and a baseline
> restricted to intra-route 2-opt. With more time we'd add cross-route moves to the
> baseline and a **memetic** GA — 2-opt applied to offspring — the natural hybrid of the
> two methods we studied. Full report and all code are in the repository. Thanks for
> watching!"

---

### Timing checklist (record once, trim to fit)

| Segment | Slide range | Budget | Cumulative |
|---|---|---|---|
| 1 Hook & problem | 1–2 | 0:45 | 0:45 |
| 2 Methods | 5–8 | 1:30 | 2:15 |
| 3 Methodology | 3,4,9,10 | 0:45 | 3:00 |
| 4 Results | 11–15 | 1:15 | 4:15 |
| 5 Conclusions | 16 | 0:45 | 5:00 |

**Insert shots (optional, keep total ≤ 5:00):** 10 s terminal clip of
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/ -q` → `158 passed`;
10 s of `python3 scripts/run_louisville.py` finishing; 5 s of
`results/raw/louisville_routes.txt`.
