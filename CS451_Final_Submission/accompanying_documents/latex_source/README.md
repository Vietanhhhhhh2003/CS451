# LaTeX Report

This folder contains the standalone CS451 final project report.

## Files
- `main.tex`: main LaTeX report.
- `references.bib`: BibTeX references.
- `README.md`: compile and maintenance notes.

## Compile
Recommended from this folder:

```bash
cd reports
latexmk -pdf main.tex
```

Alternative:

```bash
cd reports
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

Expected output:

```text
reports/main.pdf
```

## Required Tools
- A LaTeX distribution such as TeX Live, MiKTeX, or MacTeX.
- `latexmk` is recommended but not required.
- BibTeX is used for references.

## Diagrams
The report uses TikZ diagrams directly in `main.tex`. No Mermaid renderer is required for the LaTeX report.

## Source-Grounded Maintenance
This report is based on the current repository source and documentation. Update the report if source behavior changes, especially:
- runtime environment variables
- target validation behavior
- command policy behavior
- dry-run or human approval behavior
- logging behavior
- report generation flow

The report must not claim sandboxing, public scanning permission, exploit execution support, CVE enrichment, or guaranteed vulnerability validation unless those features are implemented in source later.
