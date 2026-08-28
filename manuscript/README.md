# Manuscript

`manuscript.tex` — the write-up of the reproduction and re-analysis.
`refs.bib` — bibliography (natbib / unsrtnat).
`figures/` — the figures, copied from `../results/figures/` as PDFs.

## Building

Requires a LaTeX distribution (TeX Live, MiKTeX) with `natbib`, `siunitx`,
`booktabs`, `graphicx`, `hyperref`, `microtype` — all standard.

```bash
pdflatex manuscript
bibtex manuscript
pdflatex manuscript
pdflatex manuscript
```

or, if `latexmk` is available:

```bash
latexmk -pdf manuscript.tex
```

No LaTeX toolchain was installed in the environment where this was written, so
the source has not been compiled here; it has been checked for balanced
environments and braces, resolved cross-references, defined citations, and
consistent table columns. If a figure fails to load, confirm the PDFs in
`figures/` are present (regenerate them with the `experiments/0*_figures.py`
scripts and re-copy).

The easiest route without a local install is to upload this folder to Overleaf.

## Note before submission

The author line contains a `% TODO` placeholder — complete the full name and
add the affiliation/supervisor details as appropriate. Every numerical value in
the text is drawn from the files in `../results/`; the cross-check script used
during writing is in the project scratchpad.
