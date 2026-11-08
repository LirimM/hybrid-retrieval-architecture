# Thesis results: primary domain analysis and overall comparison

The held-out final test contains 80 questions: 64 answerable (52 Kosovo and 12 constitution) and 16 corpus-relative negatives. All 320 main responses are adjudicated. The 52 Kosovo questions are a subset of the 80, not an additional dataset. The 40 pilot/development questions are exploratory and remain separate pending scoring. This is presentation revision v2; it is not System D v2.

## Knowledge graph domain evaluation - primary analysis

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

On the prespecified 52 answerable Kosovo questions, C supplied complete annotated evidence for 9/52 (17.3%) and D for 16/52 (30.8%). The paired D-C difference was +13.46 percentage points (95% case-family cluster-bootstrap interval +1.89 to +25.00; 42 clusters, 5,000 resamples). The shared-case-component sensitivity interval was +3.77 to +23.64 points (25 clusters). This endpoint measures retrieval coverage, not generated-answer accuracy.

Kosovo macro fact F1 was C 52.0% and D 58.3%, a secondary paired difference of +6.26 points (95% unadjusted interval -0.92 to +13.80). Strict success was C 7/52 and D 10/52, a +5.77-point difference (interval -3.78 to +15.38). Those intervals include zero. Retrieval gains were therefore clearer than end-to-end answer gains. Secondary nDCG improved by +0.088 (interval +0.042 to +0.145 on the raw 0-1 scale).

Semantic context sufficiency increases from 19/52 (36.5%) to 25/52 (48.1%). Its secondary paired interval is +0.00 to +24.49 percentage points. The [paired uncertainty table](tables/02_paired_uncertainty.md) preserves all reported intervals, including those crossing or touching zero. Evidence completeness, semantic sufficiency, partial fact F1 and strict answer success are distinct outcomes.

## Overall A-D system comparison - 80 final-test questions

The held-out final test contained 80 questions: 64 answerable and 16 corpus-relative negatives. All 320 A-D responses were scored against approved references using separate correctness, context-grounding and citation judgments. The author performed source-based adjudication with assisted reconciliation; this is not a multi-annotator or independent-judge reliability study.

On answerable questions, macro fact F1 increased from 5.3% for A (LLM alone) to 45.8% for B (vector RAG), 56.2% for C (hybrid RAG) and 58.8% for D (hybrid RAG with the Kosovo KG). Strict success was 0/64, 11/64, 13/64 and 15/64, respectively. F1 rewards partial correctness and completeness and must not be described as the percentage of wholly correct answers.

- B versus A: macro fact F1 +40.55 percentage points; strictly successful answers 11/64 versus 0/64; required facts recovered 96/239 versus 11/239.
- C versus A: macro fact F1 +50.88 percentage points; strictly successful answers 13/64 versus 0/64; required facts recovered 120/239 versus 11/239.
- D versus A: macro fact F1 +53.51 percentage points; strictly successful answers 15/64 versus 0/64; required facts recovered 128/239 versus 11/239.

A falsely abstained on 47/64 answerable questions, compared with B 13/64, C 6/64 and D 8/64. Its short responses and frequent abstention therefore contextualize both its low completeness and its speed. The observed baseline gains apply to this frozen local model and protocol, rather than all possible LLM-only systems.

The answer-quality means above use the 64 answerable questions. The 16 negatives have separate correct scoped-abstention scores: A 0/16, B 5/16, C 3/16 and D 3/16. Do not interpret a 64-question answer-F1 value as accuracy over all 80. Do not merge the 40 exploratory questions into this held-out estimate.

### Hallucination-related errors

Among answerable responses with material claims, macro source-incorrect claim rates are A 51.9% (n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). Macro source-unestablished rates are A 22.1%, B 1.1%, C 2.1% and D 1.9%, with the same defined-response counts. Context-unsupported claim rates are B 33.8%, C 29.5% and D 25.5%; A has no supplied retrieval context. These existing metrics distinguish contradiction, lack of corpus support and lack of supplied-context support. Their conditional denominators vary, and unsupported does not necessarily mean false. These contrasts are descriptive; no new composite endpoint or D-C significance claim is added. See the [hallucination-measures explanation](hallucination_measures.md) for definitions, aggregation and the separate fixed-denominator answer-level measure.

## Generalization, controls, performance and limitations

All-domain citation precision was C 61.4% (62 defined responses) and D 58.0% (63 defined responses), while context grounding was C 70.5% (63) and D 74.5% (62). These conditional macro means have different defined populations. On 12 constitution questions, C had higher macro fact F1 (73.9%) than D (60.8%); the graph benefit was not universal. Correct scoped abstention remained low: A 0/16, B 5/16, C 3/16 and D 3/16.

Controlled warm median client times were A 1.9, B 22.4, C 98.7 and D 111.9 seconds, with 20 questions per system-condition cell. Model-cold medians were 9.8, 34.9, 109.7 and 119.8 seconds. C/D CPU reranking contributed substantial overhead. Sampled summed deployment RSS ranged from 5.01 to 7.37 GiB; it may double-count shared pages and does not measure GPU memory.

Controls constrain causal attribution: complete evidence on 64 answerable final-test questions was D 22/64, flat metadata 21/64 and structure/citation control 22/64. Removing citation edges produced identical final contexts on 120/120 questions; those edges were inactive. These results support the tested graph-augmented pipeline, but do not isolate graph topology as the unique cause. Performance on a small frozen English-language corpus with single-author adjudication does not establish broad legal generalization or publication acceptance.

Across the 20 prescribed stability questions per system, answer prose and final context were identical across main and all three repeats. This measures consistency, not correctness; repeats do not enlarge the independent question sample. Oracle answer accuracy and the fresh 40-question pilot/development semantic scores remain pending and are excluded here.

All numeric entries are sourced from [certified final-test scores](../final_test_results_v1/) and the [verified collection/performance summary](../final_experiment_summary_v1/). No answer, reference, prompt, model, schedule or frozen evaluator was changed.
