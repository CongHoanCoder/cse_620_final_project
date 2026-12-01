---
title: "Solving the Capacitated Vehicle Routing Problem for Food-Bank Last-Mile Deliveries: Clarke-Wright with 2-opt versus a Genetic Algorithm"
author: "[TEAM MEMBER 1], [TEAM MEMBER 2]"
date: "CSE 620: Combinatorial Optimization --- University of Louisville, Fall 2026 --- December 9, 2026"
documentclass: article
fontsize: 9pt
geometry: "margin=0.6in"
linkcolor: blue
urlcolor: blue
header-includes:
  - \usepackage{booktabs}
  - \usepackage{array}
  - \setlength{\parskip}{2pt}
  - \setlength{\parindent}{0pt}
  - \usepackage{titlesec}
  - \titlespacing*{\section}{0pt}{5pt}{2pt}
  - \titlespacing*{\subsection}{0pt}{4pt}{1pt}
  - \titleformat{\section}{\normalfont\bfseries\large}{\thesection.}{0.4em}{}
  - \usepackage{setspace}
  - \linespread{0.95}\selectfont
---

# 1. Introduction

A food bank must decide, every week, **which truck visits which pantries, in what order**, starting and ending at one warehouse, without any truck carrying more than its payload capacity, so that the total driving distance of the fleet is as small as possible. This is the **Capacitated Vehicle Routing Problem (CVRP)**: given a depot $0$, customers $1,\dots,n$ with demands $q_i$, a symmetric distance matrix $d_{ij}$, and vehicle capacity $Q$, find a set of depot-to-depot routes covering every customer exactly once with route load $\le Q$, minimising total distance. It is a central problem of combinatorial optimisation underpinning real logistics; we apply it to **last-mile food distribution** from the Dare to Care food bank (a Feeding America partner with ~300 regional sites [12]) to partner pantries in Louisville, KY.

Previous efforts span a broad methodological spectrum: the classical construction heuristic of Clarke and Wright (1964) [1] remains the standard baseline; insertion heuristics such as Solomon's (1987) [4] build routes sequentially; local-search improvements (2-opt, traced to Croes 1958 [2]) polish results; metaheurics -- tabu search [5], evolutionary approaches [6] -- dominate modern practice, as surveyed by Christofides (1979) [3], Blum & Roli (2003) [7] and Toth & Vigo (2014) [8]. We compare one representative classical pipeline against one representative population-based metaheuristic.

| Reference | Name of Algorithm | Category | Known complexity |
|---|---|---|---|
| Clarke & Wright 1964 [1] | Parallel savings | Constructive greedy | $O(n^2\log n)$ |
| Croes 1958 / Christofides 1979 [2][3] | 2-opt local search | Trajectory / local search | $O(n^2)$ per sweep |
| Solomon 1987 [4] | Nearest-neighbour insertion | Constructive greedy | $O(n^2)$ |
| Gendreau, Hertz, Laporte 1994 [5] | Tabu search for VRP | Memory-based metaheuristic | empirical |
| Prins 2004 [6] | GA with order crossover + split | Evolutionary metaheuristic | $O(n^2)$ per fitness |
| Blum & Roli 2003 [7] | Metaheuristic taxonomy | Survey / classification | -- |
| Toth & Vigo 2014 [8] | Exact + heuristic VRP methods | Monograph / survey | $O(2^n)$ exact |
| Uchoa et al. 2017 [9] | CVRPLIB benchmark suite | Instance library | -- |

**Table 1**: Literature survey of methods relevant to this project.

# 2. Optimization Problem

**Sets / parameters.** Nodes $V=\{0,1,\dots,n\}$ (0 = depot); symmetric distances $d_{ij}\in\mathbb{Z}_{\ge0}$; demands $q_i\ge 0$ ($q_0=0$); capacity $Q$; fleet size unrestricted (implicitly at most $n$ routes). **Decision variables.** A solution is a partition of $V\setminus\{0\}$ into ordered routes $R_1,\dots,R_m$; equivalently, binary arc variables $x_{ij}\in\{0,1\}$ indicating that customers $i,j$ are consecutive on some route.

$$\min \sum_{k=1}^{m}\ \sum_{i,j \in R_k \cup \{0\}} d_{ij}\,x_{ij}$$

