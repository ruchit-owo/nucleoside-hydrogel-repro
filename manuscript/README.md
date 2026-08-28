# Manuscript

`manuscript.tex` — the write-up of the reproduction and re-analysis. The
references are embedded in the file (a `thebibliography` block), so no external
bibliography file and no bibtex step are needed.
`refs.bib` — the source bibliography, kept for reference only; the compiled
manuscript does not use it.
`figures/` — the figures, copied from `../results/figures/` as PDFs.

## Building

Only `manuscript.tex` and the `figures/` folder are needed. The preamble uses
standard packages (`graphicx`, `booktabs`, `amsmath`, `hyperref`, `microtype`,
`geometry`), and citations resolve in a single pass:

```bash
pdflatex manuscript
```

`latexmk -pdf manuscript.tex` also works. On Overleaf, upload `manuscript.tex`
and the `figures/` folder and compile.

No LaTeX toolchain was installed where this was written, so the source has not
been compiled here; it was checked for balanced environments and braces,
resolved cross-references, defined citations, and consistent table columns. If a
figure fails to load, confirm the PDFs in `figures/` are present (regenerate
with the `experiments/0*_figures.py` scripts and re-copy).

## Note before submission

The author line contains a `% TODO` placeholder — complete the full name and
add the affiliation/supervisor details as appropriate. Every numerical value in
the text is drawn from the files in `../results/`; the cross-check script used
during writing is in the project scratchpad.
