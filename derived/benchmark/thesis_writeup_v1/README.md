# Thesis methods and discussion draft v1

This folder adds thesis-ready evaluation methods and discussion to the completed results package. It is a writing supplement, with no new experiment, metric, label or interpretation promoted to frozen gold. The published [v3 results presentation](../thesis_results_v3/README.md), original reports, accepted labels and [reproducibility archive](../reproducibility_handoff_v1/README.md) remain unchanged.

## Text to use

1. Insert [evaluation_methods.md](evaluation_methods.md) into the evaluation methodology chapter. It covers the actual corpus, systems, benchmark, execution locks, annotation, formulas, paired inference, controls, stability, costs and reproducibility.
2. Use the existing [results_draft.md](../thesis_results_v3/results_draft.md) for the results chapter, with its [14 tables](../thesis_results_v3/tables.md) and [seven figure captions](../thesis_results_v3/figure_captions.md).
3. Insert [discussion.md](discussion.md) after the results. It interprets the Kosovo contribution, oracle bottlenecks, baseline comparisons, controls, negative items, operating costs and validity limits.
4. Merge [references.bib](references.bib) into the thesis bibliography. The Markdown author-year links correspond to `ru2024ragchecker` and `gao2023citations`; convert them to the thesis's citation style. These references motivate the diagnostic separation, not numerical comparability or use of an off-the-shelf evaluator.

Section numbering is deliberately omitted so the text can fit the thesis template. The methods file contains LaTeX mathematics inside Markdown. Check equations, table/figure numbering, terminology and bibliography formatting in the final Word/LaTeX document. No source or answer relabeling is requested by this writing step.

## Reporting boundaries retained

- The 80 final-test questions are the primary scientific report; answerable quality uses 64 and scoped abstention uses 16.
- The original confirmatory contrast is D-C AllEvidence@3000 on 52 answerable Kosovo questions, with its existing uncertainty.
- Pilot/development and the combined 120-question description remain exploratory/descriptive.
- Repeats, oracle and performance retain separate populations. The oracle is reference-fed and not a guaranteed ceiling or replacement for D.
- The graph topology is not isolated as the unique cause. Single-author adjudication with accepted assistance is not independent annotation, and held-out questions are not held-out source documents.
- All numeric claims use finalized artifacts; the stage-loss discussion uses the original final-test diagnostic summary. Possible pipeline improvements are future hypotheses, not demonstrated gains.

[source_map.md](source_map.md) links the sections and principal claims to exact local evidence. [verification.json](verification.json) records source/output hashes and completed checks. The original reproducibility handoff is a sealed snapshot, so these new writing files are outside that archive; it is preserved rather than regenerated. A new writing-stage [plan_progress_addendum.md](plan_progress_addendum.md) records this round without changing its sealed root progress file.

Implementation and evaluation are complete. The remaining step is manuscript integration, document layout and submission. Suggested next prompt: "Integrate the methods, finalized results and discussion into my thesis document, aligning chapter numbering, table/figure references and bibliography while preserving all metrics and limitations."
