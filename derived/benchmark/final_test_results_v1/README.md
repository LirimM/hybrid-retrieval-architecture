# Adjudicated main final-test results

All **320 responses**, **192 applicable contexts** and **1,037 relevance grades across 64 pools** are adjudicated. These results use the frozen evaluator, approved 239 atomic units, frozen main-run lock and original saved answers. No answer was regenerated or altered.

The collection-time reports remain unchanged under `final_experiment_v1/metrics/` and `final_experiment_summary_v1/`. Their pending-label status describes that earlier snapshot. This separate version is the current adjudicated main final-test report.

## Primary result: 52 answerable Kosovo questions

C retrieved complete annotated evidence on **9/52 (17.3%)**; D on **16/52 (30.8%)**. D-C is **13.46 percentage points**, 95% case-family cluster-bootstrap interval **[1.89, 25.00]**, 42 clusters, 5,000 paired resamples, seed 20261031. Wins/losses/ties: 9/2/41.

The shared-case connected-component sensitivity uses 25 clusters and gives [3.77, 23.64] points. This is the unchanged prespecified retrieval endpoint, not answer accuracy. It describes this frozen benchmark.

## Answerable final test: all 64 questions

Each cell is a macro mean followed by **scored/population count**. Rates and F1 use a 0-100 scale; nDCG uses 0-1. N/A is not a zero or pending judgment.

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| AllEvidence@3000 | N/A | 17.2% (64/64) | 25.0% (64/64) | 34.4% (64/64) |
| Semantic context sufficient | N/A | 28.1% (64/64) | 42.2% (64/64) | 50.0% (64/64) |
| Pooled nDCG@10 | N/A | 0.539 (64/64) | 0.691 (64/64) | 0.764 (64/64) |
| Strict answer success | 0.0% (64/64) | 17.2% (64/64) | 20.3% (64/64) | 23.4% (64/64) |
| Macro fact F1 | 5.3% (64/64) | 45.8% (64/64) | 56.2% (64/64) | 58.8% (64/64) |
| Macro fact recall | 5.7% (64/64) | 41.1% (64/64) | 52.4% (64/64) | 54.7% (64/64) |
| Macro source-correct claim precision | 8.1% (64/64) | 68.6% (64/64) | 76.2% (64/64) | 76.0% (64/64) |
| Grounded answer success | N/A | 14.1% (64/64) | 18.8% (64/64) | 23.4% (64/64) |

Strict answer success requires all mandatory facts, applicable qualifications, every material claim source-correct, an answered response and valid generator JSON. It is stricter than partial fact F1. Grounded answer success additionally requires every claim to be supported by the supplied context.

## Separate populations

### Kosovo answerable: 52 questions

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| AllEvidence@3000 | N/A | 11.5% (52/52) | 17.3% (52/52) | 30.8% (52/52) |
| Semantic context sufficient | N/A | 25.0% (52/52) | 36.5% (52/52) | 48.1% (52/52) |
| Pooled nDCG@10 | N/A | 0.523 (52/52) | 0.646 (52/52) | 0.734 (52/52) |
| Strict answer success | 0.0% (52/52) | 13.5% (52/52) | 13.5% (52/52) | 19.2% (52/52) |
| Macro fact F1 | 3.7% (52/52) | 42.2% (52/52) | 52.0% (52/52) | 58.3% (52/52) |

### Constitution answerable: 12 questions

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| AllEvidence@3000 | N/A | 41.7% (12/12) | 58.3% (12/12) | 50.0% (12/12) |
| Semantic context sufficient | N/A | 41.7% (12/12) | 66.7% (12/12) | 58.3% (12/12) |
| Pooled nDCG@10 | N/A | 0.607 (12/12) | 0.885 (12/12) | 0.892 (12/12) |
| Strict answer success | 0.0% (12/12) | 33.3% (12/12) | 50.0% (12/12) | 41.7% (12/12) |
| Macro fact F1 | 12.1% (12/12) | 61.4% (12/12) | 73.9% (12/12) | 60.8% (12/12) |