subject to: (i) *coverage* -- each customer appears in exactly one route ($\sum_{i}x_{ij}=1\ \forall j$, with depot degree bookkeeping); (ii) *capacity* -- $\sum_{i\in R_k} q_i \le Q$ for every route $k$; (iii) *subtour elimination* -- every route is a depot-rooted chain (guaranteed by the ordered-route representation).

**Objective & metrics.** Primary objective: minimum total distance. Evaluation metrics: total distance; **gap** $=100\cdot(c-c^{\text{BKS}})/c^{\text{BKS}}$ against the published best-known solution; runtime; feasibility rate (fraction of runs with valid coverage + capacity); and, for the GA, convergence traces.

# 3. Search Space

A solution can be encoded as an **ordered sequence of all $n$ customers** plus a choice of where to cut it into capacity-feasible routes. The permutation component alone gives $n!$ candidates -- for $n=100$, $100!\approx 9.3\times10^{157}$ -- and each permutation admits up to $2^{n-1}$ segmentations (bounded by capacity). The full set of feasible route sets is therefore **finite but super-exponentially large**, and it is at least as hard as TSP (with $Q$ large enough to serve everyone in one vehicle the CVRP contains the symmetric TSP, whose search space is $(n-1)!/2$). **Structure**: the metric space decomposes the decision into (a) the *clustering* problem (which customers share a vehicle -- a capacitated set-partitioning structure) and (b) the *sequencing* problem (the visiting order inside each cluster -- a TSP-like structure). Both parts are NP-hard [3][8]; capacity couples them, which is exactly what makes CVRP harder than plain clustering or plain TSP.

# 4. Difficulties

1. **Combinatorial explosion** -- exact methods are exponential; instances above ~50 customers require heuristics.
2. **Coupled decisions** -- re-sequencing a route changes its load split and thus who may join it.
3. **Deceptive greedy structure** -- savings-order heuristics make irrevocable merges early; on "gateway/cluster" instances (E-n31-k7) this yields solutions 66% above optimum.
4. **Multimodality & premature convergence** -- stochastic search can lose diversity; with a greedy decoder our first GA runs collapsed (population mean $\approx$ best after ~90 generations), motivating Sec. 6's design.
5. **Fair evaluation** -- benchmark files contain historical inconsistencies (Sec. 11): E-n30-k3's published optimum is unreproducible from the distributed data.
6. **Real-world data** -- needs geocoding, road-network (not Euclidean) distances, and honest documentation of assumed demands.

# 5. Related Problems

The closest classical problem is the **TSP** (CVRP = TSP with partition constraints); the **bin packing problem** captures only the capacity/load side; **$m$-TSP** and **graph partitioning** capture the clustering side. Extensions add time windows (VRPTW), pickups and deliveries (PDVRP), multiple depots (MDVRP), and stochastic demands; **location-routing** adds facility siting [8]. Our problem is metric, single-depot, unlimited-fleet CVRP -- the canonical form of [3][8].

# 6. Optimization Methods

**Method A (classical baseline): Clarke-Wright savings + intra-route 2-opt.** The parallel savings algorithm [1] computes $s(i,j)=d_{0i}+d_{0j}-d_{ij}$, sorts descending, and greedily merges routes when endpoints, different routes, and capacity permit; every merge is irrevocable. The result is then improved by **intra-route 2-opt** [2][3] (segment reversal) until a local optimum. Rationale: it is the textbook classical method -- deterministic, near-linear in practice, and the mandatory classical comparison point.

**Method B (metaheuristic): Genetic Algorithm.** Order-based (permutation) encoding [6]: a chromosome is a permutation of customers; an **optimal split** decoder (DP, in the spirit of Gendreau et al.'s segmentation step [6]) converts it to routes at *minimum possible* distance for that order -- a strictly better decoding than greedy splitting (validated on 25 random orders per instance, `tests/test_split.py`). Fitness = total distance. Initialisation: **one CW+2opt-seeded individual plus random permutations**; the seed guarantees the GA starts at least as good as Method A. Selection: tournament ($k=2$); crossover: **order crossover OX** (keep a slice of parent 1, complete with parent 2's order); mutation: **swap of two positions** with rate $p_m$; replacement: generational with **elitism** (2 best survive) and **5% random immigrants** each generation to prevent premature convergence. Rationale: a population-based, stochastic, memory-based method complementary to the deterministic greedy baseline, and the required metaheuristic of the project.

# 7. Algorithms' Pseudocode

