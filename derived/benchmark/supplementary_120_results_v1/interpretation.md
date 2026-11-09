# Interpretation of the supplementary 120-question evaluation

All 120 main questions now have completed author-adjudicated A–D answer/citation reviews. The six newly imported pilot/development worksheets add 160 answers, 96 applicable contexts and 568 passage grades. Together with the held-out set, this is 480 answers, 288 applicable contexts and 1,605 relevance judgments. All answers are the original saved outputs; no model was rerun.

The 80 held-out questions remain the primary scientific report. The 40 pilot/development questions and mixed 120-question analysis are supplementary/descriptive; development exposure prevents treating them as additional independent held-out observations.

## Held-out Kosovo primary inference remains unchanged

On the 52 answerable Kosovo final-test questions, complete annotated evidence is C 9/52 versus D 16/52: D−C = 13.46 percentage points (95% paired case-family cluster-bootstrap interval 1.89–25.00). This is a retrieval result, not an answer-accuracy rate. The saved primary comparison and all 320 held-out per-response score records are exactly unchanged.

## Combined Kosovo domain — 76 answerable questions

This combines 52 held-out and 24 pilot/development Kosovo questions. Rates are descriptive.

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Macro fact F1 | 3.8% (n=76) | 44.8% (n=76) | 49.5% (n=76) | 59.7% (n=76) |
| Strict answer success | 0/76 (0.0%) | 12/76 (15.8%) | 12/76 (15.8%) | 14/76 (18.4%) |
| Complete annotated evidence @3000 | N/A | 8/76 (10.5%) | 11/76 (14.5%) | 24/76 (31.6%) |
| Semantically sufficient context | N/A | 20/76 (26.3%) | 26/76 (34.2%) | 37/76 (48.7%) |
| Pooled nDCG@10 | N/A | 0.460 (n=76) | 0.585 (n=76) | 0.715 (n=76) |

## All domains — 96 answerable questions; 24 negatives separate

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Macro fact F1 | 5.9% (n=96) | 48.0% (n=96) | 55.7% (n=96) | 61.1% (n=96) |
| Pooled micro fact F1 | 8.6% | 53.9% | 62.4% | 65.3% |
| Strict answer success | 0/96 (0.0%) | 20/96 (20.8%) | 25/96 (26.0%) | 25/96 (26.0%) |
| Complete annotated evidence @3000 | N/A | 17/96 (17.7%) | 24/96 (25.0%) | 35/96 (36.5%) |
| Semantically sufficient context | N/A | 29/96 (30.2%) | 40/96 (41.7%) | 49/96 (51.0%) |
| Pooled nDCG@10 | N/A | 0.476 (n=96) | 0.657 (n=96) | 0.761 (n=96) |
| Context grounding (conditional macro) | N/A | 65.0% (n=85) | 71.2% (n=90) | 70.2% (n=94) |
| Source-incorrect claim rate (conditional macro) | 61.2% (n=34) | 21.9% (n=85) | 18.9% (n=90) | 22.0% (n=94) |
| Source-unestablished claim rate (conditional macro) | 14.0% (n=34) | 0.8% (n=85) | 1.5% (n=90) | 1.3% (n=94) |
| Citation precision (conditional macro) | N/A | 54.9% (n=96) | 59.4% (n=94) | 54.0% (n=95) |
| Correct scoped abstention — 24 negatives | 6/24 (25.0%) | 6/24 (25.0%) | 4/24 (16.7%) | 6/24 (25.0%) |

D has the highest combined macro fact F1 and evidence/context coverage. C and D tie at 25/96 strict successes. C has slightly higher conditional macro grounding and citation precision, and a lower source-incorrect claim rate. The supplement therefore supports a domain-specific retrieval/fact-coverage advantage, with mixed secondary answer-quality outcomes.

## Constitution comparison — 20 answerable questions

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Macro fact F1 | 13.7% (n=20) | 60.1% (n=20) | 79.4% (n=20) | 66.5% (n=20) |
| Strict answer success | 0/20 (0.0%) | 8/20 (40.0%) | 13/20 (65.0%) | 11/20 (55.0%) |
| Complete annotated evidence @3000 | N/A | 9/20 (45.0%) | 13/20 (65.0%) | 11/20 (55.0%) |

C performs better than D on these combined constitution questions. This population lies outside the focused Kosovo court graph; the results do not establish a universal KG advantage.

## Aggregation and limits

Macro fact F1 averages the per-question F1 values, including answerable abstentions. Micro F1 pools correct/source-checked claims and 317 mandatory fact units before computing precision, recall and F1. A larger micro score is not the same statistic as macro F1. Grounding/error/citation metrics show their conditional sample sizes; answers without material claims or emitted citations do not acquire perfect grounding or citation precision. A has no supplied context, so its grounding/retrieval entries are N/A. Source-incorrect and source-unestablished claims are reported separately; neither equals context-unsupported claims.

The additional labels are source-based proposals explicitly accepted by the thesis author, not a second independent annotation study. Required qualifications and claim granularity remain visible in the approved worksheets and provenance records. No new confirmatory confidence interval or significance claim is created from the mixed 120 questions. The original held-out uncertainty and limitations remain the basis of inference.

## Files and remaining work

- [Split comparison](README.md) and full [metrics including micro counts](metrics.json).
- Per-answer scores: [CSV](per_response.csv), [JSON](per_response.json).
- Separate [pilot](splits/pilot/report.md), [development](splits/development/report.md) and [final-test](splits/final_test/report.md) exports.
- Original readable [all-120 A–D answers](../final_experiment_v1/main_answers.md).
- [Approval and closure](../exploratory_review_v1/closure.md); [remaining work](remaining_work.md).

No further main-120 labeling is needed. Repeat-label reuse and 96 oracle answer reviews remain separate diagnostics; the original controlled-performance and retrieval-control measurements already exist.
