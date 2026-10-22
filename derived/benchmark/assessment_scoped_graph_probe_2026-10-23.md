# Assessment-scoped graph development probe — 23 October 2026

This is a diagnostic on eleven existing fact-described draft questions, not a frozen benchmark or independently annotated test. The graph annotations and draft evidence sets overlap. Raw retrieval and selected answer responses are in ignored `../artifacts/candidate/qa/fact_described_smoke_11_v3_retrieval.json`; the earlier run is in `fact_described_smoke_11.json`.

The candidate graph now uses `../kosovo_graph_ontology.ttl` and `../candidate_semantic_shapes.ttl`. It represents each right, issue, article, and outcome through an issue-scoped assessment. Development retrieval starts from at most four hybrid-retrieved judgment seeds. It returns assessment evidence spans, follows a shared issue only for a comparative query, and never expands on a generic article or provisional citation alone. The pilot graph retains its prior policy.

| Retrieval diagnostic | C hybrid | Earlier D graph | Assessment-scoped D graph |
|---|---:|---:|---:|
| Complete draft evidence set in top 20 | 2/11 | 11/11 | 11/11 |
| Complete draft evidence set in top 8 | 1/11 | 7/11 | 8/11 |
| Mean distinct source documents in top 20 | 6.00 | 5.91 | 4.09 |

These figures show that the new graph policy keeps the same development evidence coverage while narrowing the returned document set in this small probe. They do not measure independent answer accuracy or prove a KG advantage: the questions and their evidence anchors were developed alongside the graph. The final D-versus-C evaluation still requires corpus/graph freeze, independent gold, author review, and claim-level citation adjudication.

## Generated-answer probes

Two C–D answer pairs used the same pinned Qwen3.5 4B generator, CPU reranker, and eight-span/3,000-token evidence policy. Exact answers, cited passage IDs, and packed evidence are saved in the raw run file named above.

| Draft question | C | Assessment-scoped D |
|---|---|---|
| `dev_kosovo_001` retroactive SMS | Correctly distinguished Article 36 privacy violation from no Article 31 fair-trial violation. | Same answer and identical eight evidence spans, all from KI113/21. |
| `dev_kosovo_011` Gjakova restriction versus early licence termination | Incorrectly stated that the licence revocation did not violate Article 46. | Identified an Article 46 deprivation in the licence case and the unresolved restriction in Gjakova, but omitted the required unexpired-licence-period and compensation/transition qualification. |

Neither system supplied the source-conflict qualification about the SMS judgment's English operative label. D's two-case answer is directionally better on the licence holding but is still incomplete; cited evidence IDs have not been adjudicated claim by claim. Two Ollama generation requests returned HTTP 500 on the first attempt and succeeded on the runner's retry. These two selected probes cannot establish a comparative accuracy rate.
