# Remaining work after the 120-question main evaluation

The complete main-run evaluation is closed: 120 questions, 480 A–D answers/citation reviews, 288 applicable context reviews and 1,605 pooled passage grades. This comprises 96 answerable questions and 24 corpus-relative negatives. No further main-run labeling or generation is required.

The [held-out 80-question report](../final_test_results_v1/README.md) remains the primary scientific evaluation. Its old remaining-work inventory is a historical snapshot: pilot/development judgments are now complete in separate approved working labels, while the original native pending templates are preserved.

| Work | Status | Next action |
|---|---|---|
| Main final-test answer/context/citation/relevance metrics | Complete | Retain the original results and primary paired uncertainty. |
| Main pilot/development semantic metrics | Complete | Use the separate split exports for exploratory analysis. |
| Supplementary combined 120-question metrics | Complete | Use as descriptive evidence; keep the 96 answerable and 24 negative denominators separate. |
| Prescribed repeat generation | Collected; native semantic labels pending | Verify exact question, answer, context, citation and relevance-pool equivalence before provenance-bound reuse of approved labels. Do not add repeat responses as independent questions. |
| Oracle answer evaluation | 96 saved answers; semantic review pending | Review the gold-context generations separately to diagnose answer-synthesis limitations. These are 16 pilot, 16 development and 64 final-test answers; they are not new main-run observations. |
| Retrieval-only controls | Mechanical results complete | Integrate the existing control results without inventing answer-correctness scores for retrieval-only requests. |
| Controlled performance | 160 measurements collected | Retain cold/warm sample sizes, timings and memory measurements. No new main accuracy review is needed. |
| Thesis tables/figures and final reproducibility package | Held-out presentation already prepared; supplementary integration remains | Integrate this supplement and remaining diagnostics, keep interpretation proportional to the uncertainty, and preserve source/configuration/output identities. |

The remaining diagnostics do not block using the completed main 120-question comparison. Further system changes, including D v2, remain outside this frozen experiment.

Next-step prompt:

> Verify provenance-bound label reuse for the identical repeat responses, then identify only the new oracle judgments still needed. Preserve all frozen main results and keep diagnostic outputs separate.
