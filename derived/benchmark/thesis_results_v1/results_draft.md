# Results text for thesis integration

## Systems compared with the LLM-only baseline

The held-out final test contained 80 questions: 64 answerable and 16 corpus-relative negatives. All 320 A-D responses were scored against approved references using separate correctness, context-grounding and citation judgments. The author performed source-based adjudication with assisted reconciliation; this is not a multi-annotator or independent-judge reliability study.

On answerable questions, macro fact F1 increased from 5.3% for A (LLM alone) to 45.8% for B (vector RAG), 56.2% for C (hybrid RAG) and 58.8% for D (hybrid RAG with the Kosovo KG). Strict success was 0/64, 11/64, 13/64 and 15/64, respectively. F1 rewards partial correctness and completeness and must not be described as the percentage of wholly correct answers.

- B versus A: macro fact F1 +40.55 percentage points; strictly successful answers 11/64 versus 0/64; required facts recovered 96/239 versus 11/239.
- C versus A: macro fact F1 +50.88 percentage points; strictly successful answers 13/64 versus 0/64; required facts recovered 120/239 versus 11/239.
- D versus A: macro fact F1 +53.51 percentage points; strictly successful answers 15/64 versus 0/64; required facts recovered 128/239 versus 11/239.

A falsely abstained on 47/64 answerable questions, compared with B 13/64, C 6/64 and D 8/64. Its short responses and frequent abstention therefore contextualize both its low completeness and its speed. The observed baseline gains apply to this frozen local model and protocol, rather than all possible LLM-only systems.

## Primary graph-augmented comparison

On the prespecified 52 answerable Kosovo questions, C supplied complete annotated evidence for 9/52 (17.3%) and D for 16/52 (30.8%). The paired D-C difference was +13.46 percentage points (95% case-family cluster-bootstrap interval +1.89 to +25.00; 42 clusters, 5,000 resamples). The shared-case-component sensitivity interval was +3.77 to +23.64 points (25 clusters). This endpoint measures retrieval coverage, not generated-answer accuracy.

Kosovo macro fact F1 was C 52.0% and D 58.3%, a secondary paired difference of +6.26 points (95% unadjusted interval -0.92 to +13.80). Strict success was C 7/52 and D 10/52, a +5.77-point difference (interval -3.78 to +15.38). Those intervals include zero. Retrieval gains were therefore clearer than end-to-end answer gains. Secondary nDCG improved by +0.088 (interval +0.042 to +0.145 on the raw 0-1 scale).

## Other dimensions and limitations

All-domain citation precision was C 61.4% (62 defined responses) and D 58.0% (63 defined responses), while context grounding was C 70.5% (63) and D 74.5% (62). These conditional macro means have different defined populations. On 12 constitution questions, C had higher macro fact F1 (73.9%) than D (60.8%); the graph benefit was not universal. Correct scoped abstention remained low: A 0/16, B 5/16, C 3/16 and D 3/16.

Controlled warm median client times were A 1.9, B 22.4, C 98.7 and D 111.9 seconds, with 20 questions per system-condition cell. Model-cold medians were 9.8, 34.9, 109.7 and 119.8 seconds. C/D CPU reranking contributed substantial overhead. Sampled summed deployment RSS ranged from 5.01 to 7.37 GiB; it may double-count shared pages and does not measure GPU memory.

Controls constrain causal attribution: complete evidence on 64 answerable final-test questions was D 22/64, flat metadata 21/64 and structure/citation control 22/64. Removing citation edges produced identical final contexts on 120/120 questions; those edges were inactive. These results support the tested graph-augmented pipeline, but do not isolate graph topology as the unique cause. Performance on a small frozen English-language corpus with single-author adjudication does not establish broad legal generalization or publication acceptance.

Across the 20 prescribed stability questions per system, answer prose and final context were identical across main and all three repeats. This measures consistency, not correctness; repeats do not enlarge the independent question sample. Oracle answer accuracy and the fresh 40-question pilot/development semantic scores remain pending and are excluded here.

All numeric entries are sourced from [certified final-test scores](../final_test_results_v1/) and the [verified collection/performance summary](../final_experiment_summary_v1/). No answer, reference, prompt, model, schedule or frozen evaluator was changed.
