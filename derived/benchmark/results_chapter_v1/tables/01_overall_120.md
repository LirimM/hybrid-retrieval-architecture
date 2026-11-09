## Table 1. Complete benchmark overview: 120 questions, descriptive

| Metric | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 5.9% [n=96] | 48.0% [n=96] | 55.7% [n=96] | 61.1% [n=96] |
| Micro fact F1 | 8.6% | 53.9% | 62.4% | 65.3% |
| Strict answer success | 0/96 (0.0%) | 20/96 (20.8%) | 25/96 (26.0%) | 25/96 (26.0%) |
| Complete annotated evidence @3000 | N/A | 17/96 (17.7%) | 24/96 (25.0%) | 35/96 (36.5%) |
| Sufficient context | N/A | 29/96 (30.2%) | 40/96 (41.7%) | 49/96 (51.0%) |
| Pooled nDCG@10 | N/A | 0.476 [n=96] | 0.657 [n=96] | 0.761 [n=96] |
| Correct scoped abstention: 24 negatives | 6/24 (25.0%) | 6/24 (25.0%) | 4/24 (16.7%) | 6/24 (25.0%) |

The full 120 comprises 96 answerable and 24 negative questions. Answerable F1/strict/retrieval metrics use 96; scoped abstention uses 24. Forty questions informed development, so combined scores are descriptive. F1 is partial credit, not the percentage of wholly correct answers. A has no retrieval score. Macro and micro are different aggregations.
