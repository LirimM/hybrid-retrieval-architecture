# Adjudicated gold-context diagnostic

All 96 saved oracle answers and corresponding contexts are adjudicated: 16 pilot, 16 development and 64 final-test. The 24 negative gold-context requests were N/A and have no generated oracle answer. This is a separate control condition, not a fifth production system, a new test set, or a replacement for any A-D response.

| Metric | Pilot (16) | Development (16) | Final test (64) | All 96 descriptive |
|---|---|---|---|---|
| Complete annotated context | 100.0% (n=16) | 100.0% (n=16) | 100.0% (n=64) | 100.0% (n=96) |
| Semantic context sufficient | 93.8% (n=16) | 87.5% (n=16) | 96.9% (n=64) | 94.8% (n=96) |
| Strict answer success | 62.5% (n=16) | 37.5% (n=16) | 39.1% (n=64) | 42.7% (n=96) |
| Grounded answer success | 62.5% (n=16) | 37.5% (n=16) | 39.1% (n=64) | 42.7% (n=96) |
| Macro fact F1 | 95.4% (n=16) | 91.7% (n=16) | 80.2% (n=64) | 84.7% (n=96) |
| Macro fact recall | 94.8% (n=16) | 91.2% (n=16) | 77.3% (n=64) | 82.5% (n=96) |
| Macro source-correct claim precision | 97.9% (n=16) | 95.1% (n=16) | 91.1% (n=64) | 92.9% (n=96) |
| Macro claim grounding | 97.9% (n=16) | 98.8% (n=16) | 91.6% (n=64) | 93.8% (n=96) |
| Macro source-incorrect claim rate | 0.0% (n=16) | 1.2% (n=16) | 5.4% (n=64) | 3.8% (n=96) |
| Macro source-unestablished claim rate | 2.1% (n=16) | 3.6% (n=16) | 3.5% (n=64) | 3.3% (n=96) |
| Macro context-unsupported claim rate | 2.1% (n=16) | 1.2% (n=16) | 8.4% (n=64) | 6.2% (n=96) |
| Macro citation precision | 88.5% (n=16) | 67.8% (n=16) | 59.2% (n=64) | 65.5% (n=96) |
| Macro citation coverage | 97.9% (n=16) | 80.0% (n=16) | 60.4% (n=64) | 69.9% (n=96) |
| False abstention | 0.0% (n=16) | 0.0% (n=16) | 0.0% (n=64) | 0.0% (n=96) |


## Final-test domain breakdown

| Metric | Kosovo judgments (52) | Constitutions (12) |
|---|---|---|
| Complete annotated context | 100.0% (n=52) | 100.0% (n=12) |
| Semantic context sufficient | 96.2% (n=52) | 100.0% (n=12) |
| Strict answer success | 34.6% (n=52) | 58.3% (n=12) |
| Macro fact F1 | 77.7% (n=52) | 90.8% (n=12) |
| Macro claim grounding | 91.6% (n=52) | 91.5% (n=12) |
| Macro citation precision | 53.7% (n=52) | 83.2% (n=12) |


## Macro versus micro

Macro averages per-question scores equally. Micro pools the declared fact/claim/group counts; the two Fact F1 numerators are intentionally different. All denominators remain explicit in metrics.json.

| Population | Correct/required facts | Correct/material claims | Micro fact F1 | Micro grounding | Supported/assessed citation groups |
|---|---|---|---|---|---|
| pilot | 32/34 | 30/31 | 95.4% | 96.8% | 33/40 |
| development | 40/44 | 49/52 | 92.5% | 98.1% | 45/68 |
| final_test | 190/239 | 164/184 | 84.0% | 89.7% | 101/189 |
| final_test_kosovo | 151/196 | 131/146 | 82.9% | 90.4% | 72/151 |
| final_test_constitutions | 39/43 | 33/38 | 88.7% | 86.8% | 29/38 |
| pilot_development_exploratory | 72/78 | 79/83 | 93.7% | 97.6% | 78/108 |
| all_96_diagnostic_descriptive | 262/317 | 243/267 | 86.6% | 92.1% | 179/297 |


## Interpretation

Exact gold-set coverage is guaranteed by the saved control construction; semantic sufficiency is independently adjudicated. The approved context limitations below are retained without changing gold or the primary AllEvidence endpoint. Sufficient context also does not guarantee that the generator conveys every fact/qualification or avoids extra errors.

| Population | Sufficient context but failed strict answer | Responses with malformed emitted IDs |
|---|---|---|
| pilot | 5/15 sufficient contexts | 0/16 |
| development | 8/14 sufficient contexts | 3/16 |
| final_test | 37/62 sufficient contexts | 22/64 |
| final_test_kosovo | 32/50 sufficient contexts | 21/52 |
| final_test_constitutions | 5/12 sufficient contexts | 1/12 |
| pilot_development_exploratory | 13/29 sufficient contexts | 3/32 |
| all_96_diagnostic_descriptive | 50/91 sufficient contexts | 25/96 |


Source correctness, context grounding and citation validity are distinct. Raw span/case IDs are preserved and invalid under the frozen E-identifier rule; low citation scores do not by themselves imply false prose. No citation normalization, system tuning or new generation was performed.

The gold-context condition is a reference-fed diagnostic with the same locked RAG prompt/model/options and first eligible approved evidence set. It is not a guaranteed accuracy ceiling: sets can omit semantically required detail, generations differ, and hand-coded required units are strict. The same questions already occur in the main experiment, so oracle responses add no independent observations. Pilot/development and mixed-96 results remain exploratory/descriptive.

[Matched C/D comparisons](comparison_main_vs_oracle.md) are descriptive diagnostic tables only. The original held-out 80-question report, 52-question primary D-C endpoint and paired uncertainty remain unchanged. Oracle ranking/nDCG and negative-answer accuracy are N/A; the 96 answers have no retrieval ranking or negative-generation population.
