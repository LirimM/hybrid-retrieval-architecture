# Figure captions

**Figure 1.** Overall A-D answer quality. Combined results use 96 answerable questions from the full 120 and are descriptive; the held-out comparison uses 64 answerable questions from the final 80. Columns overlap. Macro fact F1 gives partial credit; strict success requires every mandatory fact and qualification and all material claims source-correct. The 24/16 negatives are separate populations. No new confidence intervals are introduced.

[PNG](figures/01_overall_answers.png) · [SVG](figures/01_overall_answers.svg)

**Figure 2.** C-D comparison on 52 answerable Kosovo final-test questions. Complete annotated evidence is the prespecified AllEvidence@3000 endpoint, not answer accuracy. Semantic context sufficiency, fact F1 and strict success are separate outcomes. The graph covers selected issues in the source judgments. The primary interval excludes zero; the F1 and strict-success secondary intervals include zero.

[PNG](figures/02_kosovo_contribution.png) · [SVG](figures/02_kosovo_contribution.svg)

**Figure 3.** Original paired D-C intervals on 52 Kosovo questions, in percentage points. The primary uses 42 case-family clusters, 5,000 resamples and seed 20261031. Secondary intervals are descriptive and unadjusted. The shared-source-component sensitivity and remaining conditional endpoints are retained in Table 6. Values and bounds are reused from the finalized analysis without new estimation.

[PNG](figures/03_paired_uncertainty.png) · [SVG](figures/03_paired_uncertainty.svg)

**Figure 4.** All four predefined Kosovo categories, each with 13 questions. All subgroups are shown, including C's higher direct factual F1, D's strongest linked-case/provision result, and zero strict cross-case successes for both. F1 measures partial credit; the other panels count questions. No new subgroup hypothesis test is performed.

[PNG](figures/04_kosovo_categories.png) · [SVG](figures/04_kosovo_categories.svg)

**Figure 5.** Macro fact F1 on 52 Kosovo and 12 constitution answerable final-test questions. D leads the observed Kosovo comparison; C leads the constitution comparison outside the graph's direct domain. All systems can retrieve the same 66-source corpus. These small domain comparisons do not establish universal graph benefit.

[PNG](figures/05_domain_comparison.png) · [SVG](figures/05_domain_comparison.svg)

**Figure 6.** Separate gold-context diagnostic on the same 64 answerable final-test questions as main C/D. The original model/prompt/settings are retained. Approved evidence coverage is guaranteed by construction, but semantic sufficiency and answer synthesis are separately adjudicated. Five accepted context limitations and all emitted-ID failures remain; no new inference or ceiling is claimed. Kosovo-specific results are in Table 12.

[PNG](figures/06_gold_context_diagnostic.png) · [SVG](figures/06_gold_context_diagnostic.svg)

**Figure 7.** Separate operational measurements, with 20 observations per system and model-cold/warm condition. Dots and right ticks show p50 and p95 client times, not statistical uncertainty intervals. Cached prompt/model state and the measured local hardware constrain interpretation. Performance responses are not included in the answer-accuracy population.

[PNG](figures/07_controlled_latency.png) · [SVG](figures/07_controlled_latency.svg)
