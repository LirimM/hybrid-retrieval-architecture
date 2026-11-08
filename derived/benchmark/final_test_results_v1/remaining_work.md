# Evaluation work remaining outside main final test

Main final-test review and scoring are complete: 320 answers/citations, 192 applicable contexts and 1,037 passage grades. No further main final-test labeling is required by this report.

## Native label inventory

| Run / split | Answers complete / total | Contexts complete / applicable | Relevance complete / total |
|---|---:|---:|---:|
| [main / development](../final_experiment_v1/reviews/main/development/) | 0/80 | 0/48 | 0/269 |
| [main / final_test](../final_experiment_v1/reviews/main/final_test/) | 320/320 | 192/192 | 1037/1037 |
| [main / pilot](../final_experiment_v1/reviews/main/pilot/) | 0/80 | 0/48 | 0/299 |
| [repeat_1 / final_test](../final_experiment_v1/reviews/repeat_1/final_test/) | 0/80 | 0/54 | 0/284 |
| [repeat_2 / final_test](../final_experiment_v1/reviews/repeat_2/final_test/) | 0/80 | 0/54 | 0/284 |
| [repeat_3 / final_test](../final_experiment_v1/reviews/repeat_3/final_test/) | 0/80 | 0/54 | 0/284 |

Unreviewed labels remain pending, not zero. Main pilot/development together still need 160 answer reviews, 96 context reviews and 568 pooled grades for a fully adjudicated 120-question main-run report.

## Repeats, controls and performance

- The three repeat bundles have 80 responses each over the same 20 prespecified questions. Their native semantic labels remain pending. Exact prose/context agreement across the four runs has already been measured separately; it is not accuracy and does not increase independent sample size. Check whether verified identical cases can reuse adjudications with explicit binding/provenance before requesting duplicate manual reviews.
- Gold-context oracle prose remains unscored: 16 pilot, 16 development and 64 final-test answers (96 total). Use the [original oracle answers](../final_experiment_summary_v1/oracle_answers.md) and raw locked control records for a separate source-based diagnostic review.
- The other 480 control requests are retrieval-only; no generated-answer labels apply. The 24 negative gold-context requests also have no generated answer. Their mechanical retrieval results are already measured.
- All 160 controlled-performance measurements are collected, with cold/warm client/API/generation timings and sampled deployment memory. This phase needs no extra accuracy review unless a separately declared diagnostic requires it.

## Next work

Prepare a consolidated pilot/development review handoff using the existing packets; keep it separate from the completed held-out results. Identify any repeat-label reuse that can be justified by exact answer/context/citation equivalence and explicit provenance. Keep genuinely new oracle or exploratory judgments pending for source review. Produce thesis tables/figures from the completed final-test outputs now; do not tune the frozen systems on these results.

Next prompt: "Prepare the remaining pilot/development and oracle evaluation handoff, identify whether identical repeats can reuse approved judgments with explicit provenance, and show me only the new manual judgments still needed."
