# Thesis results tables

Main held-out final test; frozen A-D systems and approved labels.

A: LLM alone. B: vector RAG. C: hybrid retrieval with reranking. D: hybrid retrieval with the reviewed Kosovo KG.

## Table 1. Knowledge graph domain evaluation: 52 answerable Kosovo questions

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

Complete evidence is the existing prespecified primary endpoint, AllEvidence@3000. Its paired D-C 95% cluster-bootstrap interval is +1.89 to +25.00 percentage points. The semantic-context and answer-quality measures are secondary. Macro F1 is partial-credit scoring, not the percentage of wholly correct answers; strict success requires all mandatory facts and qualifications and source-correct material claims. Secondary F1 and strict-success intervals include zero. See Table 2 for all paired uncertainty and conditional sample counts.

## Table 2. Paired D-C differences on answerable Kosovo questions

| Endpoint | Paired n | C | D | D-C (pp unless raw) | 95% interval |
|---|---|---|---|---|---|
| Primary: AllEvidence@3000 | 52 | 17.31% | 30.77% | +13.46 | [+1.89, +25.00] |
| Secondary: sufficient context | 52 | 36.54% | 48.08% | +11.54 | [+0.00, +24.49] |
| Secondary: macro fact F1 | 52 | 52.05% | 58.31% | +6.26 | [-0.92, +13.80] |
| Secondary: strict success | 52 | 13.46% | 19.23% | +5.77 | [-3.78, +15.38] |
| Secondary: grounded success | 52 | 11.54% | 19.23% | +7.69 | [+0.00, +16.36] |
| Secondary: grounding | 50 | 66.99% | 71.77% | +4.78 | [-3.54, +13.89] |
| Secondary: citation precision | 49 | 56.22% | 53.09% | -3.14 | [-12.45, +7.44] |
| Secondary: citation coverage | 50 | 57.61% | 68.27% | +10.65 | [+1.56, +21.47] |
| Secondary: source-unestablished claims (lower) | 50 | 1.04% | 1.30% | +0.26 | [-1.62, +2.01] |
| Secondary: nDCG@10 (raw units) | 52 | 0.646 | 0.734 | +0.088 | [+0.042, +0.145] |

Existing case-family cluster-bootstrap intervals: 5,000 paired resamples, seed 20261031; 42 clusters for the primary endpoint. Secondary intervals are descriptive and unadjusted, and conditional sample sizes vary. nDCG differences use raw 0-1 units. Primary shared-case-component sensitivity: 25 clusters, 95% interval [+3.77, +23.64] percentage points. Only the existing AllEvidence@3000 endpoint is confirmatory.

## Table 3. Answer quality on 64 answerable final-test questions

| Metric | A | B | C | D |
|---|---|---|---|---|
| Macro fact F1 | 5.3% [n=64] | 45.8% [n=64] | 56.2% [n=64] | 58.8% [n=64] |
| Macro fact recall | 5.7% [n=64] | 41.1% [n=64] | 52.4% [n=64] | 54.7% [n=64] |
| Macro source-correct claim precision | 8.1% [n=64] | 68.6% [n=64] | 76.2% [n=64] | 76.0% [n=64] |
| Strict answer success | 0/64 (0.0%) | 11/64 (17.2%) | 13/64 (20.3%) | 15/64 (23.4%) |
| Grounded answer success | N/A | 9/64 (14.1%) | 12/64 (18.8%) | 15/64 (23.4%) |
| False abstention (lower is better) | 47/64 (73.4%) | 13/64 (20.3%) | 6/64 (9.4%) | 8/64 (12.5%) |

Macro averages weight questions equally. Strict success requires all mandatory facts and qualifications, all material claims source-correct, an answered response and valid JSON. Grounded success also requires support in supplied evidence. A has no context-grounding score. F1 is partial-credit scoring, not answer accuracy.

## Table 4. Observed answer-quality gains over A and successive baselines

| Contrast | Fact F1 delta (pp) | Fact recall delta (pp) | Strict success delta (pp) | False abstention delta (pp) |
|---|---|---|---|---|
| B minus A | +40.55 | +35.38 | +17.19 | -53.12 |
| C minus A | +50.88 | +46.72 | +20.31 | -64.06 |
| D minus A | +53.51 | +49.03 | +23.44 | -60.94 |
| C minus B | +10.33 | +11.35 | +3.12 | -10.94 |
| D minus C | +2.63 | +2.31 | +3.12 | +3.12 |

