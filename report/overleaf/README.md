# The final report (IEEE conference format)

The report lives in this folder as a **standalone LaTeX project** built
on the course-provided IEEE conference template.

## Contents

| file | purpose |
|---|---|
| `main.tex` | report source — all 15 required sections, Appendices A–D, literature/plan/results tables, 3 pseudocode blocks, 6 figures, 12 references |
| `main.pdf` | compiled final report (**7 pages**: body = pages 1–5 ≤ 6, appendices + references = 6–7; 0 overfull boxes) |
| `IEEEtran.cls` | document class (also ships with Overleaf's TeX Live) |
| `figures/` | the 6 report figures (PNG) referenced by `main.tex` |
| `CSE620_Overleaf.zip` | ready-to-upload Overleaf project (`main.tex` + `IEEEtran.cls` + `figures/` at the archive root) |
| `IEEE Conference Template/` | the original course template (`conference_101719.tex`, sample PDF, HOWTO) — kept unmodified for reference |
| `README.md` | this file |

## Upload to Overleaf

1. Go to **overleaf.com → New Project → Upload Project**
2. Choose `CSE620_Overleaf.zip` (or zip this folder yourself: `main.tex`,
   `IEEEtran.cls` and `figures/` must be at the archive root)
3. Overleaf compiles with **pdfLaTeX** (the default menu) — no
   bibliography file is needed; references are `thebibliography`
   entries inside `main.tex`.

Alternative: create a blank project, paste the contents of `main.tex`,
and upload the six PNGs into a `figures/` folder.

## Compile locally

```bash
pdflatex main.tex && pdflatex main.tex   # two passes
```

## Placeholders to replace before submission

- `[TEAM MEMBER 1]`, `[TEAM MEMBER 2]` — IEEE author blocks near the
  top of `main.tex`
- `[Names]` — Time Plan / Team Plan table (Section X, "Time Plan and
  Team Plan")
- `[VIDEO LINK -- add before submission, Dec 9]` — Section XIV, "Link
  to 5 Minutes Video"

Search for `[TEAM`, `[Names]` and `[VIDEO` in `main.tex`.

## Format notes

- Follows `IEEE Conference Template/conference_101719.tex`:
  `\documentclass[conference]{IEEEtran}`, `\IEEEoverridecommandlockouts`,
  `cite`/`graphicx`/`algorithmic` packages, no template sample text.
- All required headings present (Sections I–XV + Appendices A–D +
  References); literature survey, plan tables and pseudocode retained.
- Pseudocode is `verbatim` wrapped to the 52-character IEEE column
  width (Courier 8 pt) — keep edited lines ≤ 52 characters or the
  compile will produce overfull boxes.
- `booktabs` is loaded by `main.tex` (not in the template preamble)
  for the table rules.