```
ALGORITHM 1  ClarkeWrightSavings(d, q, Q)         // parallel variant [1]
  INPUT : symmetric distances d, demands q, capacity Q, depot 0
  S <- []                    // O(n^2) savings list
  for i = 1..n: for j = i+1..n:
        S.append( (d[0][i] + d[0][j] - d[i][j], i, j) )
  sort S by descending saving (ties: (i,j))        // O(n^2 log n)
  route[c] <- [c] for each customer c            // n singleton routes
  load[c]   <- q[c]
  for (s, i, j) in S:
        A <- route of i;  B <- route of j
        if A == B: continue                       // already merged
        if i is not an endpoint of A: continue    // merge operator:
        if j is not an endpoint of B: continue    //  only route ends join
        if load[A] + load[B] > Q: continue         // capacity feasibility
        orient A so i is last, B so j is first     // i immediately before j
        route[A] <- A ++ B ;  update route[] and load[]  // irrevocable merge
  return {route[A] : A alive}
```

```
ALGORITHM 2  TwoOpt(routes)                       // intra-route improvement [2]
  NEIGHBOURHOOD / MOVE OPERATOR (per route v0..v_{m-1}):
     pick positions i < j;  delta <- d[a][v_j] + d[v_i][b] - d[a][v_i] - d[v_j][b]
        where a = predecessor of v_i (depot if i=0), b = successor of v_j (depot if j=m-1)
     if delta < 0: reverse segment v_i..v_j and accept the move
     (stays inside one route => coverage & capacity preserved automatically)
  for each route r:                                  // first-improvement
      repeat
          improved <- false
          for i = 0..m-2:  for j = i+1..m-1:
              if delta(i,j) < 0: reverse v_i..v_j; improved <- true; restart scan
      until no improving move in a full sweep
  return routes                                     // 2-opt local optimum
```

```
ALGORITHM 3  GeneticAlgorithm(inst, P, G, p_m, k=2, elite=2, imm=5%)
  ENCODING : permutation pi of the n customers (order-based)
  FITNESS  : SplitDP(pi) = minimum total distance over all capacity-feasible
             segmentations of pi (Algorithm 3a) -- feasibility is guaranteed
  INITIALISE
      pop[0] <- concatenation of CW+2opt routes (seed, Alg. 1+2)
      pop[1..P-1] <- uniform random permutations
      fit[x] <- SplitDP(x)
  for gen = 1..G:
      // survivor selection: elitism
      keep the `elite` best individuals unchanged
      // variation operators, fill until P - elite - imm slots are used
      repeat
          p1 <- tournament_select(fit, k);  p2 <- tournament_select(fit, k)   // k=2
          c  <- OX(p1, p2)                     // copy random slice of p1,
                                               // complete with p2's order
          with probability p_m: c <- swap(c)   // MUTATION: exchange 2 positions
          fit[c] <- SplitDP(c)
      // diversity injection: random immigrants replace the worst slots
      add `imm` fresh random permutations
  return argmin over all generations (elitism keeps the incumbent)

ALGORITHM 3a SplitDP(pi)                          // O(n * L), L = max segment length
  P[t] <- prefix sums of demands of pi;  DP[0] <- 0
  for j = 1..n:                                    // feasible starts i: P[j]-P[i] <= Q
      DP[j] <- min over i in [lo(j), j-1] of  DP[i] + depotOut(i) + inner(i,j) + depotIn(j-1)
      where segment cost is extended one customer at a time (one O(1) edge per step)
  backtrack the argmins -> optimal segmentation of pi
```

# 8. Algorithms Relation to Existing Methods

Following the taxonomy of Blum & Roli [7]: **Method A** is a *canonical constructive greedy* algorithm followed by a *canonical trajectory-based local search* -- single-solution, memory-less (only the incumbent is kept), deterministic, first-improvement with an $O(1)$ delta-evaluation neighbourhood (the standard 2-opt move of class). It is the "simple/classical method" required as baseline. **Method B** is a *canonical population-based evolutionary metaheuristic*: its memory is the population plus the elite archive, it is stochastic, and its operators (OX, swap mutation, tournament selection, elitism) are textbook GA operators. Two deliberate, clearly flagged deviations from a *pure* canonical GA are: (i) a **problem-specific decoding operator** (optimal split DP rather than direct route reading) -- this is decoding, not local search, so the algorithm is **not** memetic/hybrid; and (ii) **heuristic initialisation** (one CW-seeded individual) plus random immigrants for diversity. Compared with class methods: it shares the population/selection/replacement skeleton with GA lecture material, contrasts with single-trajectory methods (SA, TS [5], local search), and unlike ACO it uses no pheromone memory. A memetic variant (2-opt applied to offspring) is left to Future Work.