All contrasts use the same 64 answerable final-test questions. Differences are percentage points; negative false-abstention differences are improvements. These are descriptive contrasts, without new confidence intervals or significance claims. Relative percentage gains against A's zero strict-success baseline are undefined.

## Table 5. Retrieval and final-context quality on 64 answerable questions

| Metric | B | C | D |
|---|---|---|---|
| AllEvidence@3000 | 11/64 (17.2%) | 16/64 (25.0%) | 22/64 (34.4%) |
| Final-context annotated span recall | 30.0% [n=64] | 40.9% [n=64] | 49.9% [n=64] |
| Annotated span recall at 5 | 24.9% [n=64] | 39.0% [n=64] | 42.4% [n=64] |
| Annotated span recall at 10 | 32.2% [n=64] | 41.7% [n=64] | 49.8% [n=64] |
| Annotated span recall at 20 | 39.7% [n=64] | 42.8% [n=64] | 59.0% [n=64] |
| Pooled nDCG@10 | 0.539 [n=64] | 0.691 [n=64] | 0.764 [n=64] |
| Semantic context sufficient | 18/64 (28.1%) | 27/64 (42.2%) | 32/64 (50.0%) |

A has no retrieval score. AllEvidence@3000 requires a complete approved annotated evidence set in the final context under the locked estimated-token budget. Recall at k measures annotated span coverage in the first k reranked candidates; it is not document recall or fact recall. nDCG uses the judged B-D pool and exponential graded gains. Semantic sufficiency can recognize alternative evidence without changing primary gold.

## Table 6. Separate Kosovo and constitution populations

| Population | Metric | A | B | C | D |
|---|---|---|---|---|---|
| Kosovo answerable | Macro fact F1 | 3.7% [n=52] | 42.2% [n=52] | 52.0% [n=52] | 58.3% [n=52] |
| Kosovo answerable | Strict answer success | 0/52 (0.0%) | 7/52 (13.5%) | 7/52 (13.5%) | 10/52 (19.2%) |
| Kosovo answerable | AllEvidence@3000 | N/A | 6/52 (11.5%) | 9/52 (17.3%) | 16/52 (30.8%) |
| Kosovo answerable | Sufficient context | N/A | 13/52 (25.0%) | 19/52 (36.5%) | 25/52 (48.1%) |
| Kosovo answerable | Pooled nDCG@10 | N/A | 0.523 [n=52] | 0.646 [n=52] | 0.734 [n=52] |
| Constitution answerable | Macro fact F1 | 12.1% [n=12] | 61.4% [n=12] | 73.9% [n=12] | 60.8% [n=12] |
| Constitution answerable | Strict answer success | 0/12 (0.0%) | 4/12 (33.3%) | 6/12 (50.0%) | 5/12 (41.7%) |
| Constitution answerable | AllEvidence@3000 | N/A | 5/12 (41.7%) | 7/12 (58.3%) | 6/12 (50.0%) |
| Constitution answerable | Sufficient context | N/A | 5/12 (41.7%) | 8/12 (66.7%) | 7/12 (58.3%) |
| Constitution answerable | Pooled nDCG@10 | N/A | 0.607 [n=12] | 0.885 [n=12] | 0.892 [n=12] |

Kosovo has 52 answerable questions and contains the prespecified primary population. The 12 constitution questions test transfer beyond the focused Kosovo graph; they do not redefine the primary endpoint. Small subgroup estimates remain descriptive.

## Table 7. Hallucination-related errors, context grounding and citations

| Metric | A | B | C | D |
|---|---|---|---|---|
| Context grounding | N/A | 66.2% [n=59] | 70.5% [n=63] | 74.5% [n=62] |
| Citation precision | N/A | 57.1% [n=64] | 61.4% [n=62] | 58.0% [n=63] |
| Citation coverage | N/A | 61.9% [n=59] | 62.7% [n=63] | 69.6% [n=62] |
| Source-unestablished claims (lower) | 22.1% [n=20] | 1.1% [n=59] | 2.1% [n=63] | 1.9% [n=62] |
| Source-incorrect claims (lower) | 51.9% [n=20] | 24.5% [n=59] | 20.4% [n=63] | 19.7% [n=62] |
| Context-unsupported claims (lower) | N/A | 33.8% [n=59] | 29.5% [n=63] | 25.5% [n=62] |
| Answers with source-unestablished claims (lower) | 9/64 (14.1%) | 5/64 (7.8%) | 6/64 (9.4%) | 4/64 (6.2%) |

