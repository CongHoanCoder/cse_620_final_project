# CSE 620 Final Project — Solving the Capacitated Vehicle Routing Problem for Food-Bank Last-Mile Deliveries

**Team:** [TEAM MEMBER 1], [TEAM MEMBER 2] · **Course:** CSE 620 Combinatorial
Optimization, University of Louisville · **Semester:** Fall 2026 · **Due:** Dec 9, 2026

We solve the Capacitated Vehicle Routing Problem (CVRP) for food-bank deliveries,
comparing two optimisation methods:

1. **Classical baseline** — Clarke–Wright parallel savings + intra-route 2-opt local search.
2. **Metaheuristic** — a genetic algorithm (order-based chromosome, OX crossover,
   swap mutation, tournament selection, elitism, random immigrants) whose fitness is
   computed by an **optimal-split DP decoder** and whose initial population is seeded
   with the CW+2opt solution.

Evaluated on **22 public benchmark instances** (E + P sets, 12–100 customers, gaps vs.
best-known solutions) plus **one real-world instance** (23 real Louisville-area food
pantry sites with OSRM road distances).

---

## 1. Repository layout

```
.
├── README.md                  ← this file
├── requirements.txt
├── report/
│   ├── report.md              ← final report source (pandoc markdown)
│   ├── CSE620_Final_Report.pdf← compiled report (6-page body + appendix + refs)
│   ├── figures/               ← copy of the figures embedded in the report
│   └── overleaf/              ← standalone LaTeX project for Overleaf
│       ├── main.tex           ← IEEE conference version (IEEEtran, primary)
│       ├── main_article.tex   ← single-column variant (reference)
│       ├── IEEEtran.cls, figures/
│       ├── CSE620_Overleaf.zip← ready-to-upload Overleaf project (IEEE)
│       └── README.md          ← Overleaf upload instructions
├── src/
│   ├── cvrp/                  ← the solvers (well-commented source)
│   │   ├── instance.py        ← VRPLIB .vrp/.sol parser, cost & feasibility
│   │   ├── solution.py        ← greedy decoder + optimal-split DP decoder
│   │   ├── clarke_wright.py   ← parallel CW savings
│   │   ├── local_search.py    ← intra-route 2-opt (move operator in docstring)
│   │   └── ga.py              ← GA: config, OX, mutation, tournament, run loop
│   ├── experiments/
│   │   ├── config.py          ← instance suite, exclusions, GA/sweep parameters
│   │   └── metrics.py         ← CSV → report tables (gaps, runtimes, sweep)
│   └── plotting/              ← (reserved)
├── scripts/
│   ├── download_data.py       ← re-download benchmark instances + BKS (CVRPLIB)
│   ├── build_louisville.py    ← geocode real sites + OSRM road matrix → instance
│   ├── run_benchmark.py       ← headline experiment (22 inst × CW + GA×10 seeds)
│   ├── run_sweep.py           ← parameter sweep (27 configs × 5 seeds × 6 inst)
│   ├── run_louisville.py      ← solvers on the real Louisville instance
│   ├── make_figures.py        → all report/slide figures
│   └── build_slides.py        → presentation deck (python-pptx)
├── data/
│   ├── benchmark/             ← 23 CVRPLIB .vrp instance files
│   ├── bks/                   ← best-known solutions (.sol)
│   ├── louisville/            ← real instance (see its README.md for sources
│   │                            and the documented demand assumptions)
│   └── (see §3)
├── results/
│   ├── raw/                   ← CSV outputs, run logs, sample routes
│   └── figures/               ← generated figures (png + pdf)
└── tests/                     ← 158 unit/integration tests
```

## 2. Installation & pre-conditions

- Python **3.10+** on Linux/macOS/Windows; no GPU, no external services needed
  at run time (all inputs are committed).
- `pip install -r requirements.txt`
- The only optional network use is *rebuilding* data (§3): the benchmark download
  and the geocoder/OSRM calls. Everything else runs offline.

## 3. Input data (and how it was produced)

| input | source | build script |
|---|---|---|
| `data/benchmark/*.vrp` (23 files, E+P sets) | CVRPLIB mirror `github.com/vidalt/CVRPLIB` | `scripts/download_data.py` |
| `data/bks/*.sol` (best-known solutions) | same | same |
| `data/louisville/Louisville-n23.vrp` | real addresses (Dare to Care partner listings, ACM directory, Metro United Way) geocoded with **Nominatim**; road distances from the **OSRM** table API (symmetrised, metres) | `scripts/build_louisville.py` |
| `data/louisville/sites.csv` | names, addresses, lat/lon, **assumed** households/demand (households × 30 lb; `Q = 4,000 lb`) | same |