# 9. Complexity

**Input size.** With $n$ customers the input is the $(n+1)\times(n+1)$ symmetric distance matrix and $n+1$ demands, i.e. $N=\Theta(n^2)$ numbers; we parameterise by $n$.

- **CW (Alg. 1):** savings computation $\Theta(n^2)$ entries, sort $O(n^2\log n)$, merges near-$O(1)$ each with endpoint/load checks -> total **$O(n^2\log n)$** time, $O(n^2)$ space (the savings list).
- **2-opt (Alg. 2):** one full sweep costs $O(\sum_r \text{len}(r)^2)\le O(n^2)$ delta evaluations; each move strictly decreases an integer cost, so the algorithm terminates, but the number of sweeps is instance-dependent (worst case exponential; observed: a few sweeps, sub-millisecond).
- **GA (Alg. 3):** per generation $P$ fitness evaluations of SplitDP $O(n\cdot L)$ ($L\le n$ = capacity-feasible segment length), plus $O(Pn)$ for OX/mutation $\Rightarrow$ **$O(G\cdot P\cdot n\cdot L)$**, worst case $O(G P n^2)$; space $O(Pn + n^2)$. With $G=500$, $P=200$ and capacity-bounded $L$, measured scaling is $\approx n^{1.25}$ (Fig. 5) vs. $n^{1.9}$ for CW, at $\approx15{,}500$ fitness evaluations/s.

# 10. Time Plan and Team Plan

| Task | Who | When | Completed? |
|---|---|---|---|
| Literature survey, problem selection, proposal + slides | [Names] | Nov 24 -- Nov 29 | Yes |
| Benchmark data download (CVRPLIB), instance parser, tests | [Names] | Nov 30 | Yes |
| Real Louisville instance: geocoding, OSRM road matrix | [Names] | Nov 30 | Yes |
| CW + 2-opt baseline and unit tests | [Names] | Dec 1 | Yes |
| GA (encoding, OX, split DP, immigrants) and tests | [Names] | Dec 1 -- Dec 2 | Yes |
| Headline experiment (22 instances x 10 seeds) + sweep (810 runs) | [Names] | Dec 3 | Yes |
| Figures, metrics tables, experimental analysis | [Names] | Dec 4 | Yes |
| Final report (this document) | [Names] | Dec 5 -- Dec 7 | Yes |
| Slides, 5-minute video, README, packaging | [Names] | Dec 8 -- Dec 9 | In progress |
| Final submission | [Names] | Dec 9, 11:59 PM | Pending |

# 11. Experimental Methodology

**Instances.** 22 public CVRP instances from CVRPLIB [9]: the full E set and a size-stratified subset of the P set, $n=12$--$100$ customers, capacities 200--2000, with published best-known solutions (`.sol`). **E-n30-k3 is excluded** (documented in `src/experiments/config.py`): its published optimum (534) cannot be reproduced from the distributed coordinates under any standard TSPLIB rounding (stored BKS routes evaluate to 537/527/538.96) -- we verified the identical data in two independent archives, so this is a historical benchmark inconsistency, not a parser bug. **Real instance:** `Louisville-n23` -- 1 depot (Dare to Care warehouse) + 22 real Jefferson County pantries (addresses from public directories), geocoded with Nominatim [11]; road distances in metres from OSRM [10], symmetrised (one-way streets) because CW assumes a symmetric matrix; **assumed** demands = households/week $\times$ 30 lb (real demand data is not published), $Q=4{,}000$ lb -- see `data/louisville/README.md`.

**Parameters.** GA headline: $P=200$, $p_m=0.10$, $G=500$, elite 2, tournament $k=2$, immigrants 5%, **10 seeds per instance** (CW is deterministic: 1 run). Sweep: full factorial $P\in\{50,100,200\}\times p_m\in\{0.01,0.05,0.10\}\times G\in\{100,300,500\}$ = 27 configurations $\times$ 5 seeds $\times$ 6 stratified instances = **810 runs**. All random generators seeded (`numpy.random.default_rng`).