The constitution items are out-of-domain/generalization checks for the focused Kosovo graph. Do not combine the 12 constitution items with the primary 52-question endpoint to redefine the hypothesis.

## Correctness, grounding and citations: answerable items

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Context grounding | N/A | 66.2% (59/64) | 70.5% (63/64) | 74.5% (62/64) |
| Citation precision | N/A | 57.1% (64/64) | 61.4% (62/64) | 58.0% (63/64) |
| Citation coverage | N/A | 61.9% (59/64) | 62.7% (63/64) | 69.6% (62/64) |
| Source-unestablished claim rate | 22.1% (20/64) | 1.1% (59/64) | 2.1% (63/64) | 1.9% (62/64) |
| Incorrect claim rate | 51.9% (20/64) | 24.5% (59/64) | 20.4% (63/64) | 19.7% (62/64) |
| Context-unsupported claim rate | N/A | 33.8% (59/64) | 29.5% (63/64) | 25.5% (62/64) |
| False abstention | 73.4% (64/64) | 20.3% (64/64) | 9.4% (64/64) | 12.5% (64/64) |

Source-unestablished means the frozen sources do not establish the claim; incorrect means conflict with the sources. Context-unsupported means the supplied E passages do not support it. These are separate labels. A has no retrieval, grounding or citation score. Claim-level means omit responses with no material claims; citation precision is N/A with no assessed citation groups, even if a source-correct answer has facts. All sample counts are shown.

## Macro versus micro

Macro weights each question equally. Micro pools correct/material claim counts and correct/required fact counts before taking their ratios. The numerators differ because a response can correctly add facts beyond the mandatory units. Micro F1 is the harmonic mean of pooled precision and recall; macro F1 averages per-question F1. Both are saved by the frozen evaluator.

| System | Correct/required facts | Correct/material claims | Micro precision | Micro recall | Micro F1 |
|---|---:|---:|---:|---:|---:|
| A | 11/239 | 20/67 | 29.9% | 4.6% | 8.0% |
| B | 96/239 | 165/235 | 70.2% | 40.2% | 51.1% |
| C | 120/239 | 186/258 | 72.1% | 50.2% | 59.2% |
| D | 128/239 | 182/233 | 78.1% | 53.6% | 63.5% |

Pooled micro grounding/citation/source-error rates and raw denominators are also in [metrics.json](metrics.json), under `micro_claims` and `micro_answer.counts`. They are not interchangeable with the macro table above.

## Negative questions: 16 corpus-relative items

| System | Correct scoped abstention | Kosovo negatives (12) | Constitution negatives (4) |
|---|---:|---:|---:|
| A | 0/16 (0.0%) | 0/12 (0.0%) | 0/4 (0.0%) |
| B | 5/16 (31.2%) | 2/12 (16.7%) | 3/4 (75.0%) |
| C | 3/16 (18.8%) | 0/12 (0.0%) | 3/4 (75.0%) |
| D | 3/16 (18.8%) | 0/12 (0.0%) | 3/4 (75.0%) |

Negatives have no fact F1 or retrieval-coverage denominator. Correct abstention requires explicit uncertainty with correct corpus-relative scope, satisfied qualifications and no incorrect/unestablished factual addition. A cautious opening accompanied by invented facts does not pass.

## Secondary paired D-C uncertainty: Kosovo answerable only

Descriptive, unadjusted 95% case-family cluster-bootstrap intervals use the same 5,000-resample method/seed as the primary analysis. They do not create extra confirmatory endpoints. Claim/citation metrics use only pairs defined for both systems; exclusions are explicit in [summary.json](summary.json). Rate/F1 differences below are percentage points; nDCG differences are on its raw 0-1 scale.

