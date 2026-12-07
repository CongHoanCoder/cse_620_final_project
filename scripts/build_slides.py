#!/usr/bin/env python3
"""Build the final presentation deck (<= 16 slides, all fonts >= 20 pt).

Output: slides/CSE620_Slides.pptx   (16:9)

Usage (from the project root):  python scripts/build_slides.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

FIG = ROOT / "results" / "figures"
OUT_DIR = ROOT / "slides"
OUT_DIR.mkdir(exist_ok=True)

TITLE_FONT = 30
BODY_FONT = 20
CAP_FONT = 20

DARK = RGBColor(0x1F, 0x3B, 0x5C)
ACCENT = RGBColor(0x1F, 0x77, 0xB4)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def _tb(slide, left, top, width, height):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    return tf


def title_slide() -> None:
    s = prs.slides.add_slide(BLANK)
    tf = _tb(s, 0.7, 1.5, 12.0, 2.6)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = ("Solving the Capacitated Vehicle Routing Problem\n"
              "for Food-Bank Last-Mile Deliveries")
    r.font.size = Pt(TITLE_FONT + 6)
    r.font.bold = True
    r.font.color.rgb = DARK
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = "\nClarke-Wright + 2-opt  vs.  a Genetic Algorithm"
    r2.font.size = Pt(TITLE_FONT)
    r2.font.color.rgb = ACCENT

    tf2 = _tb(s, 0.7, 4.6, 12.0, 2.2)
    for line, bold in [
        ("Cong Hoan Nguyen · Anesa Hozdic", True),
        ("c0nguy10@louisville.edu · a0hozd01@louisville.edu", False),
        ("CSE 620: Combinatorial Optimization", False),
        ("University of Louisville — Fall 2026", False),
    ]:
        p = tf2.add_paragraph()
        r = p.add_run()
        r.text = line
        r.font.size = Pt(BODY_FONT + 4)
        r.font.bold = bold
        r.font.color.rgb = DARK if bold else RGBColor(0x44, 0x44, 0x44)


def bullets_slide(title: str, bullets: list[str], font: int = BODY_FONT,
                  sub: str | None = None) -> None:
    s = prs.slides.add_slide(BLANK)
    tf = _tb(s, 0.55, 0.3, 12.3, 1.0)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(TITLE_FONT)
    r.font.bold = True
    r.font.color.rgb = DARK

    tf2 = _tb(s, 0.55, 1.35, 12.3, 5.7)
    first = True
    for text in bullets:
        p = tf2.paragraphs[0] if first else tf2.add_paragraph()
        first = False
        p.level = 0
        r = p.add_run()
        r.text = text
        r.font.size = Pt(font)
        r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        p.space_after = Pt(8)
    if sub:
        p = tf2.add_paragraph()
        r = p.add_run()
        r.text = sub
        r.font.size = Pt(font)
        r.font.italic = True
        r.font.color.rgb = ACCENT


def picture_slide(title: str, image: str, caption: str, width_in: float,
                  top_in: float = 1.25) -> None:
    s = prs.slides.add_slide(BLANK)
    tf = _tb(s, 0.55, 0.25, 12.3, 0.9)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(TITLE_FONT)
    r.font.bold = True
    r.font.color.rgb = DARK
    s.shapes.add_picture(str(FIG / image), Inches((13.333 - width_in) / 2),
                         Inches(top_in), width=Inches(width_in))
    tf2 = _tb(s, 0.55, 6.85, 12.3, 0.55)
    p = tf2.paragraphs[0]
    r = p.add_run()
    r.text = caption
    r.font.size = Pt(CAP_FONT)
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def code_slide(title: str, code: str, note: str | None = None) -> None:
    """Pseudocode slide: monospace block, still >= 20 pt."""
    s = prs.slides.add_slide(BLANK)
    tf = _tb(s, 0.55, 0.25, 12.3, 0.9)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(TITLE_FONT)
    r.font.bold = True
    r.font.color.rgb = DARK

    tf2 = _tb(s, 0.55, 1.2, 12.3, 5.6)
    p = tf2.paragraphs[0]
    r = p.add_run()
    r.text = code
    r.font.name = "Consolas"
    r.font.size = Pt(BODY_FONT)
    r.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    if note:
        p2 = tf2.add_paragraph()
        r2 = p2.add_run()
        r2.text = "\n" + note
        r2.font.size = Pt(BODY_FONT)
        r2.font.italic = True
        r2.font.color.rgb = ACCENT


# ---------------------------------------------------------------- slide 1
title_slide()

# ---------------------------------------------------------------- slide 2
bullets_slide("The Problem: Capacitated Vehicle Routing (CVRP)", [
    "• One depot (food-bank warehouse), n customers (pantries), demands qᵢ, capacity Q",
    "• Find depot→depot routes covering every customer exactly once, load ≤ Q per route",
    "• Minimise total driving distance  →  NP-hard; search space ≥ (n−1)!/2 (contains TSP)",
    "• Why it matters: Dare to Care (Louisville) coordinates ~300 partner food sites",
    "• Difficulties: coupled clustering + sequencing; greedy merges are irrevocable; GA loses diversity without care",
    "• Related problems: TSP (no capacity), bin packing (no routing), m-TSP, VRPTW, location-routing",
])

# ---------------------------------------------------------------- slide 3
bullets_slide("Problem Instances We Solve", [
    "• 22 public benchmark instances (CVRPLIB): full E set + size-stratified P set",
    "   – 12 to 100 customers, capacities 200–2000, published best-known solutions (BKS)",
    "   – E-n30-k3 EXCLUDED: published optimum 534 unreproducible from the data (data bug)",
    "   – P-n22-k8: negative gap −2.2% — BKS fixed to 8 vehicles, our fleet is unrestricted",
    "• 1 real-world instance: Louisville-n23 = Dare to Care depot + 22 real pantry sites",
    "   – addresses geocoded (Nominatim/OSM), road distances from OSRM (metres, symmetrised)",
    "   – ASSUMED demand: households/week × 30 lb; Q = 4,000 lb; total 33,300 lb → ≥10 routes",
    "• Metric: optimality gap = 100 × (cost − BKS) / BKS, plus runtime & feasibility rate",
])

# ---------------------------------------------------------------- slide 4
bullets_slide("Optimisation Formulation", [
    "• Variables: set of ordered routes R₁…Rₘ  (equivalently binary arcs xᵢⱼ = i→j consecutive)",
    "• minimise   Σₖ Σ_{i,j ∈ Rₖ ∪ {0}} dᵢⱼ xᵢⱼ",
    "• s.t.  coverage: every customer in exactly one route",
    "         capacity: Σ_{i∈Rₖ} qᵢ ≤ Q   for every route k",
    "         each route starts & ends at the depot (subtour elimination)",
    "• Unrestricted fleet: number of routes is implied by the capacity constraint",
    "• Search space: permutations n! × capacity-feasible segmentations — super-exponential",
    "   structure = (a) which customers share a vehicle  +  (b) visiting order per vehicle",
])

# ---------------------------------------------------------------- slide 5
picture_slide("Two Methods, One Pipeline", "fig_flowchart.png",
              "Method A (classical): CW savings + 2-opt · Method B (metaheuristic): GA with optimal-split fitness",
              width_in=8.6, top_in=1.15)

# ---------------------------------------------------------------- slide 6
code_slide("Method A — Clarke-Wright Savings + 2-opt (pseudocode)", """\
S(i,j) ← d(0,i) + d(0,j) − d(i,j)  for all i<j       O(n²)
sort S by saving, descending (ties: i, j)          O(n² log n)
for (s, i, j) in S:                 // IRREVOCABLE greedy merge
    if i, j in different routes AND i, j sit at the
       endpoints of their routes AND load(A)+load(B)
       ≤ Q:                         // capacity feasibility check
          orient so i ends A, j starts B;  route ← A ++ B
