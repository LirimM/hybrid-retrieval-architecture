# Thesis figure order

**Figure 1.** Knowledge graph domain evaluation on 52 answerable Kosovo questions. Complete evidence is the prespecified AllEvidence@3000 endpoint; sufficient context, macro fact F1 and strict success are secondary. The primary paired interval excludes zero; answer-F1 and strict-success intervals include zero. Improved evidence retrieval translates into smaller answer-quality gains. All axes start at zero and use the same 0-100% scale.

[PNG](figures/01_kosovo_cd_overview.png) | [SVG](figures/01_kosovo_cd_overview.svg)

**Figure 2.** Prespecified D-C complete-evidence effect and descriptive secondary effects on answerable Kosovo questions. All axes use percentage points. Intervals are the existing paired case-family cluster bootstrap; conditional pair counts are shown. Intervals spanning zero do not establish an improvement for that metric. nDCG, with a different raw scale, is reported in Table 2.

[PNG](figures/02_kosovo_paired_effects.png) | [SVG](figures/02_kosovo_paired_effects.svg)

**Figure 3.** Main final-test answer quality. Fact F1 and strict success cover the same 64 answerable questions per system; corpus-relative abstention covers 16 separate negative questions. All F1 values are macro means. Bars show observed scores without confidence intervals.

[PNG](figures/03_answers_vs_llm.png) | [SVG](figures/03_answers_vs_llm.svg)

**Figure 4.** Retrieval and final-context quality for B-D on all 64 answerable questions. nDCG uses the graded pooled relevance judgments. Evidence coverage and semantic sufficiency have separate definitions. The mixed-domain population is descriptive and does not replace the 52-question primary endpoint.

[PNG](figures/04_overall_retrieval.png) | [SVG](figures/04_overall_retrieval.svg)

**Figure 5.** Macro fact F1 by source domain. Kosovo has 52 answerable questions; constitutions have 12. D has the highest observed Kosovo F1, while C has the highest observed constitution F1. No new subgroup significance tests are implied.

[PNG](figures/05_domain_results.png) | [SVG](figures/05_domain_results.svg)

**Figure 6.** Controlled client-elapsed latency, with n=20 questions in each system-condition cell. Dots show medians and right ticks show 95th percentiles, not confidence limits. Measured deployment and caching conditions are held separate from the final-test accuracy population.

[PNG](figures/06_latency.png) | [SVG](figures/06_latency.svg)

**Figure 7.** Separate reference-fed diagnostic on matched Kosovo (52) and all answerable final-test questions (64). Rows overlap. C and D use their saved main outputs; gold-context outputs use supplied reference sets under the locked generator/prompt. All panels share a zero-based percentage scale. No oracle uncertainty or new inferential comparison is introduced. Semantic context coverage and strict answer success differ; five approved source-coverage limitations and citation-ID failures remain.

[PNG](figures/07_gold_context_diagnostic.png) | [SVG](figures/07_gold_context_diagnostic.svg)