**Environment.** Python 3.10.12, numpy 1.26.4, pandas 2.3.3, scipy 1.15.3, matplotlib 3.10.9; AMD Ryzen Threadripper PRO 7955WX (32 threads), 30 GB RAM, Linux. **Reproduce:** `python scripts/run_benchmark.py --seeds 10`, `python scripts/run_sweep.py`, `python scripts/run_louisville.py`, `python scripts/make_figures.py`; tests via `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/ -q` (158 tests pass).

# 12. Experimental Analysis

**Headline results (242 runs, all feasible: 242/242).**

| Method | mean gap % | median gap % | max gap % | mean runtime | feasibility |
|---|---|---|---|---|---|
| CW + 2-opt | 9.63 | 7.23 | 66.75 | **0.9 ms** | 100% |
| GA, best of 10 seeds | **5.66** | **5.15** | 24.54 | 13.7 s | 100% |
| GA, mean of 10 seeds | 6.68 | 6.36 | 31.03 | 13.7 s | 100% |

**Table 2**: Gap to best-known solution over 22 instances.

![Gap vs. instance size; vertical bars = GA range over 10 seeds.](figures/fig_gap_vs_n.png){width=62%}

**Interpretation.** The GA is **strictly better than the baseline on 17/22 instances, equal on 5, and worse on none**, cutting the median gap from 7.2% to 5.1% and reaching the published optimum on 4 instances (E-n13, E-n23, P-n16, P-n23). The one dramatic outlier, **E-n31-k7** (CW 66.8% gap), is a verified-genuine CW-hostile instance (identical data in two independent archives): its gateway-cluster structure defeats greedy savings merges, and the GA recovers much of the loss (632 -> 472, i.e. 24.5% gap) but still does not approach the 379 optimum -- both methods struggle where route *creation* decisions are hard. **P-n22-k8's** negative gap ($-2.2\%$) is a fleet-size quirk: the stored value 603 was established with exactly 8 vehicles while our solvers use an unrestricted fleet (590 with 9 routes).

![GA convergence (mean and +/- 1 std over 10 seeds) on small, medium, large and the hard instance.](figures/fig_convergence.png){width=88%}

The convergence traces show the typical two-phase behaviour: a steep drop in the first ~50 generations (split decoding converts even random orders into decent routes), then slow refinement; the population mean tracks the best closely (elitism + small $k$), while immigrants keep a small spread that lets the GA occasionally escape local optima -- visible as late steps (E-n76-k8) and as the blue seed-range bars above. On E-n31 the trace confirms *both* methods are far from the best known, i.e. the difficulty is intrinsic to the instance, not a tuning artefact.

**Runtime.** CW+2opt is effectively instantaneous (mean 0.9 ms, max 3.6 ms, fitting $t\propto n^{1.9}\approx n^2$ as predicted by Sec. 9); the GA runs a *fixed budget* of $200\times500$ evaluations, so its cost grows much slower in $n$ ($\approx n^{1.25}$, capacity keeps segments short) but is 4--5 orders of magnitude larger in absolute terms (2.5--65.7 s per run, 15.5k fitness/s). **Accuracy is bought with time**: the GA needs ~15 s to beat a 1 ms baseline by 4 percentage points.

**Sensitivity (810 runs; full boxplot figure: Appendix D).** All three factors matter monotonically in the tested range: larger populations (4.78% -> 4.15% mean gap from 50 to 200), higher mutation (4.63% -> 4.37% from 0.01 to 0.10 -- diversity pays off), and more generations (4.66% -> 4.38%), with strongly diminishing returns after 300 generations (4.44 -> 4.38). The best configuration is **$P=200$, $p_m=0.10$, $G=500$** (3.87% mean gap) -- the headline setting.

![Louisville real-world instance: CW+2opt (left) vs. GA (right).](figures/fig_louisville.png){width=78%}

**Real instance.** On the 23-node Louisville instance (road distances, 33,300 lb total demand, $Q=4{,}000$ lb), CW+2opt delivers in **354.9 km / 10 routes** and the GA improves to **351.6 km** ($-0.9\%$, 10 routes, 10 seeds; std 1.2 km) -- both 100% feasible. The modest margin matches the benchmark picture at $n=22$: on small instances CW is already strong and the GA's advantage is real but small. Routes visibly form geographic clusters in Fig. 3; full route lists are in `results/raw/louisville_routes.txt`.

# 13. Conclusions

