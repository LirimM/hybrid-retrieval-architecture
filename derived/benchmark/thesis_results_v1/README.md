# Held-out results exports v1

This is the original held-out results export. See the [completed evaluation summary](../evaluation_summary_v1/README.md) for the full benchmark and gold-context diagnostic.

A is the LLM alone, B vector RAG, C hybrid retrieval with reranking, and D hybrid retrieval with the reviewed Kosovo KG. This package makes B/C/D gains over A explicit, alongside the separate prespecified C-D comparison. It reads saved certified scores; it does not rerun or relabel a system.

## Open these first

1. [Tables](tables.md): ten thesis tables with counts, units, conditional denominators and limitations.
2. [Figures and captions](figure_captions.md): five scientific figures, 300-dpi PNG and editable vector SVG.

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

## Source data

[Table data](table_data.json), [plot data](figure_data.json) and the [original validation record](validation.json) document the export. The [reproducibility handoff](../reproducibility_handoff_v1/README.md) describes score verification.
