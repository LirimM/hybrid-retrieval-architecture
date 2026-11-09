# Results

## 1. Evaluation coverage and complete-benchmark overview

The evaluation is complete for all 120 questions and 480 main A-D responses. The benchmark comprises 20 pilot, 20 development and 80 held-out final-test questions. The complete-set overview is presented first, while the held-out report and original Kosovo primary comparison retain their scientific priority. A uses the language model alone, B adds vector retrieval, C adds hybrid retrieval and reranking, and D adds the reviewed Kosovo graph.

The full set has 96 answerable questions and 24 corpus-relative negatives. Fact F1 and strict success use answerable items; correct scoped abstention uses negatives. The combined results include development exposure and are descriptive. Fact F1 rewards partial correctness; it is not the proportion of wholly correct answers.

**Table 1. Complete benchmark overview: 120 questions, descriptive**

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

![Overall answer quality](figures/01_overall_answers.png)

D has the highest combined macro F1 and evidence/context coverage. C and D tie at 25/96 strict successes. Conditional grounding and citation precision are higher for C in the combined description. These dimensions are retained separately rather than combined into a single winner score. Split-specific and micro results are available in Tables 15-16 and the subgroup appendix.

## 2. Retrieval versus model-only performance on the held-out test

The final test contains 64 answerable questions and 16 negatives. Macro fact F1 is A 5.3%, B 45.8%, C 56.2% and D 58.8%; strict successes are 0/64, 11/64, 13/64 and 15/64. B and C improve observed F1 over A by 40.55 and 50.88 percentage points. C improves over B by 10.33 points. These baseline contrasts are descriptive, not new significance tests.

A falsely abstains on 47/64 answerable questions, compared with B 13/64, C 6/64 and D 8/64. Its speed and error rates therefore need to be interpreted alongside low answer coverage. The baseline is this local model and no-document prompt, rather than every possible model-only configuration. Tables 2-4 retain fact precision/recall, strict/grounded success, all baseline contrasts, exact evidence coverage and pooled ranking quality.

## 3. Focused Kosovo KG contribution and paired uncertainty

The primary domain analysis contains 52 answerable Kosovo final-test questions, nested inside the final 80. Both C and D search the same frozen sources under the same context budget. The graph represents selected assessments in the court decisions; a case being present does not mean every requested fact is encoded.

**Table 5. Knowledge graph domain evaluation: 52 answerable Kosovo questions**

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

Complete evidence is the existing prespecified primary endpoint, AllEvidence@3000. Its paired D-C 95% cluster-bootstrap interval is +1.89 to +25.00 percentage points. The semantic-context and answer-quality measures are secondary. Macro F1 is partial-credit scoring, not the percentage of wholly correct answers; strict success requires all mandatory facts and qualifications and source-correct material claims. Secondary F1 and strict-success intervals include zero. See Table 6 for all paired uncertainty and conditional sample counts.

![Kosovo contribution](figures/02_kosovo_contribution.png)

The primary D-C complete-evidence gain is +13.46 percentage points, with a 95% case-family cluster-bootstrap interval of +1.89 to +25.00. D has nine paired wins, two losses and 41 ties. The analysis uses 5,000 resamples, seed 20261031 and 42 clusters. A 25-component shared-source sensitivity analysis gives +3.77 to +23.64 points. This endpoint measures retrieval coverage, not answer accuracy.

The secondary macro-F1 gain is +6.26 points (95% interval -0.92 to +13.80); strict-success gain is +5.77 points (-3.78 to +15.38). Both intervals include zero. The evidence gain is therefore clearer than the end-to-end answer-quality gain. All other secondary intervals and conditional pair counts are retained in Table 6, unadjusted for multiple comparisons.

![Paired uncertainty](figures/03_paired_uncertainty.png)

## 4. Question types and performance outside the graph domain

All four predefined Kosovo categories contain 13 questions. D's linked case/provision F1 is 80.6%, versus C 68.0%, with strict successes 7/13 versus 3/13. Direct factual F1 is higher for C, 56.9% versus D 49.2%. Cross-case F1 is higher for D, 39.6% versus C 24.2%, but complete evidence and strict success are 0/13 for both. Attribution/outcome F1 is C 59.0%, D 63.8%, while strict success is C 3/13, D 2/13. These small subgroup results are descriptive.

![All Kosovo categories](figures/04_kosovo_categories.png)

On the 12 answerable constitution questions, C has higher macro F1 than D, 73.9% versus 60.8%. The focused court graph has no constitution document nodes, although all retrieval systems can search those documents. This small outside-domain comparison limits a universal KG-benefit claim. The 26 explicit-ID and 26 fact-described Kosovo items, single-/two-country constitution items, all negative strata and pilot/development subgroups remain available in the subgroup appendix and original metric exports.