Macro means cover the indicated defined responses out of 64, not identical conditional populations. An answer without material claims has no claim-rate score; a response without assessed citation groups has no citation-precision score. A has no retrieval grounding or citation assessment. A claim can be source-correct while unsupported by the supplied context; these labels are distinct. These are existing distinct error measures, not a newly combined hallucination endpoint. Source-unestablished does not mean proven false. Context-unsupported does not necessarily mean source-incorrect. Answer-level source-unestablished-claim incidence uses all 64 answerable responses, including abstentions.

## Table 8. Correct scoped abstention on corpus-relative negatives

| Population | A | B | C | D |
|---|---|---|---|---|
| All 16 negatives | 0/16 (0.0%) | 5/16 (31.2%) | 3/16 (18.8%) | 3/16 (18.8%) |
| Kosovo negative | 0/12 (0.0%) | 2/12 (16.7%) | 0/12 (0.0%) | 0/12 (0.0%) |
| Constitution negative | 0/4 (0.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 3/4 (75.0%) |

Negatives are scored separately: 12 Kosovo and 4 constitution questions. Correct abstention requires appropriate corpus-relative scope, satisfied qualifications and no incorrect or unestablished factual additions. It does not assert that an event never occurred. Negatives have no fact-F1 denominator.

## Table 9. Controlled latency and sampled deployment memory

| Condition | System | n | Client p50 (s) | Client p95 (s) | Peak summed RSS (GiB) |
|---|---|---|---|---|---|
| model_cold | A | 20 | 9.8 | 22.9 | 5.01 |
| model_cold | B | 20 | 34.9 | 51.9 | 5.07 |
| model_cold | C | 20 | 109.7 | 130.6 | 6.35 |
| model_cold | D | 20 | 119.8 | 147.1 | 6.23 |
| warm | A | 20 | 1.9 | 16.0 | 5.11 |
| warm | B | 20 | 22.4 | 39.0 | 5.65 |
| warm | C | 20 | 98.7 | 119.9 | 7.21 |
| warm | D | 20 | 111.9 | 136.4 | 7.37 |

Twenty prespecified questions per system and condition; these are separate operational measurements, not an 80-question accuracy population. Model-cold verifies model unload; OS and service caches remain. Warm can reuse prompt cache. RSS is the maximum sampled process sum across the cell, includes shared idle services and can double-count shared pages; it is not GPU usage or minimum RAM. p50 and p95 are distribution percentiles, not confidence limits.

## Table 10. Complete annotated evidence in final-test retrieval controls

| Population | Configuration | Complete / n | AllEvidence@3000 |
|---|---|---|---|
| final_kosovo | bm25_only | 9/52 | 17.3% |
| final_kosovo | flat_metadata | 16/52 | 30.8% |
| final_kosovo | gold_context | 52/52 | 100.0% |
| final_kosovo | no_citations | 16/52 | 30.8% |
| final_kosovo | structure_citations | 16/52 | 30.8% |
| final_kosovo | D main | 16/52 | 30.8% |
| final_test | bm25_only | 11/64 | 17.2% |
| final_test | flat_metadata | 21/64 | 32.8% |
| final_test | gold_context | 64/64 | 100.0% |
| final_test | no_citations | 22/64 | 34.4% |
| final_test | structure_citations | 22/64 | 34.4% |
| final_test | D main | 22/64 | 34.4% |

These are retrieval coverage results, not control-answer correctness. Gold-context coverage is guaranteed by construction and is not measured oracle answer accuracy. No-citation final contexts equal D on 120/120 questions; citation edges were inactive in this run. Flat metadata is close to D. These controls do not isolate graph topology as the unique cause of improvement.

## Table 11. Micro answer scoring across the 64 answerable questions

| System | Correct / required facts | Correct / material claims | Micro precision | Micro recall | Micro F1 |
|---|---|---|---|---|---|
| A | 11/239 | 20/67 | 29.9% | 4.6% | 8.0% |
| B | 96/239 | 165/235 | 70.2% | 40.2% | 51.1% |
| C | 120/239 | 186/258 | 72.1% | 50.2% | 59.2% |
| D | 128/239 | 182/233 | 78.1% | 53.6% | 63.5% |

Micro pools counts before computing ratios; macro averages per-question values. Required-fact and material-claim numerators differ because answers can add facts outside mandatory units. Each system has 239 mandatory units. Micro results supplement, rather than replace, the main macro results.
