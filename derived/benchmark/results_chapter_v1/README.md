# Results chapter package v1

Open [chapter.md](chapter.md) for the concise overall-first results chapter, with seven embedded figures and selected core tables. The full 120-question descriptive overview comes first, followed by the held-out 80, the Kosovo primary comparison, all subgroup findings, controls/diagnostics and operational measurements.

- [All 16 tables](tables.md), individual Markdown/LaTeX files in `tables/`, and [LaTeX table inputs](tables.tex).
- Seven figures, each in 300-dpi PNG and text-preserving SVG, with consistent A/B/C/D colours, typography and zero-based percentage scales; [captions](figure_captions.md).
- [Appendix/source index](appendix.md), [table data](table_data.json), [figure data](figure_data.json), [source metrics](source_data.json) and [verification](validation.json).
- [Metric guide](metric_guide.md) and [progress addendum](plan_progress_addendum.md).

For the thesis, insert the chapter text, choose the appropriate figure format, and align chapter/table/figure numbering to the institutional template. The main chapter links the detailed tables rather than repeating every statistic in prose. All 14 previously finalized tables retain their metric cells; two additional descriptive tables collect the whole benchmark and all four Kosovo categories. Existing reports, accepted labels and the original reproducibility archive remain unchanged.

Reproduce/verify from the repository root: `derived/.venv/Scripts/python.exe derived/build_results_chapter.py`. Existing publications are verified without rewriting. A first figure build uses the existing pinned reporting dependencies and never runs model services or rescoring. The final Word/LaTeX layout and LaTeX compilation remain manuscript tasks.

Next prompt: "Integrate this results chapter into my thesis template, aligning chapter numbering, tables, figures, captions and bibliography without changing the results or reporting boundaries."