![Domain comparison](figures/05_domain_comparison.png)

## 5. Errors, citations and corpus-relative abstention

On answerable final-test responses with material claims, conditional macro source-incorrect rates are A 51.9% (n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). Source-unestablished, source-incorrect and context-unsupported claims retain separate meanings; an unsupported claim is not necessarily false outside the supplied context or corpus.

Context grounding is C 70.5% (n=63), D 74.5% (n=62). Citation precision is C 61.4% (n=62), D 58.0% (n=63); citation coverage is C 62.7% and D 69.6%, with n=63 and n=62. These conditional means do not compare identical answer populations. Full rates, defined counts and answer-level source-unestablished incidence are retained in Table 9.

**Table 10. Correct scoped abstention on corpus-relative negatives**

| Population | A | B | C | D |
|---|---|---|---|---|
| All 16 negatives | 0/16 (0.0%) | 5/16 (31.2%) | 3/16 (18.8%) | 3/16 (18.8%) |
| Kosovo negative | 0/12 (0.0%) | 2/12 (16.7%) | 0/12 (0.0%) | 0/12 (0.0%) |
| Constitution negative | 0/4 (0.0%) | 3/4 (75.0%) | 3/4 (75.0%) | 3/4 (75.0%) |

Negatives are scored separately: 12 Kosovo and 4 constitution questions. Correct abstention requires appropriate corpus-relative scope, satisfied qualifications and no incorrect or unestablished factual additions. It does not assert that an event never occurred. Negatives have no fact-F1 denominator.

## 6. Controls and gold-context diagnosis

On the 52 Kosovo questions, D, flat semantic metadata and structure/citation support each cover complete evidence for 16 questions. Across 64 answerable final-test items the counts are 22, 21 and 22. Removing citation edges leaves D's final contexts identical on all 120 main questions because those edges were inactive. The controls support the evaluated graph-informed configuration without identifying topology or semantic edge joins as the unique cause. The non-oracle controls are retrieval measurements, not scored generated-answer alternatives. Table 11 retains all final-test control results.

With approved evidence supplied directly, the separate gold-context condition achieves final-test F1 of 80.2%, sufficient context 62/64 and strict success 25/64. On the 52 Kosovo items those values are 77.7%, 50/52 and 18/52. All 96 oracle contexts cover annotated gold sets, but only 91 are judged semantically sufficient. Five approved coverage limitations remain; 37/62 answers with sufficient final-test oracle context still fail strict success. Invalid emitted IDs occur in 25/96 oracle answers, including 22/64 final-test answers. Tables 12-13 retain the full matched and split-specific diagnostic.

![Gold-context diagnostic](figures/06_gold_context_diagnostic.png)

## 7. Stability and operational cost

The three additional repeats contain 240 responses on the same 20 selected questions. Answer prose and final contexts are identical to their main counterparts; separate provenance-bound label reuse preserves source and target identities. Repeat scores do not add independent test observations or establish robustness to new questions.

Controlled warm median client times are A 1.9, B 22.4, C 98.7 and D 111.9 seconds. Model-cold medians are 9.8, 34.9, 109.7 and 119.8 seconds. Every system-condition cell has 20 questions. Warm sampled peak summed RSS reaches 7.21 GiB for C and 7.37 GiB for D; the full p50/p95 and cold/warm memory table is retained as Table 14. Summed RSS can double-count shared pages and does not represent peak GPU memory. Model cold is not OS-cache cold, and warm can reuse prompt caches.

![Controlled latency](figures/07_controlled_latency.png)

The collection retains 976 generations: 480 main, 240 repeats, 96 oracle and 160 performance responses. Its 600 control requests comprise 480 retrieval-only, 96 oracle generations and 24 negative-oracle N/A requests. None enlarges the main-question accuracy denominator. Historical extraction, embedding and author-curation times were not measured.

## 8. Supported interpretation

Retrieval substantially improves observed answer coverage for this local model. Within the focused Kosovo domain, D supplies more complete annotated evidence than C, with smaller and uncertain generated-answer gains. Linked case/provision questions show the strongest observed category advantage, while cross-case completeness, unsupported-event abstention and citation handling remain limitations. C's constitution and citation results, the metadata controls and the latency cost prevent a universal D-superiority claim.

The source corpus is small, selected and English-language. Only questions were held out; source documents were already available. Adjudication was performed by the thesis author with accepted assisted reconciliation, not independent annotators. Pooled relevance is not exhaustive corpus relevance, and related source cases remain dependent. The gold-context condition is a separate diagnostic, not a fifth production system or guaranteed accuracy ceiling. The original endpoint, confidence intervals, gold, source bytes, outputs and accepted labels remain unchanged.
