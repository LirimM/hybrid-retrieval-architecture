# Thesis results package

**Main final-test evaluation and presentation: complete. Full 120-question exploratory/oracle/repeat semantic closeout: pending.**

A is the LLM alone, B vector RAG, C hybrid retrieval with reranking, and D hybrid retrieval with the reviewed Kosovo KG. This package makes B/C/D gains over A explicit, alongside the separate prespecified C-D comparison. It reads saved certified scores; it does not rerun or relabel a system.

## Open these first

1. [Tables](tables.md): ten thesis tables with counts, units, conditional denominators and limitations.
2. [Figures and captions](figure_captions.md): five scientific figures, 300-dpi PNG and editable vector SVG.
3. [Results prose](results_draft.md): source-linked draft for thesis integration.
4. [Closure checklist](closure_checklist.md): completed work, remaining manual judgments and technical closeout.

## Observed baseline improvements

- B versus A: macro fact F1 +40.55 percentage points; strictly successful answers 11/64 versus 0/64; required facts recovered 96/239 versus 11/239.
- C versus A: macro fact F1 +50.88 percentage points; strictly successful answers 13/64 versus 0/64; required facts recovered 120/239 versus 11/239.
- D versus A: macro fact F1 +53.51 percentage points; strictly successful answers 15/64 versus 0/64; required facts recovered 128/239 versus 11/239.

These differences use the same 64 answerable held-out questions and are descriptive; no new baseline significance tests were added. Retrieval/citation/grounding scores for A are N/A, not zero.

## Figures

### Figure 1

![Figure 1](figures/01_answers_vs_llm.png)

Main final-test answer quality. Fact F1 and strict success cover the same 64 answerable questions per system; corpus-relative abstention covers 16 separate negative questions. All F1 values are macro means. Bars show observed scores without confidence intervals.

### Figure 2

![Figure 2](figures/02_retrieval.png)

Retrieval and final-context quality for B-D on all 64 answerable questions. nDCG uses the graded pooled relevance judgments. Evidence coverage and semantic sufficiency have separate definitions. The mixed-domain population is descriptive and does not replace the 52-question primary endpoint.

### Figure 3

![Figure 3](figures/03_kosovo_paired_effects.png)

Prespecified D-C complete-evidence effect and descriptive secondary effects on answerable Kosovo questions. All axes use percentage points. Intervals are the existing paired case-family cluster bootstrap; conditional pair counts are shown. Intervals spanning zero do not establish an improvement for that metric. nDCG, with a different raw scale, is reported in Table 7.

### Figure 4

![Figure 4](figures/04_latency.png)

Controlled client-elapsed latency, with n=20 questions in each system-condition cell. Dots show medians and right ticks show 95th percentiles, not confidence limits. Measured deployment and caching conditions are held separate from the final-test accuracy population.

### Figure 5

![Figure 5](figures/05_domain_results.png)

Macro fact F1 by source domain. Kosovo has 52 answerable questions; constitutions have 12. D has the highest observed Kosovo F1, while C has the highest observed constitution F1. No new subgroup significance tests are implied.

## Export and reproduction

Markdown tables can be copied into documents. SVG figures preserve vector text and lines. [tables.tex](tables.tex) includes the ten LaTeX fragments; load `booktabs` and `graphicx`. Compile from this package folder or adjust input paths. The wide appendix tables use linewidth scaling; choose final thesis placement and font size during document integration.

From the repository root, install plotting-only dependencies into the isolated ignored folder if absent:

```powershell
& derived/.venv/Scripts/python.exe -m pip install --no-deps --target derived/artifacts/reporting_dependencies_v1 -r derived/requirements-reporting.txt
& derived/.venv/Scripts/python.exe derived/build_thesis_results.py
```

The existing experiment environment supplies its already installed numpy, Pillow, packaging, pyparsing, dateutil and six; their actual versions are recorded in [validation.json](validation.json). No package is installed into the frozen environment. The builder refuses changed certified inputs under this output version; use a new version after any new adjudication. Tables use full-precision source values and round only for display. [Table data](table_data.json), [plot inputs](figure_data.json) and [validation](validation.json) retain provenance. Only existing paired confidence intervals are displayed; no new hypothesis, metric or weighted overall score was introduced.
