# Evaluation summary: overall systems first, then the Kosovo KG contribution

## 1. Complete 120-question benchmark: overall descriptive results

The completed benchmark contains 120 questions and 480 original main A-D responses. This full-set overview is presented first to show the overall system behaviour. It combines 20 pilot, 20 development and 80 held-out final-test questions. Because the first 40 informed development, this combined view is descriptive. It is not a new independent test sample or a replacement for the prespecified held-out inference.

The 120 questions comprise **96 answerable questions and 24 corpus-relative negatives**. Fact F1, strict success and answerable retrieval scores use the 96; correct scoped abstention uses the 24 negatives. There is no single newly invented accuracy percentage with a 120-question denominator. A is model only; B is vector RAG; C is hybrid retrieval with reranking; D adds the reviewed Kosovo graph.

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 5.9% [n=96] | 48.0% [n=96] | 55.7% [n=96] | 61.1% [n=96] |
| Micro fact F1 (pooled counts) | 8.6% | 53.9% | 62.4% | 65.3% |
| Strict answer success | 0/96 (0.0%) | 20/96 (20.8%) | 25/96 (26.0%) | 25/96 (26.0%) |
| Complete annotated evidence @3000 | N/A | 17/96 (17.7%) | 24/96 (25.0%) | 35/96 (36.5%) |
| Sufficient context | N/A | 29/96 (30.2%) | 40/96 (41.7%) | 49/96 (51.0%) |
| Pooled nDCG@10 | N/A | 0.476 [n=96] | 0.657 [n=96] | 0.761 [n=96] |
| Context grounding | N/A | 65.0% [n=85] | 71.2% [n=90] | 70.2% [n=94] |
| Source-incorrect claim rate (lower) | 61.2% [n=34] | 21.9% [n=85] | 18.9% [n=90] | 22.0% [n=94] |
| Source-unestablished claim rate (lower) | 14.0% [n=34] | 0.8% [n=85] | 1.5% [n=90] | 1.3% [n=94] |
| Citation precision | N/A | 54.9% [n=96] | 59.4% [n=94] | 54.0% [n=95] |
| Citation coverage | N/A | 61.7% [n=85] | 65.0% [n=90] | 65.5% [n=94] |
| Correct scoped abstention — negatives | 6/24 (25.0%) | 6/24 (25.0%) | 4/24 (16.7%) | 6/24 (25.0%) |

D has the highest combined macro fact F1 and complete-evidence/context coverage. C and D tie at 25/96 strict successes. C has higher conditional grounding/citation precision and lower source-incorrect claim rate in this mixed view. Therefore the overall results show substantial retrieval gains over A and mixed secondary C-D outcomes. Conditional means retain their scored counts; they do not compare identical subsets when denominators differ.

## 2. Retrieval versus model-only performance: held-out 80-question results

The main scientific report contains 80 held-out questions: 64 answerable and 16 negatives. The same frozen sources, configurations and saved outputs are retained. These results follow the complete-set overview so the reader can distinguish broad descriptive coverage from the independent question hold-out.

| Metric / population | A: model only | B: vector RAG | C: hybrid RAG | D: hybrid + KG |
|---|---|---|---|---|
| Macro fact F1 | 5.3% [n=64] | 45.8% [n=64] | 56.2% [n=64] | 58.8% [n=64] |
| Micro fact F1 (pooled counts) | 8.0% | 51.1% | 59.2% | 63.5% |
| Strict answer success | 0/64 (0.0%) | 11/64 (17.2%) | 13/64 (20.3%) | 15/64 (23.4%) |
| Complete annotated evidence @3000 | N/A | 11/64 (17.2%) | 16/64 (25.0%) | 22/64 (34.4%) |
| Sufficient context | N/A | 18/64 (28.1%) | 27/64 (42.2%) | 32/64 (50.0%) |
| Pooled nDCG@10 | N/A | 0.539 [n=64] | 0.691 [n=64] | 0.764 [n=64] |
| Correct scoped abstention — negatives | 0/16 (0.0%) | 5/16 (31.2%) | 3/16 (18.8%) | 3/16 (18.8%) |

