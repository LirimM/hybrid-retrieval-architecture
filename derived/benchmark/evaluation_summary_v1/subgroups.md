# Retained subgroup results

Every split retains its original category/style labels. Differently named pilot/development and final categories are not silently merged. The two main columns in positive tables show macro fact F1 followed by strict success. Negative tables show only correctly scoped abstention. All full aggregates are retained in report_data.json.

## final_test: all native categories and styles

### category: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| attribution/outcome | 13 | 11.7%; 0/13 (0.0%) | 45.6%; 2/13 (15.4%) | 59.0%; 3/13 (23.1%) | 63.8%; 2/13 (15.4%) |
| cross-case | 13 | 0.0%; 0/13 (0.0%) | 18.2%; 0/13 (0.0%) | 24.2%; 0/13 (0.0%) | 39.6%; 0/13 (0.0%) |
| direct factual | 13 | 3.1%; 0/13 (0.0%) | 53.8%; 1/13 (7.7%) | 56.9%; 1/13 (7.7%) | 49.2%; 1/13 (7.7%) |
| linked case/provision | 13 | 0.0%; 0/13 (0.0%) | 51.4%; 4/13 (30.8%) | 68.0%; 3/13 (23.1%) | 80.6%; 7/13 (53.8%) |
| single-country | 6 | 4.8%; 0/6 (0.0%) | 75.0%; 4/6 (66.7%) | 90.0%; 5/6 (83.3%) | 73.3%; 4/6 (66.7%) |
| two-country | 6 | 19.4%; 0/6 (0.0%) | 47.7%; 0/6 (0.0%) | 57.9%; 1/6 (16.7%) | 48.3%; 1/6 (16.7%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| attribution/outcome | 1/13 (7.7%) | 3/13 (23.1%) | 5/13 (38.5%) | 3/13 (23.1%) | 6/13 (46.2%) | 6/13 (46.2%) | 0.423 [n=13] | 0.681 [n=13] | 0.777 [n=13] |
| cross-case | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) | 0.473 [n=13] | 0.515 [n=13] | 0.703 [n=13] |
| direct factual | 2/13 (15.4%) | 3/13 (23.1%) | 4/13 (30.8%) | 6/13 (46.2%) | 6/13 (46.2%) | 8/13 (61.5%) | 0.633 [n=13] | 0.744 [n=13] | 0.769 [n=13] |
| linked case/provision | 3/13 (23.1%) | 3/13 (23.1%) | 7/13 (53.8%) | 4/13 (30.8%) | 7/13 (53.8%) | 11/13 (84.6%) | 0.562 [n=13] | 0.643 [n=13] | 0.687 [n=13] |
| single-country | 4/6 (66.7%) | 5/6 (83.3%) | 4/6 (66.7%) | 4/6 (66.7%) | 5/6 (83.3%) | 4/6 (66.7%) | 0.599 [n=6] | 0.954 [n=6] | 0.954 [n=6] |
| two-country | 1/6 (16.7%) | 2/6 (33.3%) | 2/6 (33.3%) | 1/6 (16.7%) | 3/6 (50.0%) | 3/6 (50.0%) | 0.615 [n=6] | 0.816 [n=6] | 0.830 [n=6] |

### category: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| corpus_relative_unanswerable | 16 | 0/16 (0.0%) | 5/16 (31.2%) | 3/16 (18.8%) | 3/16 (18.8%) |

