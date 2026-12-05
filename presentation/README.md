# Presentation

`presentation.tex` --- a ~30-minute Beamer talk on the project, for an internal
supervisor/lab audience. Minimalist white theme, 16:9, page number in the
bottom-right corner. Plain language, with each idea explained as it appears.

- **22 slides**, paced for about 30 minutes (timing budget on the outline slide).
- **Speaker notes** are attached to every slide via `\note{}`. They are hidden by
  default. To see them, uncomment one line near the top of the file:
  `\setbeameroption{show notes}` (notes on their own pages) or
  `\setbeameroption{show notes on second screen=right}` (for dual-screen tools
  such as `pdfpc`).
- The **IISc logo** is a placeholder box on the title slide. Drop the official
  logo file into this folder and replace the `\iisclogo` command with
  `\includegraphics[height=1.3cm]{iisc-logo.png}` (there is a reminder comment in
  the file).

## Building

Standard Beamer; needs only `graphicx`, `xcolor`, `booktabs`. Figures are in
`figures/` (copied from `../results/figures/`).

```bash
pdflatex presentation
pdflatex presentation      # second pass for the page-number references
```

or `latexmk -pdf presentation.tex`. On Overleaf, upload `presentation.tex` and the
`figures/` folder and set the compiler to pdfLaTeX.