**Strengths.** *CW + 2-opt*: milliseconds, deterministic, trivially auditable, no parameters -- excellent for daily re-planning and as an engineering baseline; it also seeds the GA for free. *GA*: strictly non-worse on every instance tested, 4 points better on average, robust on CW's worst case (E-n31: 66.8% -> 24.5%), and it also handles the real instance. **Limitations.** The GA costs ~15,000x more runtime for a 4-point gap improvement; it still converges 24.5% above optimum on the hardest instance; results depend on seed (std up to 16 distance units); parameters were tuned on only a 6-instance subset; the baseline is deliberately restricted to *intra-route* 2-opt (no cross-route moves), and CW's fleet size can differ from the benchmark's $k$. The real instance uses assumed demands, straight-line plotting, and a symmetrised road matrix. **Improvements with more time:** (i) cross-route moves (2-opt\*/Or-opt) for the baseline; (ii) a *memetic* GA -- 2-opt on offspring (the obvious hybrid of the two studied methods); (iii) adaptive mutation / hybrid GA with local search (state of practice, [7][8]); (iv) exact DP or branch-and-price on small instances for certified gaps; (v) time windows, stochastic demands and real demand data; (vi) larger, modern instances from [9].

# 14. Link to 5 Minutes Video

**[VIDEO LINK -- add before submission, Dec 9]** (5-minute walkthrough of problem, methods, experiments, slides).

# 15. Additional Recommendations

For food-bank logistics practice: run CW+2-opt for instant daily route drafts, and the GA overnight for the weekly plan; always evaluate on **road** distances, never straight lines; document every assumed input (demands, capacity) so that planners can replace them with real data; report feasibility explicitly -- a slightly longer but always-feasible plan beats a "better" infeasible one. For future project teams: freeze the instance format and write the test suite *before* implementing solvers (our 158 tests caught a benchmark-data inconsistency early); cache every external API response for reproducibility; and expect a memory/representation fix (here: the optimal-split decoder) to matter more than operator tuning.

\clearpage

# Appendix A. Per-Instance Results (all 22 instances)

| instance | $n$ | BKS | CW+2opt | gap % | GA best | GA mean $\pm$ std | GA best gap % |
|---|---|---|---|---|---|---|---|
| E-n101-k14 | 100 | 1067 | 1129 | 5.81 | 1126 | 1127.6 $\pm$ 1.0 | 5.53 |
| E-n101-k8 | 100 | 815 | 873 | 7.12 | 864 | 868.9 $\pm$ 3.0 | 6.01 |
| E-n13-k4 | 12 | 247 | 275 | 11.34 | 247 | 249.3 $\pm$ 3.6 | 0.00 |
| E-n22-k4 | 21 | 375 | 387 | 3.20 | 383 | 383.0 $\pm$ 0.0 | 2.13 |
| E-n23-k3 | 22 | 569 | 569 | 0.00 | 569 | 569.0 $\pm$ 0.0 | 0.00 |
| E-n31-k7 | 30 | 379 | 632 | 66.75 | 472 | 496.6 $\pm$ 16.0 | 24.54 |
| E-n33-k4 | 32 | 835 | 841 | 0.72 | 841 | 841.0 $\pm$ 0.0 | 0.72 |
| E-n51-k5 | 50 | 521 | 582 | 11.71 | 575 | 576.8 $\pm$ 2.9 | 10.36 |
| E-n76-k10 | 75 | 830 | 891 | 7.35 | 889 | 889.2 $\pm$ 0.6 | 7.11 |
| E-n76-k14 | 75 | 1021 | 1047 | 2.55 | 1046 | 1046.3 $\pm$ 0.5 | 2.45 |
| E-n76-k7 | 75 | 682 | 724 | 6.16 | 723 | 723.6 $\pm$ 0.5 | 6.01 |
| E-n76-k8 | 75 | 735 | 780 | 6.12 | 770 | 772.5 $\pm$ 3.6 | 4.76 |
| P-n101-k4 | 100 | 681 | 744 | 9.25 | 743 | 743.9 $\pm$ 0.3 | 9.10 |
| P-n16-k8 | 15 | 450 | 482 | 7.11 | 450 | 450.0 $\pm$ 0.0 | 0.00 |
| P-n19-k2 | 18 | 212 | 237 | 11.79 | 219 | 229.5 $\pm$ 6.2 | 3.30 |
| P-n20-k2 | 19 | 216 | 234 | 8.33 | 234 | 234.0 $\pm$ 0.0 | 8.33 |
| P-n21-k2 | 20 | 211 | 236 | 11.85 | 236 | 236.0 $\pm$ 0.0 | 11.85 |
| P-n22-k2 | 21 | 216 | 240 | 11.11 | 223 | 238.3 $\pm$ 5.1 | 3.24 |
| P-n22-k8 | 21 | 603 | 590 | -2.16 | 590 | 590.0 $\pm$ 0.0 | -2.16 |
| P-n23-k8 | 22 | 529 | 537 | 1.51 | 529 | 530.8 $\pm$ 2.9 | 0.00 |
| P-n40-k5 | 39 | 458 | 516 | 12.66 | 514 | 514.0 $\pm$ 0.0 | 12.23 |
| P-n45-k5 | 44 | 510 | 569 | 11.57 | 556 | 560.9 $\pm$ 3.3 | 9.02 |

