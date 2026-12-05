# Study companion

`study-guide.tex` --- a from-scratch learning companion to the whole project:
the chemistry, the machine learning, the statistics, the code, and every figure,
built up with intuitions and analogies. Written for self-study, assuming no prior
machine learning.

## Building

Needs a LaTeX distribution with `tcolorbox`, `listings`, `enumitem`, `graphicx`,
`amsmath`, `hyperref` --- all standard on TeX Live / MiKTeX / Overleaf. The seven
figures live in `figures/` (copied from `../results/figures/`).

```bash
pdflatex study-guide
pdflatex study-guide      # second pass resolves the table of contents and refs
```

or `latexmk -pdf study-guide.tex`. On Overleaf, upload `study-guide.tex` and the
`figures/` folder.

Two passes are needed so the table of contents and cross-references settle. No
bibliography step is required.