// 2-opt MOVE OPERATOR (per route v0..vm-1):
//   pick i < j ;  a = pred(vᵢ), b = succ(vⱼ)
//   Δ = d[a][vⱼ] + d[vᵢ][b] − d[a][vᵢ] − d[vⱼ][b]     O(1)
//   if Δ < 0: reverse segment vᵢ..vⱼ   (stays inside one
//   route ⇒ coverage & capacity always preserved)
// first-improvement; restart scan after each accepted move;
// sweep all routes until a full sweep finds no gain""",
      note="Greedy components: savings ranking, endpoint-only merges, capacity test; deterministic — no seed needed.")

# ---------------------------------------------------------------- slide 7
code_slide("Method B — Genetic Algorithm (pseudocode)", """\
ENCODING: permutation π of the n customers (order-based)
INITIALISE: pop[0] ← CW+2opt order (seed)
            pop[1..P−1] ← random permutations
for gen = 1…G:
    keep the elite = 2 best individuals unchanged   // elitism
    repeat until P − elite − immigrant slots are filled:
        p1, p2 ← tournament_select(fitness, k=2)    // select
        c ← OX(p1, p2)     // crossover: copy a random slice
                           // of p1, complete with p2's order
        with probability pₘ: c ← swap(c)   // mutation: swap
                           // two chromosome positions
        fitness(c) ← SplitDP(c)           // decoder (next slide)
    replace worst slots with 5% random immigrants  // diversify
RETURN the best individual over all generations""",
      note="Fitness = total distance of the capacity-feasible split that is OPTIMAL for that order.")