Documented data caveats (also in `src/experiments/config.py` and the report):

- **E-n30-k3 is excluded** from the suite: its published optimum (534) cannot be
  reproduced from the distributed data under any standard TSPLIB rounding (stored
  BKS routes evaluate to 537/527/538.96); verified against two independent archives.
- **P-n22-k8** shows a *negative* gap (−2.2%): the stored optimum was established with
  exactly 8 vehicles while our solvers use an unrestricted fleet (590 with 9 routes).
- Louisville demands are **realistic assumptions**, not measured data — clearly
  labelled in `data/louisville/README.md` and the report.

## 4. Running everything

From the project root:

```bash
# 1) tests (fast, ~2 s).  NOTE the env var: a system pytest plugin conflicts with pytest 9
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/ -q        # expect: 158 passed

# 2) headline experiment: 22 instances × (CW+2opt + GA with 10 seeds)
python3 scripts/run_benchmark.py --seeds 10     # → results/raw/benchmark_results.csv + ga_history.csv (~40 min)

# 3) parameter sweep: pop × mutation × generations = 27 configs × 5 seeds × 6 instances
python3 scripts/run_sweep.py                    # → results/raw/sweep_results.csv (~25 min)

# 4) real-world Louisville instance
python3 scripts/run_louisville.py               # → results/raw/louisville_results.csv, louisville_routes.txt (~40 s)

# 5) figures for report/slides
python3 scripts/make_figures.py                 # → results/figures/fig_*.png|pdf (~2 min)

# 6) report tables (prints markdown-ready tables)
python3 -m src.experiments.metrics

# 7) rebuild the report PDF (needs pandoc + a LaTeX distribution)
cd report && pandoc report.md -o CSE620_Final_Report.pdf
#    …or compile the standalone Overleaf project (two pdfLaTeX passes):
cd report/overleaf && pdflatex main.tex && pdflatex main.tex         # IEEE format (primary)
cd report/overleaf && pdflatex main_article.tex && pdflatex main_article.tex   # single-column variant
#    …or upload report/overleaf/CSE620_Overleaf.zip directly to Overleaf

# 8) rebuild the slide deck (needs python-pptx)
python3 scripts/build_slides.py                 # → slides/CSE620_Slides.pptx
```

**Parameters.** All live in `src/experiments/config.py`:
headline GA = `pop 200, mutation 0.10, generations 500, elite 2, tournament k=2,
immigrants 5%`, seeds `0..9`; sweep grid = `{50,100,200} × {0.01,0.05,0.10} ×
{100,300,500}`, seeds `0..4`. Changing them there propagates to every script.

## 5. Outputs (sample outputs included)

| file | contents |
|---|---|
| `results/raw/benchmark_results.csv` | 242 rows: one per run — instance, method, seed, cost, gap %, runtime, #routes, feasibility, GA parameters |
| `results/raw/ga_history.csv` | 110,000 rows: per-generation best/mean fitness for every instance × seed (convergence plots) |
| `results/raw/sweep_results.csv` | 810 rows: one per sweep run |
| `results/raw/louisville_results.csv` | CW + GA×10 runs on the real instance |
| `results/raw/louisville_routes.txt` | human-readable route lists with per-route loads |
| `results/raw/*.log` | console transcripts of the experiment runs |
| `results/figures/fig_*.png/pdf` | 6 figures: convergence, gap-vs-n, runtime, sensitivity, Louisville map, flowchart |
| `report/CSE620_Final_Report.pdf` | final report (body ≤ 6 pages; appendix + references extra) |

Headline results: **CW+2opt** mean gap 9.63% (median 7.23%), 0.9 ms/run;
**GA (best of 10 seeds)** mean gap 5.66% (median 5.15%), 13.7 s/run;
GA strictly better on 17/22 instances, equal on 5, worse on 0; **242/242 runs
feasible**; real Louisville instance: 354.9 km (CW) vs 351.6 km (GA), 10 routes.

## 6. Testing

`tests/test_instance.py` (parser, BKS recompute, feasibility, decoder),
`tests/test_solvers.py` (CW determinism/feasibility, 2-opt, OX validity, GA
reproducibility and seed-boundedness) and `tests/test_split.py` (optimal split
dominates greedy decoding; CW-seeded individual decodes to ≤ CW cost).
Run with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` (a system-installed pytest plugin
otherwise conflicts with pytest 9).

## 7. Video

5-minute walkthrough: **[VIDEO LINK — add before submission]**
