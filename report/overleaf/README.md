# Overleaf version of the final report

This folder holds the report as a **standalone LaTeX project**, in two
variants of the same content:

| variant | file | format |
|---|---|---|
| **IEEE (primary)** | `main.tex` | `IEEEtran` conference class — two-column, abstract, IEEEkeywords, IEEE author blocks, `thebibliography` references (built from the course-provided `IEEE Conference Template/`) |
| article (reference) | `main_article.tex` | single-column `article`-style layout (the original pandoc-parity build) |

## Contents

| file | purpose |
|---|---|
| `main.tex` | **IEEE-format** complete report (all 15 sections, 4 appendices, literature/plan/results tables, 3 pseudocode blocks, 6 figures, 12 references) |
| `main.pdf` | locally compiled IEEE PDF (**7 pages**: body = pages 1–5, appendices + references = 6–7; 0 overfull boxes) |
| `IEEEtran.cls` | document class used by `main.tex` (also ships with Overleaf's TeX Live) |
| `figures/` | the 6 report figures (PNG) referenced by both variants |
| `main_article.tex` / `main_article.pdf` | single-column variant (9 pages: body 1–6, appendix 7–9) |
| `IEEE Conference Template/` | the original course template (`conference_101719.tex`, sample PDF, HOWTO) — kept unmodified for reference |
| `CSE620_Overleaf.zip` | ready-to-upload Overleaf project for the **IEEE** version (`main.tex` + `IEEEtran.cls` + `figures/` at the archive root) |
| `CSE620_Overleaf_article.zip` | the same for the single-column variant (`main_article.tex` + `figures/`) |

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
pdflatex main.tex && pdflatex main.tex   # IEEE version, two passes
# or
pdflatex main_article.tex && pdflatex main_article.tex
```

## Placeholders to replace before submission

- `[TEAM MEMBER 1]`, `[TEAM MEMBER 2]` — IEEE author blocks near the
  top of `main.tex` (article variant: title block + `\hypersetup`)
- `[Names]` — Time Plan / Team Plan table (Section X, "Time Plan and
  Team Plan")
- `[VIDEO LINK -- add before submission, Dec 9]` — Section XIV, "Link
  to 5 Minutes Video"

Search for `[TEAM`, `[Names]` and `[VIDEO` in `main.tex`.

## Format notes (IEEE variant)

- Follows `IEEE Conference Template/conference_101719.tex`:
  `\documentclass[conference]{IEEEtran}`, `\IEEEoverridecommandlockouts`,
  `cite`/`graphicx`/`algorithmic` packages, no template sample text.
- All required headings present (Sections I–XV + Appendices A–D +
  References), literature survey, plan tables, and pseudocode retained.
- Pseudocode is `verbatim` wrapped to the 52-character IEEE column
  width (Courier 8 pt) — edit lines longer than 52 chars with care or
  the compile will produce overfull boxes.
- `booktabs` is loaded by `main.tex` (not in the template preamble)
  for the table rules.

## Fidelity notes (article variant)

The article build was verified against the pandoc build
(`../CSE620_Final_Report.pdf`): same 9-page structure (body ends on
page 6, appendix starts page 7), identical figure numbering
(Figures 1–6), and 99.2% character-level text equality. Two deliberate
differences:

- the references render `française` correctly (the pandoc build printed
  the raw macro `fran\c{c}aise`);
- one figure floats to the top of its page instead of the bottom
  (cosmetic only).