| Comparison | Macro fact-F1 difference | Strict success | False abstention (lower) |
|---|---|---|---|
| B vs A | +40.55 pp | 11/64 (17.2%) vs 0/64 (0.0%) | 13/64 (20.3%) vs 47/64 (73.4%) |
| C vs A | +50.88 pp | 13/64 (20.3%) vs 0/64 (0.0%) | 6/64 (9.4%) vs 47/64 (73.4%) |
| D vs A | +53.51 pp | 15/64 (23.4%) vs 0/64 (0.0%) | 8/64 (12.5%) vs 47/64 (73.4%) |

B and C substantially exceed this particular local model-only baseline in observed fact coverage and strict success. External evidence supplies information that A frequently does not answer: A falsely abstains on 47/64 answerable final-test items. A used the same generator with a no-document prompt; these observations do not compare all possible model-only prompts or larger models. The baseline differences above are descriptive, without a newly introduced significance test. F1 rewards partial correctness and is not the percentage of wholly correct answers.

## 3. Kosovo-specific KG contribution: the original primary comparison

The focused domain analysis uses **52 answerable Kosovo final-test questions**, nested inside the 80. C and D use the same question set, corpus and evidence budget. The graph represents selected assessments in all 46 court judgments, not every fact in every case. Case presence alone is not complete coverage of each question's required facts.

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

Complete evidence is the existing prespecified primary endpoint, AllEvidence@3000. Its paired D-C 95% cluster-bootstrap interval is +1.89 to +25.00 percentage points. The semantic-context and answer-quality measures are secondary. Macro F1 is partial-credit scoring, not the percentage of wholly correct answers; strict success requires all mandatory facts and qualifications and source-correct material claims. Secondary F1 and strict-success intervals include zero. See Table 2 for all paired uncertainty and conditional sample counts.


The primary AllEvidence@3000 gain is seven additional questions, with nine paired wins, two losses and 41 ties. It measures complete annotated evidence in the final supplied context. It does not establish that all seven additional evidence successes became fully correct generated answers. The secondary answer-F1 and strict-success intervals include zero, so the retrieval contribution is clearer than the end-to-end answer-quality contribution.

All existing paired uncertainty is retained below. Only the original AllEvidence@3000 contrast is confirmatory. The 5,000 paired bootstrap resamples use seed 20261031; the primary uses 42 case-family clusters and the sensitivity analysis 25 connected source-case components. Shared-case dependence remains relevant. Secondary intervals are descriptive and unadjusted. Their paired conditional populations can differ from separate-system conditional macro means.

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


## 4. All question types, styles and outside-graph results remain visible

The predefined Kosovo categories each contain 13 answerable final-test questions. The table includes all four categories, including lower D scores and unresolved cross-case completeness.

| Category | C fact F1 | D fact F1 | C strict | D strict | C complete evidence | D complete evidence |
|---|---|---|---|---|---|---|
| direct factual | 56.9% [n=13] | 49.2% [n=13] | 1/13 (7.7%) | 1/13 (7.7%) | 3/13 (23.1%) | 4/13 (30.8%) |
| linked case/provision | 68.0% [n=13] | 80.6% [n=13] | 3/13 (23.1%) | 7/13 (53.8%) | 3/13 (23.1%) | 7/13 (53.8%) |
| cross-case | 24.2% [n=13] | 39.6% [n=13] | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) | 0/13 (0.0%) |
| attribution/outcome | 59.0% [n=13] | 63.8% [n=13] | 3/13 (23.1%) | 2/13 (15.4%) | 3/13 (23.1%) | 5/13 (38.5%) |

D's strongest observed category result is linked case/provision questions. Direct factual F1 is higher for C. Cross-case F1 is higher for D, while complete annotated evidence and strict success remain 0/13 for both. Attribution/outcome F1 is higher for D but its strict count is lower. These small subgroup comparisons are descriptive and do not establish new primary findings.

The [complete subgroup appendix](subgroups.md) also retains all six answerable final-test categories, all query styles, negative styles, pilot/development facets and the combined domain views. Explicit-ID and fact-described answerable Kosovo styles each have 26 items. All category/style dictionaries, including every metric and conditional count, are copied unchanged into [report_data.json](report_data.json).

