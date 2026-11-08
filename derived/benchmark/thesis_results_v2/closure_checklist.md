# Closure checklist

## Completed and ready to report

- Frozen corpus, vector index, reviewed graph, 120 reference/evidence records and A-D configurations.
- All 976 planned generations and 600 control requests collected; no new generation is needed to score saved outputs.
- Main final test: 320 answer/citation reviews, 192 applicable contexts, 1,037 passage grades and all corresponding metrics.
- Primary paired interval and sensitivity analysis; descriptive secondary paired intervals.
- Retrieval controls, exact-output stability, and all 160 cold/warm timing/memory measurements.
- Eleven Markdown/LaTeX tables, six PNG/SVG figures, captions and thesis results prose in this folder.

## Remaining evaluation to close the full declared scope

| Work | Remaining amount | Manual involvement | Why / next action |
|---|---:|---|---|
| Fresh pilot/development semantic scoring | 160 answers/citations, 96 contexts, 568 passage grades | Source judgments still needed | Complete the promised 120-question split-specific report; retain exploratory status |
| Oracle answer diagnostic | 96 answers: 16 pilot, 16 development, 64 final | Correctness/claim judgments still needed | Score saved outputs with approved evidence; supplied evidence does not guarantee a correct answer |
| Repeated-run semantic labels | 240 response templates, 162 applicable contexts, 852 grade slots | Avoid duplicate judgments where equivalence is certified | Bind reused adjudications with explicit source/target provenance and validate; never multiply independent n |
| Consolidated evaluation closeout | One versioned report after the above | Approve any genuinely new reconciled judgments | Keep main, exploratory, repeats, controls and oracle populations separate |

The read-only [repeat-reuse audit](repeat_reuse_audit.json) checked 240 repeat responses; 240 have matching review-relevant inputs, complete source answer labels and matching relevance pools. This is eligibility evidence only. No labels were copied, rebound or marked complete. The native 240 repeat answer rows, 162 context rows and 852 relevance slots remain pending.

A provenance-bound reuse implementation should compare the question/scoring units, answer/abstention/claim/citation payload, ordered E labels and exact source spans/text, relevant ranking and pool identity. Revalidate all source/target bindings and write separate derived labels/receipts rather than overwriting original templates. If any input differs, retain a new review item.

## Thesis work after evaluation closure

1. Integrate the methods and results text, tables and vector figures into the thesis. Match terminology to the frozen protocol.
2. Document corpus selection, English translation limitations, single-author adjudication, pooled relevance, cache/hardware conditions, and the limited topology-specific attribution. Manual curation time is unmeasured; do not invent it.
3. Archive the reproducibility bundle and input/output hash manifest; verify all commands, links, counts and split boundaries.

No additional main final-test review is required. D v2, further tuning, new questions and re-generation are outside this closure path. The 13 unresolved Gazette publication dates and unknown constitution effective dates remain declared source metadata limitations; they do not reopen the already frozen source snapshots or final-test labels.

## Where the next review material already exists

- [Pilot packets](../final_experiment_v1/reviews/main/pilot/) and [development packets](../final_experiment_v1/reviews/main/development/).
- [Saved oracle answers](../final_experiment_summary_v1/oracle_answers.md), with split headings.
- [Main A-D answers](../final_experiment_v1/main_answers.md), preserving pilot/development/final separation.
- [Exact pending-label inventory](../final_test_results_v1/remaining_work.md).

Next prompt: "Prepare the remaining pilot/development and oracle review handoff, implement separately bound reuse for verified identical repeats, and show me only the genuinely new judgments needed. Preserve all frozen systems and original review artifacts."

## Presentation revision

The [v2 presentation](README.md) leads with the Kosovo domain analysis, then the overall 80-question comparison and existing hallucination-related measures. The v1 presentation, all scored inputs and original review labels are preserved. This reordering adds no manual review and changes no result.
