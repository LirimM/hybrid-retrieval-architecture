# Assessment-scoped graph development probe — 23 October 2026

This is a diagnostic on eleven existing fact-described draft questions, not a frozen benchmark or independently annotated test. The graph annotations and draft evidence sets overlap. Raw retrieval and all 44 A–D responses are in ignored `../artifacts/candidate/qa/fact_described_smoke_11_v3_retrieval.json`; the earlier run is in `fact_described_smoke_11.json`.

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

## Full eleven-question A–D rerun

The remaining answers were generated with the same pinned models, prompts, reranker, and evidence budget. All 44 responses are now saved under the new graph hash and retrieval policy. [assessment_scoped_11_answer_review.md](assessment_scoped_11_answer_review.md) contains every exact answer and the mechanical context checks; the raw JSON retains run IDs, chunk IDs, and model settings.

| Packed-context diagnostic | A | B | C | Assessment-scoped D |
|---|---:|---:|---:|---:|
| All target judgments present | 0/11 | 11/11 | 11/11 | 11/11 |
| One complete *draft* evidence set | 0/11 | 2/11 | 2/11 | 6/11 |
| Abstentions | 4/11 | 1/11 | 0/11 | 0/11 |

A has no retrieved context by design. Compared with the previous eleven-question run, all A, B, and C answer texts and packed evidence sets were identical. D's answer text and packed evidence were identical on 10/11 questions. The remaining D answer (`dev_kosovo_008`) added one passage and changed wording slightly but still omitted Article 32. Thus the narrower top-20 graph retrieval did **not** yield a material answer improvement in this rerun. The top-20 gain did not reliably survive reranking and eight-span packing.

The existing failure patterns remain: C and D omit Article 32 on `dev_kosovo_008`; C omits the substantial-and-compelling-reason test on `dev_kosovo_010`; C reverses the licence holding on `dev_kosovo_011`, while D gives its direction but misses the unexpired-period and compensation/transition qualification. The licence-date question `dev_kosovo_004` remains on hold because the source gives conflicting expiry dates. Several Ollama requests returned HTTP 500 or timed out on the first attempt and succeeded on retry; this reliability issue should be resolved before timed final experiments.

These are selected development prompts whose draft evidence anchors overlap the provisional graph. No final quality score, citation-support rate, or claim of graph superiority follows from this rerun. The next implementation bottleneck is getting complete, issue-specific support into the final packed context and adjudicating claim-level support, followed by the author-reviewed corpus, graph, and benchmark freezes.