# Appendix B. Parameter Sweep -- Best Configurations (mean gap % over 6 instances $\times$ 5 seeds)

| pop | mutation | generations | mean gap % | std | runs |
|---|---|---|---|---|---|
| 200 | 0.10 | 500 | **3.87** | 3.51 | 30 |
| 200 | 0.05 | 500 | 3.95 | 4.11 | 30 |
| 200 | 0.10 | 300 | 4.01 | 3.58 | 30 |
| 200 | 0.05 | 300 | 4.02 | 4.13 | 30 |
| 100 | 0.10 | 500 | 4.22 | 4.00 | 30 |

(All 810 runs were feasible; grouped means: pop 50/100/200 = 4.78/4.55/4.15; mutation 0.01/0.05/0.10 = 4.63/4.47/4.37; generations 100/300/500 = 4.66/4.44/4.38.)

# Appendix C. Method Flowchart

![Overall experimental pipeline.](figures/fig_flowchart.png){width=80%}

# Appendix D. Additional Figures (Runtime and Parameter Sweep)

![Runtime vs. instance size with least-squares power-law fits: CW+2opt scales as $\approx n^{1.9}$ (theory: $O(n^2\log n)$), the fixed-budget GA as $\approx n^{1.25}$.](figures/fig_runtime.png){width=55%}

![Parameter sweep: gap distributions by parameter value (box = IQR, diamond = mean), 27 configurations x 5 seeds x 6 instances.](figures/fig_sensitivity.png){width=92%}

# References

[1] G. Clarke and J. W. Wright. Scheduling of vehicles from a central depot to a number of delivery points. *Operations Research*, 12(4):568--581, 1964.

[2] G. A. Croes. A method for solving traveling-salesman problems. *Operations Research*, 6(6):791--812, 1958.

[3] N. Christofides. The vehicle routing problem. *Revue fran\\c{c}aise d'Automatique et d'Informatique*, 13(1):33--66, 1979.

[4] M. M. Solomon. Algorithms for the vehicle routing and scheduling problems with time window constraints. *Operations Research*, 35(2):254--265, 1987.

[5] M. Gendreau, A. Hertz, and G. Laporte. A tabu search heuristic for the vehicle routing problem. *Management Science*, 40(10):1342--1349, 1994.

[6] C. Prins. A simple and effective evolutionary algorithm for the vehicle routing problem. *Computers & Operations Research*, 31(12):1985--2002, 2004.

[7] C. Blum and A. Roli. Metaheuristics in combinatorial optimization: Overview and conceptual comparison. *ACM Computing Surveys*, 35(3):268--308, 2003.

[8] P. Toth and D. Vigo, editors. *Vehicle Routing: Problems, Methods, and Applications*, 2nd ed. SIAM, 2014.

[9] X. Uchoa, J. Puchi, and M. G. C. Resende. New benchmark instances for the Capacitated Vehicle Routing Problem. Technical Report, PUC-Rio, 2017. CVRPLIB: https://github.com/vidalt/CVRPLIB

[10] D. Luxen and D. Vetter. Real-time routing with OpenStreetMap data. In *Proc. 2nd ACM SIGSPATIAL Int. Workshop on GeoStreaming*, 2012. OSRM: https://project-osrm.org

[11] OpenStreetMap contributors. Nominatim geocoder. https://nominatim.openstreetmap.org, accessed Nov 2026.

[12] Dare to Care Food Bank. Get help / partner agencies. https://daretocare.org, accessed Nov 2026.