# ---------------------------------------------------------------- slide 8
code_slide("GA Fitness: Optimal-Split Decoder (dynamic programming)", """\
goal: split permutation π into consecutive blocks of
demand ≤ Q with MINIMUM total distance for that order:
    P[·] ← prefix sums of demands;  DP[0] ← 0
    for j = 1…n:          // feasible starts i: P[j]−P[i] ≤ Q
        DP[j] ← min over i ∈ [lo(j), j−1] of
                DP[i] + cost(block i..j−1)
        // block cost extended one customer at a time — O(1)
        // extra per customer (two-pointer lo(j))
    backtrack the argmins → optimal routes of π
    cost: O(n·L),  L = longest capacity-feasible block
why: greedy decoding threw away good splits (a CW order
decoded WORSE than CW itself); with the optimal split the
CW-seeded individual is never worse than CW itself.""",
      note="Validated: split ≤ greedy on 30/30 random orders per instance; seed decodes exactly to CW cost.")

# ---------------------------------------------------------------- slide 9
bullets_slide("Complexity & Relation to Class Methods", [
    "• Input size N = Θ(n²) numbers (distance matrix + demands); parameter = n",
    "• CW: O(n² log n) time (sort the n² savings), O(n²) space — measured fit≈ n^1.9",
    "• 2-opt: O(n²) Δ-evaluations per sweep; strictly decreasing integer costs ⇒ terminates",
    "• GA: O(G·P·n·L) worst O(G·P·n²); measured ≈ n^1.25 (capacity keeps L ≪ n), ~15,500 evals/s",
    "• Classification (Blum & Roli): A = canonical GREEDY construction + TRAJECTORY local search,",
    "   memory-less, deterministic · B = canonical POPULATION-based evolutionary metaheuristic,",
    "   stochastic, memory = population + elite archive (not memetic — no local search inside)",
    "• vs class: same GA skeleton (selection/crossover/mutation/replacement); split decoder &",
    "   CW seeding are flagged, problem-specific decoding steps (hybrid → future work)",
])

# ---------------------------------------------------------------- slide 10
bullets_slide("Experimental Methodology (reproducible)", [
    "• GA headline: P = 200, mutation = 0.10, G = 500, elite 2, tournament k = 2, immigrants 5%,",
    "   10 seeds per instance · CW deterministic (1 run) → 242 runs, all counted",
    "• Sweep: {50,100,200} × {0.01,0.05,0.10} × {100,300,500} × 5 seeds × 6 instances = 810 runs",
    "• Metrics: total distance, gap vs BKS, runtime (perf_counter), feasibility rate,",
    "   GA convergence (best & mean per generation), seed mean/std",
    "• Environment: Python 3.10, numpy/pandas/scipy/matplotlib; Threadripper PRO 7955WX, 30 GB",
    "• Reproduce: run_benchmark.py · run_sweep.py · run_louisville.py · make_figures.py ·",
    "   PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/ -q   → 158 tests pass",
])

# ---------------------------------------------------------------- slide 11
s = prs.slides.add_slide(BLANK)
tf = _tb(s, 0.55, 0.25, 12.3, 0.9)
p = tf.paragraphs[0]
r = p.add_run()
r.text = "Results: Solution Quality (22 instances, 242 runs)"
r.font.size = Pt(TITLE_FONT)
r.font.bold = True
r.font.color.rgb = DARK
rows, cols = 4, 5
tbl = s.shapes.add_table(rows, cols, Inches(0.55), Inches(1.25),
                         Inches(12.2), Inches(1.9)).table