### query_style: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 26 | 2.6%; 0/26 (0.0%) | 44.5%; 4/26 (15.4%) | 51.6%; 2/26 (7.7%) | 58.7%; 4/26 (15.4%) |
| fact_described | 26 | 4.8%; 0/26 (0.0%) | 39.9%; 3/26 (11.5%) | 52.4%; 5/26 (19.2%) | 57.9%; 6/26 (23.1%) |
| jurisdiction_named | 12 | 12.1%; 0/12 (0.0%) | 61.4%; 4/12 (33.3%) | 73.9%; 6/12 (50.0%) | 60.8%; 5/12 (41.7%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| explicit_case_id | 3/26 (11.5%) | 6/26 (23.1%) | 6/26 (23.1%) | 8/26 (30.8%) | 10/26 (38.5%) | 12/26 (46.2%) | 0.447 [n=26] | 0.638 [n=26] | 0.751 [n=26] |
| fact_described | 3/26 (11.5%) | 3/26 (11.5%) | 10/26 (38.5%) | 5/26 (19.2%) | 9/26 (34.6%) | 13/26 (50.0%) | 0.598 [n=26] | 0.654 [n=26] | 0.717 [n=26] |
| jurisdiction_named | 5/12 (41.7%) | 7/12 (58.3%) | 6/12 (50.0%) | 5/12 (41.7%) | 8/12 (66.7%) | 7/12 (58.3%) | 0.607 [n=12] | 0.885 [n=12] | 0.892 [n=12] |

### query_style: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 8 | 0/8 (0.0%) | 2/8 (25.0%) | 0/8 (0.0%) | 0/8 (0.0%) |
| fact_described | 4 | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) |
| jurisdiction_named | 4 | 0/4 (0.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 3/4 (75.0%) |

## pilot: all native categories and styles

### category: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| attribution_and_outcome | 8 | 12.5%; 0/8 (0.0%) | 33.9%; 0/8 (0.0%) | 37.5%; 2/8 (25.0%) | 53.1%; 1/8 (12.5%) |
| cross_document | 2 | 23.5%; 0/2 (0.0%) | 33.3%; 0/2 (0.0%) | 100.0%; 2/2 (100.0%) | 100.0%; 2/2 (100.0%) |
| direct_factual | 3 | 0.0%; 0/3 (0.0%) | 66.7%; 2/3 (66.7%) | 66.7%; 2/3 (66.7%) | 66.7%; 2/3 (66.7%) |
| linked_case_provision | 3 | 11.1%; 0/3 (0.0%) | 100.0%; 3/3 (100.0%) | 95.2%; 2/3 (66.7%) | 78.6%; 1/3 (33.3%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| attribution_and_outcome | 0/8 (0.0%) | 0/8 (0.0%) | 2/8 (25.0%) | 0/8 (0.0%) | 1/8 (12.5%) | 2/8 (25.0%) | 0.090 [n=8] | 0.183 [n=8] | 0.612 [n=8] |
| cross_document | 0/2 (0.0%) | 1/2 (50.0%) | 1/2 (50.0%) | 0/2 (0.0%) | 1/2 (50.0%) | 1/2 (50.0%) | 0.193 [n=2] | 1.000 [n=2] | 1.000 [n=2] |
| direct_factual | 1/3 (33.3%) | 2/3 (66.7%) | 2/3 (66.7%) | 2/3 (66.7%) | 2/3 (66.7%) | 2/3 (66.7%) | 0.221 [n=3] | 0.781 [n=3] | 0.741 [n=3] |
| linked_case_provision | 2/3 (66.7%) | 2/3 (66.7%) | 2/3 (66.7%) | 3/3 (100.0%) | 3/3 (100.0%) | 2/3 (66.7%) | 0.559 [n=3] | 0.805 [n=3] | 0.764 [n=3] |

### category: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| attribution_and_outcome | 4 | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) |

### query_style: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 10 | 10.0%; 0/10 (0.0%) | 42.9%; 2/10 (20.0%) | 38.6%; 2/10 (20.0%) | 46.1%; 0/10 (0.0%) |
| fact_described | 2 | 0.0%; 0/2 (0.0%) | 71.4%; 1/2 (50.0%) | 100.0%; 2/2 (100.0%) | 100.0%; 2/2 (100.0%) |
| jurisdiction_named | 4 | 20.1%; 0/4 (0.0%) | 66.7%; 2/4 (50.0%) | 100.0%; 4/4 (100.0%) | 100.0%; 4/4 (100.0%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| explicit_case_id | 1/10 (10.0%) | 1/10 (10.0%) | 2/10 (20.0%) | 2/10 (20.0%) | 2/10 (20.0%) | 2/10 (20.0%) | 0.156 [n=10] | 0.256 [n=10] | 0.565 [n=10] |
| fact_described | 0/2 (0.0%) | 1/2 (50.0%) | 2/2 (100.0%) | 1/2 (50.0%) | 2/2 (100.0%) | 2/2 (100.0%) | 0.220 [n=2] | 0.827 [n=2] | 0.879 [n=2] |
| jurisdiction_named | 2/4 (50.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 2/4 (50.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 0.362 [n=4] | 1.000 [n=4] | 1.000 [n=4] |

### query_style: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 4 | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) |

## development: all native categories and styles

### category: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| attribution_and_outcome | 4 | 0.0%; 0/4 (0.0%) | 50.0%; 2/4 (50.0%) | 25.0%; 1/4 (25.0%) | 48.3%; 1/4 (25.0%) |
| cross_case | 2 | 0.0%; 0/2 (0.0%) | 33.3%; 0/2 (0.0%) | 30.0%; 0/2 (0.0%) | 75.9%; 0/2 (0.0%) |
| cross_document | 2 | 0.0%; 0/2 (0.0%) | 0.0%; 0/2 (0.0%) | 50.0%; 1/2 (50.0%) | 0.0%; 0/2 (0.0%) |
| direct_factual | 4 | 12.0%; 0/4 (0.0%) | 75.0%; 2/4 (50.0%) | 60.0%; 2/4 (50.0%) | 75.0%; 2/4 (50.0%) |
| linked_case_provision | 4 | 0.0%; 0/4 (0.0%) | 66.7%; 0/4 (0.0%) | 66.7%; 0/4 (0.0%) | 100.0%; 1/4 (25.0%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| attribution_and_outcome | 1/4 (25.0%) | 0/4 (0.0%) | 1/4 (25.0%) | 2/4 (50.0%) | 1/4 (25.0%) | 2/4 (50.0%) | 0.316 [n=4] | 0.403 [n=4] | 0.653 [n=4] |
| cross_case | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 1/2 (50.0%) | 0.423 [n=2] | 0.475 [n=2] | 0.693 [n=2] |
| cross_document | 0/2 (0.0%) | 1/2 (50.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 1/2 (50.0%) | 0/2 (0.0%) | 0.000 [n=2] | 1.000 [n=2] | 1.000 [n=2] |
| direct_factual | 2/4 (50.0%) | 2/4 (50.0%) | 3/4 (75.0%) | 2/4 (50.0%) | 2/4 (50.0%) | 3/4 (75.0%) | 0.738 [n=4] | 0.750 [n=4] | 0.780 [n=4] |
| linked_case_provision | 0/4 (0.0%) | 0/4 (0.0%) | 2/4 (50.0%) | 2/4 (50.0%) | 2/4 (50.0%) | 4/4 (100.0%) | 0.676 [n=4] | 0.766 [n=4] | 0.904 [n=4] |

### category: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| corpus_relative_unanswerable | 4 | 2/4 (50.0%) | 1/4 (25.0%) | 1/4 (25.0%) | 3/4 (75.0%) |

### query_style: answerable

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 3 | 0.0%; 0/3 (0.0%) | 22.2%; 0/3 (0.0%) | 0.0%; 0/3 (0.0%) | 19.0%; 0/3 (0.0%) |
| fact_described | 9 | 0.0%; 0/9 (0.0%) | 63.0%; 2/9 (22.2%) | 51.9%; 1/9 (11.1%) | 87.6%; 2/9 (22.2%) |
| jurisdiction_named | 4 | 12.0%; 0/4 (0.0%) | 50.0%; 2/4 (50.0%) | 75.0%; 3/4 (75.0%) | 50.0%; 2/4 (50.0%) |

| Subgroup | B evidence | C evidence | D evidence | B context | C context | D context | B nDCG | C nDCG | D nDCG |
|---|---|---|---|---|---|---|---|---|---|
| explicit_case_id | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0/3 (0.0%) | 0.088 [n=3] | 0.272 [n=3] | 0.465 [n=3] |
| fact_described | 1/9 (11.1%) | 0/9 (0.0%) | 4/9 (44.4%) | 4/9 (44.4%) | 3/9 (33.3%) | 8/9 (88.9%) | 0.611 [n=9] | 0.646 [n=9] | 0.815 [n=9] |
| jurisdiction_named | 2/4 (50.0%) | 3/4 (75.0%) | 2/4 (50.0%) | 2/4 (50.0%) | 3/4 (75.0%) | 2/4 (50.0%) | 0.500 [n=4] | 1.000 [n=4] | 1.000 [n=4] |

### query_style: negatives

| Subgroup | Questions | A | B | C | D |
|---|---|---|---|---|---|
| explicit_case_id | 4 | 2/4 (50.0%) | 1/4 (25.0%) | 1/4 (25.0%) | 3/4 (75.0%) |

## Held-out domain populations

### Kosovo: held-out

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 3.7% [n=52] | 42.2% [n=52] | 52.0% [n=52] | 58.3% [n=52] |
| Micro fact F1 (pooled counts) | 4.7% | 47.1% | 55.2% | 62.4% |
| Strict answer success | 0/52 (0.0%) | 7/52 (13.5%) | 7/52 (13.5%) | 10/52 (19.2%) |
| Complete annotated evidence @3000 | N/A | 6/52 (11.5%) | 9/52 (17.3%) | 16/52 (30.8%) |
| Sufficient context | N/A | 13/52 (25.0%) | 19/52 (36.5%) | 25/52 (48.1%) |
| Pooled nDCG@10 | N/A | 0.523 [n=52] | 0.646 [n=52] | 0.734 [n=52] |
| Context grounding | N/A | 61.3% [n=50] | 67.0% [n=51] | 72.3% [n=51] |
| Source-incorrect claim rate (lower) | 38.6% [n=11] | 27.8% [n=50] | 22.8% [n=51] | 21.6% [n=51] |
| Source-unestablished claim rate (lower) | 37.1% [n=11] | 1.3% [n=50] | 1.7% [n=51] | 1.3% [n=51] |
| Citation precision | N/A | 54.2% [n=52] | 55.1% [n=50] | 54.1% [n=51] |
| Citation coverage | N/A | 57.0% [n=50] | 57.8% [n=51] | 66.9% [n=51] |
| Correct scoped abstention — negatives | 0/12 (0.0%) | 2/12 (16.7%) | 0/12 (0.0%) | 0/12 (0.0%) |

### Constitution: held-out

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 12.1% [n=12] | 61.4% [n=12] | 73.9% [n=12] | 60.8% [n=12] |
| Micro fact F1 (pooled counts) | 19.0% | 70.6% | 76.5% | 68.7% |
| Strict answer success | 0/12 (0.0%) | 4/12 (33.3%) | 6/12 (50.0%) | 5/12 (41.7%) |
| Complete annotated evidence @3000 | N/A | 5/12 (41.7%) | 7/12 (58.3%) | 6/12 (50.0%) |
| Sufficient context | N/A | 5/12 (41.7%) | 8/12 (66.7%) | 7/12 (58.3%) |
| Pooled nDCG@10 | N/A | 0.607 [n=12] | 0.885 [n=12] | 0.892 [n=12] |
| Context grounding | N/A | 93.9% [n=9] | 85.7% [n=12] | 84.4% [n=11] |
| Source-incorrect claim rate (lower) | 68.1% [n=9] | 6.1% [n=9] | 10.1% [n=12] | 11.0% [n=11] |
| Source-unestablished claim rate (lower) | 3.7% [n=9] | 0.0% [n=9] | 4.2% [n=12] | 4.5% [n=11] |
| Citation precision | N/A | 69.3% [n=12] | 87.5% [n=12] | 75.0% [n=12] |
| Citation coverage | N/A | 89.4% [n=9] | 83.6% [n=12] | 82.1% [n=11] |
| Correct scoped abstention — negatives | 0/4 (0.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 3/4 (75.0%) |

## Combined domain views: descriptive only

### Kosovo: includes development exposure

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 3.8% [n=76] | 44.8% [n=76] | 49.5% [n=76] | 59.7% [n=76] |
| Micro fact F1 (pooled counts) | 4.4% | 49.3% | 55.6% | 63.4% |
| Strict answer success | 0/76 (0.0%) | 12/76 (15.8%) | 12/76 (15.8%) | 14/76 (18.4%) |
| Complete annotated evidence @3000 | N/A | 8/76 (10.5%) | 11/76 (14.5%) | 24/76 (31.6%) |
| Sufficient context | N/A | 20/76 (26.3%) | 26/76 (34.2%) | 37/76 (48.7%) |
| Pooled nDCG@10 | N/A | 0.460 [n=76] | 0.585 [n=76] | 0.715 [n=76] |
| Context grounding | N/A | 58.5% [n=69] | 67.1% [n=70] | 67.9% [n=75] |
| Source-incorrect claim rate (lower) | 61.0% [n=22] | 25.5% [n=69] | 21.2% [n=70] | 23.2% [n=75] |
| Source-unestablished claim rate (lower) | 20.1% [n=22] | 0.9% [n=69] | 1.2% [n=70] | 1.0% [n=75] |
| Citation precision | N/A | 50.0% [n=76] | 52.5% [n=74] | 49.1% [n=75] |
| Citation coverage | N/A | 54.9% [n=69] | 60.4% [n=70] | 63.2% [n=75] |
| Correct scoped abstention — negatives | 6/20 (30.0%) | 3/20 (15.0%) | 1/20 (5.0%) | 3/20 (15.0%) |

### Constitution: includes development exposure

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 13.7% [n=20] | 60.1% [n=20] | 79.4% [n=20] | 66.5% [n=20] |
| Micro fact F1 (pooled counts) | 20.8% | 71.1% | 83.8% | 71.5% |
| Strict answer success | 0/20 (0.0%) | 8/20 (40.0%) | 13/20 (65.0%) | 11/20 (55.0%) |
| Complete annotated evidence @3000 | N/A | 9/20 (45.0%) | 13/20 (65.0%) | 11/20 (55.0%) |
| Sufficient context | N/A | 9/20 (45.0%) | 14/20 (70.0%) | 12/20 (60.0%) |
| Pooled nDCG@10 | N/A | 0.536 [n=20] | 0.931 [n=20] | 0.935 [n=20] |
| Context grounding | N/A | 93.4% [n=16] | 85.6% [n=20] | 79.6% [n=19] |
| Source-incorrect claim rate (lower) | 61.7% [n=12] | 6.6% [n=16] | 11.1% [n=20] | 16.9% [n=19] |
| Source-unestablished claim rate (lower) | 2.8% [n=12] | 0.0% [n=16] | 2.5% [n=20] | 2.6% [n=19] |
| Citation precision | N/A | 73.6% [n=20] | 85.0% [n=20] | 72.5% [n=20] |
| Citation coverage | N/A | 90.9% [n=16] | 81.0% [n=20] | 74.7% [n=19] |
| Correct scoped abstention — negatives | 0/4 (0.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 3/4 (75.0%) |

## Native splits and mixed total

## Table 14. Completed main A-D results by split and descriptive combined scope

| Population | Metric | A | B | C | D |
|---|---|---|---|---|---|
| pilot | Macro fact F1 | 11.3% (n=16) | 52.4% (n=16) | 61.6% (n=16) | 66.3% (n=16) |
| pilot | Strict success | 0/16 (0.0%) | 5/16 (31.2%) | 8/16 (50.0%) | 6/16 (37.5%) |
| pilot | Scoped abstention | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) | 0/4 (0.0%) |
| development | Macro fact F1 | 3.0% (n=16) | 52.1% (n=16) | 47.9% (n=16) | 65.3% (n=16) |
| development | Strict success | 0/16 (0.0%) | 4/16 (25.0%) | 4/16 (25.0%) | 4/16 (25.0%) |
| development | Scoped abstention | 2/4 (50.0%) | 1/4 (25.0%) | 1/4 (25.0%) | 3/4 (75.0%) |
| final_test | Macro fact F1 | 5.3% (n=64) | 45.8% (n=64) | 56.2% (n=64) | 58.8% (n=64) |
| final_test | Strict success | 0/64 (0.0%) | 11/64 (17.2%) | 13/64 (20.3%) | 15/64 (23.4%) |
| final_test | Scoped abstention | 0/16 (0.0%) | 5/16 (31.2%) | 3/16 (18.8%) | 3/16 (18.8%) |
| Pilot/development descriptive | Macro fact F1 | 7.1% (n=32) | 52.2% (n=32) | 54.8% (n=32) | 65.8% (n=32) |
| Pilot/development descriptive | Strict success | 0/32 (0.0%) | 9/32 (28.1%) | 12/32 (37.5%) | 10/32 (31.2%) |
| Pilot/development descriptive | Scoped abstention | 6/8 (75.0%) | 1/8 (12.5%) | 1/8 (12.5%) | 3/8 (37.5%) |
| All 120 descriptive | Macro fact F1 | 5.9% (n=96) | 48.0% (n=96) | 55.7% (n=96) | 61.1% (n=96) |
| All 120 descriptive | Strict success | 0/96 (0.0%) | 20/96 (20.8%) | 25/96 (26.0%) | 25/96 (26.0%) |
| All 120 descriptive | Scoped abstention | 6/24 (25.0%) | 6/24 (25.0%) | 4/24 (16.7%) | 6/24 (25.0%) |

The 120 questions contain 96 answerable and 24 negatives. F1/strict success use answerable questions; scoped abstention uses negatives. Pilot/development exposure makes their scores and the combined total descriptive. The 80-question final test and 52-question Kosovo primary inference remain unchanged.


The full question-style/category metric dictionaries, conditional populations, pooled micro counts, original primary uncertainty and control/performance records are preserved in [report_data.json](report_data.json). N/A is not zero; small subgroups do not establish out-of-sample equivalence or a new confirmatory result.
