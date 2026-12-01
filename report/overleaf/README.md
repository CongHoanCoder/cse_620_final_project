# Overleaf version of the final report

This folder is a **standalone LaTeX project** — the same report as
`../report.md`, hand-written as clean, editable LaTeX instead of
pandoc-generated source.

## Contents

| file | purpose |
|---|---|
| `main.tex` | the complete report (all sections, tables, pseudocode, figures) |
| `figures/` | the 6 report figures (PNG) referenced by `main.tex` |
| `main.pdf` | locally compiled reference PDF (9 pages: body = pages 1–6, appendix = 7–9) |
| `CSE620_Overleaf.zip` | ready-to-upload Overleaf project (main.tex + figures/) |

## Upload to Overleaf

1. Go to **overleaf.com → New Project → Upload Project**
2. Choose `CSE620_Overleaf.zip` (or zip this folder yourself: `main.tex`
   and `figures/` must be at the archive root)
3. Overleaf compiles with **pdfLaTeX** (the default menu) — no extra
   packages or bibliography file are needed; everything is standard
   TeX Live.

Alternative: create a blank project, paste the contents of `main.tex`,
and upload the six PNGs into a `figures/` folder.

## Compile locally

```bash
pdflatex main.tex && pdflatex main.tex   # two passes (longtable + hyperref)
```

## Placeholders to replace before submission

- `[TEAM MEMBER 1]`, `[TEAM MEMBER 2]` — title block (top of `main.tex`)
  and PDF metadata (`\hypersetup{pdfauthor=...}`)
- `[Names]` — Time Plan / Team Plan table (Section 10)
- `[VIDEO LINK -- add before submission, Dec 9]` — Section 14

Search for `[TEAM` and `[Names]` and `[VIDEO` in `main.tex`.

## Fidelity notes

The LaTeX build was verified against the pandoc build
(`../CSE620_Final_Report.pdf`): same 9-page structure (body ends on
page 6, appendix starts page 7), identical figure numbering
(Figures 1–6), and 99.2% character-level text equality. Two deliberate
differences:

- the references render `française` correctly (the pandoc build printed
  the raw macro `fran\c{c}aise`);
- one figure floats to the top of its page instead of the bottom
  (cosmetic only).