data = [
    ["Method", "mean gap", "median gap", "max gap", "runtime"],
    ["CW + 2-opt", "9.63 %", "7.23 %", "66.75 %", "0.9 ms"],
    ["GA best of 10", "5.66 %", "5.15 %", "24.54 %", "13.7 s"],
    ["GA mean of 10", "6.68 %", "6.36 %", "31.03 %", "13.7 s"],
]
for i in range(rows):
    for j in range(cols):
        cell = tbl.cell(i, j)
        cell.text = data[i][j]
        para = cell.text_frame.paragraphs[0]
        para.runs[0].font.size = Pt(20)
        para.runs[0].font.bold = i == 0
        para.runs[0].font.color.rgb = DARK if i == 0 else RGBColor(0x22, 0x22, 0x22)
s.shapes.add_picture(str(FIG / "fig_gap_vs_n.png"), Inches(4.07), Inches(3.25),
                     width=Inches(5.2))
tf2 = _tb(s, 0.55, 6.75, 12.3, 0.6)
p = tf2.paragraphs[0]
r = p.add_run()
r.text = ("GA strictly better on 17/22 instances, equal on 5, worse on 0 — never worse; "
          "hits BKS on 4 instances. Bars = 10-seed range.")
r.font.size = Pt(CAP_FONT)
r.font.color.rgb = ACCENT

# ---------------------------------------------------------------- slide 12
picture_slide("Convergence: Fast Start, Careful Refinement", "fig_convergence.png",
              "Population mean tracks the best (elitism); immigrants keep spread — late steps visible on E-n76-k8; "
              "E-n31 stays hard for BOTH methods", width_in=12.0, top_in=1.35)

# ---------------------------------------------------------------- slide 13
picture_slide("Parameter Sweep: What Actually Matters", "fig_sensitivity.png",
              "Bigger population 4.78→4.15 %, more mutation 4.63→4.37 %, more generations "
              "4.66→4.38 % — best: P=200, pₘ=0.10, G=500 → 3.87 %", width_in=11.0, top_in=1.35)

# ---------------------------------------------------------------- slide 14
picture_slide("Runtime: Accuracy Costs Time", "fig_runtime.png",
              "CW ≈ n^1.9 (theory O(n² log n)), ms-scale · GA ≈ n^1.25, seconds-scale — "
              "+4 % accuracy costs ~15,000× the time", width_in=7.4, top_in=1.3)

# ---------------------------------------------------------------- slide 15
picture_slide("Real-World Instance: Louisville Food Pantries", "fig_louisville.png",
              "CW+2opt 354.9 km / 10 routes vs GA 351.6 km (−0.9 %), 10 seeds, 100 % feasible; "
              "real sites, road distances", width_in=11.4, top_in=1.3)

# ---------------------------------------------------------------- slide 16
bullets_slide("Conclusions, Limitations & Next Steps", [
    "• GA is never worse than the classical baseline: mean gap 5.66 % vs 9.63 %, 100 % feasible",
    "• CW answers in <1 ms — unbeatable for daily re-planning; GA buys ~4 points for ~14 s",
    "• Both struggle on E-n31-k7 (gateway clusters): CW 66.8 % → GA 24.5 %, BKS still far",
    "• Limitations: assumed real-instance demands, symmetrised road matrix, tuned on 6 instances,",
    "   baseline restricted to intra-route 2-opt (no cross-route moves)",
    "• With more time: 2-opt*/Or-opt for CW · memetic GA (2-opt on offspring) · adaptive mutation",
    "• Video (5 min): https://www.youtube.com/watch?v=6k1ZOp-kpg8",
    "• GitHub: https://github.com/CongHoanCoder/cse_620_final_project",
])

out = OUT_DIR / "CSE620_Slides.pptx"
prs.save(out)

# --- guard the hard requirements -----------------------------------------
n = len(prs.slides)
assert n <= 16, f"too many slides: {n}"
for i, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.size and run.font.size < Pt(20):
                        raise AssertionError(
                            f"slide {i}: font {run.font.size.pt} pt < 20 pt: {run.text[:40]!r}"
                        )
print(f"wrote {out.relative_to(ROOT)} — {n} slides, all fonts >= 20 pt")