On the 12 answerable final-test constitution items outside the focused court graph, C's fact F1 is 73.9% and D's 60.8%. Over all 20 answerable constitution items including development, C is 79.4% and D 66.5%; that larger comparison is descriptive. The combined 76-answerable Kosovo view is also descriptive and stays separate from the 52-question primary test. Outside-domain cases show deployment trade-offs rather than a universal KG advantage. The pipeline does not guarantee automatic fallback parity with C.

## 5. Controls and diagnostics constrain the interpretation

The [retained control table](retained_tables/10_retrieval_controls.md) preserves every final Kosovo and all-domain control result. On the 52 Kosovo items, D, flat semantic metadata and structure/citation support each retrieve complete evidence for 16 questions. Across 64 answerable final-test items the counts are 22, 21 and 22. Removing citation edges leaves D's final contexts unchanged on all 120 main questions: those edges were inactive in evaluated D. Thus the evidence supports the tested graph-informed configuration without isolating topology or semantic edge joins as its unique cause. These are retrieval controls; answer quality was not generated and scored for each non-oracle control.

The [retained grounding/error/citation table](retained_tables/07_hallucination_grounding_citations.md) keeps all held-out measures and conditional denominators. Source-incorrect, source-unestablished and supplied-context-unsupported claims remain distinct. A statement can be source-correct yet unsupported by its actual context. Missing corpus support does not prove falsehood outside the corpus. Correct scoped abstention on the 16 held-out negatives is A 0/16, B 5/16, C 3/16, D 3/16; an implementation order is not evidence that implementation subsequently occurred.

The separate [gold-context diagnostic](../oracle_diagnostic_v1/README.md) uses the same questions with approved source sets supplied directly, not a fifth production system. On 64 final-test answerable questions it achieves 80.2% macro fact F1, sufficient context 62/64 and strict success 25/64. On 52 Kosovo items those values are 77.7%, 50/52 and 18/52. All 96 oracle contexts cover an annotated set, but only 91 are semantically sufficient; five approved source-coverage limitations remain unchanged. Even with sufficient final-test context, 37/62 answers fail strict success. Malformed emitted IDs occur in 25/96 oracle answers, including 22/64 final-test answers. This diagnostic distinguishes evidence supply from remaining synthesis/citation failures, without providing a guaranteed ceiling or new independent observations.

The [performance table](retained_tables/09_performance.md) retains all eight model-cold/warm system cells, p50/p95 and sampled process-memory peaks, with 20 questions per system-condition. Warm median client time is C 98.7 seconds and D 111.9 seconds. Model-cold is not OS-page-cache cold, warm can benefit from prompt caching, and sampled summed RSS can double-count shared pages and excludes peak GPU usage. Three local loopback services demonstrate process separation, not multi-machine resilience or production throughput. Unmeasured author-curation time remains unknown.

All 240 additional repeat responses have separate provenance-bound labels; their non-timing scores match main on the same 20 stability questions. The 96 oracle and 160 performance generations also remain outside the main-120 accuracy denominator. The collection contains 976 saved generations and 600 control requests, without adding independent questions.

## 6. Scope of the conclusion

The opening whole-benchmark view shows the overall value of retrieval for this local model. The held-out comparison supplies the scientific baseline report. The nested Kosovo analysis provides the prespecified KG-domain evidence result, with smaller and uncertain answer-quality gains. The category results, constitution comparison, negatives, controls, oracle and costs explain the boundaries of that result.

Only questions were held out: source documents were available to retrieval and the graph before the experiment. The corpus is small, selected and English-language. Single-author source adjudication with accepted assisted reconciliation is not an independent annotation study or inter-annotator reliability measurement. Pooled relevance is not exhaustive corpus relevance. No endpoint, source range, question, model, prompt, output or accepted label has been adjusted to improve the observed results. An interval containing zero is not evidence of equivalence, and aggregate ties do not establish identical passage selections or per-question performance.

The declared implementation and evaluation are complete. This summary changes the reading order and emphasis. Manuscript insertion, figure styling and document-specific numbering remain separate writing tasks.
