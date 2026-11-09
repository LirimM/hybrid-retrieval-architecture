# Evaluation summary — whole benchmark first

The presentation order now follows the author's preference: **overall results for the complete question set first**, then the held-out baseline comparison, followed by the focused Kosovo KG analysis. Statistical priority is unchanged: the 80-question final test remains primary, and the original confirmatory endpoint remains D-C AllEvidence@3000 on 52 answerable Kosovo questions.

Open [evaluation_summary.md](evaluation_summary.md) for the reframed, thesis-ready summary. It begins with all 120 questions as a descriptive overview, using 96 answerable items and 24 negatives separately. The held-out table immediately follows with its 64/16 denominators. The original primary and complete secondary uncertainty remain in the Kosovo section.

- [All subgroup results](subgroups.md): every split/category/query-style, final and combined domains, negative strata and exact conditional denominators.
- [Retained tables](retained_tables/README.md): all 14 Markdown/LaTeX tables are byte-identical to the finalized v3 presentation.
- [Complete report data](report_data.json): original split/facet metrics, combined populations, uncertainty, oracle and collection/control/performance dictionaries copied without rescoring.
- [Progress addendum](plan_progress_addendum.md) and [validation](validation.json): current writing round and preservation evidence.

Suggested manuscript order: complete-benchmark overview; held-out retrieval versus model-only results; Kosovo-specific KG contribution and uncertainty; all subgroup/domain comparisons; error/abstention/citation measures; controls/oracle; stability and operational cost; validity and limitations. The new order changes no endpoint, denominator, score, label or experiment.

Previous [thesis presentation v3](../thesis_results_v3/README.md), [methods/discussion draft](../thesis_writeup_v1/README.md) and the sealed [reproducibility handoff](../reproducibility_handoff_v1/README.md) remain unchanged. This is a new writing supplement outside the sealed archive. The root progress file remains part of that original snapshot; this round's progress is recorded locally here. Original table identifiers are preserved; adapt manuscript numbering at insertion rather than editing published tables.

Reproduce/verify: `derived/.venv/Scripts/python.exe derived/build_evaluation_summary.py`. Repeating the command verifies the completed version without rewriting. No model service, new generation, new semantic judgment or new inferential test is used.

Next prompt: "Integrate the overall-first evaluation summary into the thesis results chapter, retaining the held-out and KG-domain boundaries, subgroup findings, controls and uncertainty."
