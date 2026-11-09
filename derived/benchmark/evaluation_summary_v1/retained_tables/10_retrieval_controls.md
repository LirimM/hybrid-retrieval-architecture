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