| Secondary metric | Paired n/52 | C | D | D-C | 95% interval |
|---|---:|---:|---:|---:|---|
| Strict answer success | 52/52 | 13.5% | 19.2% | +5.77 | [-3.78, 15.38] |
| Macro fact F1 | 52/52 | 52.0% | 58.3% | +6.26 | [-0.92, 13.80] |
| Source-unestablished claim rate | 50/52 | 1.0% | 1.3% | +0.26 | [-1.62, 2.01] |
| Semantic context sufficient | 52/52 | 36.5% | 48.1% | +11.54 | [0.00, 24.49] |
| Pooled nDCG@10 | 52/52 | 0.646 | 0.734 | +0.088 | [0.042, 0.145] |
| Context grounding | 50/52 | 67.0% | 71.8% | +4.78 | [-3.54, 13.89] |
| Citation precision | 49/52 | 56.2% | 53.1% | -3.14 | [-12.45, 7.44] |
| Citation coverage | 50/52 | 57.6% | 68.3% | +10.65 | [1.56, 21.47] |
| Grounded answer success | 52/52 | 11.5% | 19.2% | +7.69 | [0.00, 16.36] |

Lower source-unestablished-claim rate is better. Paired conditional claim/citation means can differ from the all-response macro means because their defined populations differ.

## Context versus generation diagnostics

| System | Exact+semantic sufficient | Exact sufficient, semantic insufficient | Exact insufficient, semantic sufficient | Both insufficient | Strict failures with sufficient context |
|---|---:|---:|---:|---:|---:|
| B | 11 | 0 | 7 | 46 | 9 |
| C | 16 | 0 | 11 | 37 | 15 |
| D | 22 | 0 | 10 | 32 | 18 |

All rows cover 64 answerable questions. Exact coverage checks frozen complete span sets; semantic sufficiency can credit alternative evidence. Disagreements do not change the primary gold or score. [Per-response results](per_response.csv) and [structured diagnostics](summary.json) identify cases and staged retrieval observations.

## Interpretation

D has the highest main-test complete-evidence coverage, semantic context sufficiency, pooled ranking quality and macro fact F1. The answer-success difference is much smaller than the retrieval improvement, and strict success remains limited. C has higher macro citation precision on all 64 answerable items; B has the highest correct negative abstention. These are distinct dimensions, not a weighted overall winner.

The primary C-D interval excludes zero on this benchmark. Secondary intervals that include zero do not establish a consistent improvement for that metric. Single-author source-based adjudication, a small domain-specific corpus, and observed pooled relevance limit generalization; assistance during reconciliation is not inter-annotator reliability.

The original retrieval controls also limit a topology-specific claim: final-test complete evidence is D 22/64, flat metadata 21/64 and the structure/citation control 22/64. Those are retrieval controls, not newly adjudicated answer results. The reviewed support membership and context selection may explain benefits; the present results do not isolate ontology topology as the unique cause.

## What remains separate

See [remaining_work.md](remaining_work.md) for the live pending-label inventory. Pilot/development do not enter this held-out estimate, repeated generations do not add independent questions, and oracle answers are a separate diagnostic. Controlled cold/warm timing and memory are already collected and verified in the [collection summary](../final_experiment_summary_v1/README.md#controlled-performance). Their sample size is 20 questions per system/condition, not 64 or 80.

## Files and reproduction

- [metrics.json](metrics.json): frozen evaluator output, all aggregate/category/query-style metrics and counts.
- [per_response.csv](per_response.csv) and [per_response.json](per_response.json): all 320 response scores; JSON retains staged evidence and claim-count diagnostics.
- [summary.json](summary.json): separated populations, paired secondary intervals, diagnostics and remaining work.
- [validation.json](validation.json): exact input hashes and independent arithmetic/preservation checks.
- [Readable A-D answers](../final_experiment_v1/main_answers.md): original main prose, including separately marked pilot/development sections.

Reproduce from the repository root:

```powershell
& derived/.venv/Scripts/python.exe derived/summarize_final_test.py
```

This reporting script calls the existing locked evaluator. It changes no source, model, prompt, question, schedule, metric definition or generation output. A changed label set requires a new results version.
