# Evaluation methods

## Study design and comparison objective

The evaluation compared four fixed configurations of a local question-answering system to examine the contribution of retrieval and a focused legal knowledge graph. The principal comparison concerned complete evidence supplied by hybrid retrieval with and without the graph. Generated-answer quality, source support, citation quality, abstention and operational cost were evaluated separately. This separation avoided treating a retrieval improvement as sufficient evidence of improved answer correctness.

The evaluation protocol and numbered supplements specified the reporting populations, scoring rules, primary endpoint and experiment configuration before the common final experiment. The protocol was an internally versioned design specification; no external preregistration is claimed. The final analysis retained the original systems and responses. Findings from the test and diagnostic controls were not used to select a replacement configuration for the reported main experiment.

The separation of retrieval and generation diagnostics is consistent with the evaluation perspective of [Ru et al. (2024)](https://proceedings.neurips.cc/paper_files/paper/2024/hash/27245589131d17368cccdfa990cbf16e-Abstract-Datasets_and_Benchmarks_Track.html). Assessing correctness and citation support separately is also consistent with [Gao et al. (2023)](https://aclanthology.org/2023.emnlp-main.398/). The present study used its own approved source intervals, atomic facts and author-adjudicated labels. It did not execute those frameworks' automatic evaluators or claim numerical equivalence to their published metrics.

## Corpus and graph scope

The frozen corpus contained 66 English-language document snapshots: 46 decisions of the Constitutional Court of Kosovo and 20 constitutions. Court decisions were obtained from the Court's website; most constitution snapshots originated from the Constitute Project. Italy used a replacement English PDF published by the Italian Constitutional Court. These were evaluated as frozen English snapshots, without assuming that every translation was an authoritative legal text or that every snapshot represented subsequently amended law.

Original PDF files were retained. Extraction adjustments were stored separately, with source hashes, adjusted-text hashes, PDF-page anchors and character offsets. The reviewed vector corpus contained 6,473 chunks. All retrieval configurations searched this same document collection. Expected source documents were not supplied as question-specific retrieval filters.

The graph represented selected issues within the 46 Kosovo judgments. Its approved representation contained 63 assessments, 315 reified semantic assertions and 25 Court-citation occurrences. An assessment connected a case with its right, issue, constitutional article and recorded outcome, supported by source passages. The 20 constitutions remained available to ordinary retrieval but did not have document nodes in this focused court graph. Schema and provenance validation established structural consistency and source anchoring; they did not independently establish legal truth or exhaustive coverage of every issue in a judgment.

## Systems and execution configuration

| System | Configuration | Main comparison role |
|---|---|---|
| A | The local language model, with no supplied documents | Model-only baseline |
| B | Dense vector retrieval from Chroma and evidence-conditioned generation | Vector-RAG baseline |
| C | Hybrid retrieval, including dense, lexical and structural candidates, followed by reranking and context packing | Stronger retrieval baseline |
| D | Hybrid retrieval and reranking with the reviewed Kosovo graph and assessment-support packing | Graph-augmented configuration |

All configurations used the same locked `qwen3.5:4b` generator. The generator options fixed temperature to zero, the model context setting to 8,192 tokens and the maximum predicted output to 768 tokens. JSON output was requested and the model's thinking mode was disabled. C and D used `Qwen/Qwen3-Reranker-0.6B` at a pinned revision. The actual generator digest, model files, code fingerprints, request settings and execution schedule were recorded in configuration locks.

B–D shared the evidence-conditioned generation prompt. A used a no-document prompt that requested an answer from existing knowledge and permitted uncertainty. A therefore represented this particular local model and prompting condition, rather than the best achievable performance of all model-only approaches. All configurations received the same question and common instruction against inferring an event solely from a question's presupposition. Gold facts, answerability labels, expected document identifiers and reference answers were not sent to the main answering API. Jurisdiction and version request filters were empty for all four systems. C and D could still use the question's expressed jurisdiction in their existing named-article policy.

Evidence contexts were limited to eight passages and 3,000 estimated evidence tokens. The estimate counted matches of `\w+|[^\w\s]` in the supplied passage text. It included punctuation and repeated overlapping text, but excluded prompt instructions and evidence headers. This estimate was distinct from the generator's own tokenizer and full context-window setting. A source mismatch or budget violation invalidated a response rather than silently truncating it during evaluation.

Requests were sequential. System order rotated across successive questions using ABCD, BCDA, CDAB and DABC. Query-embedding and reranker-score caches were cleared before each measured main request, while loaded weights could remain resident. A generic C warm-up was excluded from scoring. Resumption used the same locked schedule and retained validated saved responses; it did not choose a more favorable answer from repeated attempts. The common main run retained four JSON-parse failures and four generation-limit hits as recorded diagnostics rather than selecting replacement answers. These are event counts and need not identify disjoint responses.

## Benchmark composition and hold-out boundary

The benchmark contained 120 questions divided into 20 pilot, 20 development and 80 final-test questions. Pilot and development questions informed implementation and were treated as exploratory. The final test contained 64 answerable questions and 16 corpus-relative negatives. Its answerable subset comprised 52 Kosovo questions and 12 constitution questions. The Kosovo subset contained 13 questions in each of four categories: direct factual, linked case/provision, cross-case, and attribution or outcome. It also contained 26 explicit-case-identifier prompts and 26 fact-described prompts. The 12 answerable constitution questions comprised six single-country and six two-country questions.

Only the questions were held out. The final-test source documents were available in the frozen retrieval collection, and the graph already represented the selected court corpus. Consequently, this design tested new questions against a fixed knowledge base; it did not test transfer to newly acquired judgments or unseen jurisdictions with an expanded graph.

Answerable records contained an approved reference, mandatory fact units, qualifications and at least one complete source-evidence set. Source evidence used a document identifier, PDF page and half-open adjusted-text character interval, `[start, end)`. The approved scoring sidecar contained 239 mandatory fact units for the 64 answerable final-test questions. The pilot/development records added 78 units, giving 317 across the 96 answerable questions. Qualifications remained separate strict-success conditions and did not create duplicate fact-recall points.

The 24 negative questions across all splits requested facts not established by the frozen corpus. Final-test negatives comprised 12 Kosovo and four constitution questions. Negative adjudication concerned corpus support rather than the nonexistence of an event in the world. Questions used neutral presentation without a negative-only scope prefix. Negative items were excluded from answerable fact-F1 and strict-success denominators and assessed separately for correctly scoped abstention.

## Source-based annotation and adjudication

The thesis author adjudicated question wording, reference substance and generated-output labels against the PDFs and frozen adjusted texts, with assisted source checking and reconciliation. This was a single-author design. Accepted source-based proposals were recorded as author-adjudicated judgments; the assistance was not treated as a second independent annotation pass or as inter-annotator agreement.

Context review was organized before answer review using packets with opaque response identifiers and hidden system identities. Packets contained the question, approved facts and qualifications, reference evidence and actual supplied E-labelled passages. Reconciliation and final author acceptance were retained separately from the initial worksheet. Because the same author contributed to corpus, graph and benchmark preparation, packet blinding did not make the complete research process independent of system design.

Required facts in each generated answer were labelled correct, missing or contradicted; only correct earned credit. Every material claim in the actual answer prose was inventoried with a literal quotation, source references and a rationale. Repeated assertions were deduplicated while distinct propositions were retained. The generator's separate claims array was not accepted as a complete inventory of the prose. Source correctness was labelled correct, incorrect or not established. Grounding was assessed separately against the passages actually supplied to that response. A source-correct claim could therefore remain unsupported by the supplied context.

Qualifications were judged according to their role. An essential positive qualification had to be conveyed, whereas a prohibition was satisfied by avoiding the prohibited assertion. A scope note did not automatically require repeated boilerplate. The same boundaries and rules applied across systems. Review records were bound to the response, source intervals, gold inventory and scoring-unit hashes. Pending judgments were represented as missing values rather than zeros; all planned main, repeat and oracle reviews were complete at final reporting.

## Primary endpoint: complete annotated evidence

The prespecified primary endpoint was the paired D-minus-C difference in `AllEvidence@3000` over the 52 answerable Kosovo final-test questions. For each question, an approved evidence set specified passages that jointly supported the reference. Sets were alternatives: supplying every required span in any one complete set was sufficient.

For a response, the evaluator merged the supplied character intervals within each document. A required span counted as covered only when its entire interval was contained in that union. Adjacent intervals could combine, but a gap could not be ignored. `AllEvidence@3000` equalled one if at least one complete approved set was covered under the context budget and zero otherwise. It measured complete annotated evidence in the final supplied context, rather than semantic answer accuracy or whether a relevant document appeared somewhere among retrieved candidates.

The primary gold sets remained fixed after system outputs were observed. Secondary semantic context review could recognize sufficient alternative evidence without modifying exact coverage. Evidence-span recall at 5, 10 and 20 measured the maximum fraction of an approved set's spans fully covered in the first k reranked candidates; final-context span recall used the actual packed context. These measures were distinct from document recall and required-fact recall.

## Answer quality, grounding and abstention metrics

For answerable question q, let G_q be the number of required facts, T_q the number correctly conveyed, M_q the number of material generated claims and C_q the number of source-correct generated claims. The evaluator calculated

$$
R_q = T_q/G_q, \qquad
P_q = \begin{cases} C_q/M_q & M_q>0,\\0 & M_q=0,\end{cases}
$$

$$
F1_q = \begin{cases}2P_qR_q/(P_q+R_q)&P_q+R_q>0,\\0&\text{otherwise}.\end{cases}
$$

This fact F1 combined required-fact recall with source-correct material-claim precision. It was neither lexical token-overlap F1 nor the proportion of entirely correct answers. T_q and C_q did not necessarily match: a correct generated claim could convey additional source-supported information beyond a mandatory unit, while one unit could involve a qualified or composite proposition.

Strict answer success required every mandatory fact to be correct, all qualifications to be satisfied, at least one material claim, every material claim to be source-correct, an answered rather than abstained or mixed response, and valid generated JSON. Grounded answer success for B–D additionally required every material claim to be supported by the supplied context. Correct citation support was measured separately and was not an additional condition of the frozen strict or grounded-success definitions.

Semantic context sufficiency was one when every fact and applicable qualification was supported by the actual supplied passages, or a qualification was explicitly adjudicated not required for context support. Any unsupported required unit made the context insufficient. The judgment did not depend on whether the generated answer used the evidence successfully. A and negative questions had no semantic context-sufficiency score.

Three distinct claim-error measures were retained: source-incorrect claims divided by M_q, source-unestablished claims divided by M_q, and supplied-context-unsupported claims divided by M_q. Context faithfulness was the proportion of material claims supported by the supplied context. These were complementary operational measures of factual error and support, without a new composite hallucination score. Source-unestablished did not mean proven false outside the corpus, and context-unsupported did not necessarily mean source-incorrect.

Answer behaviour was read from the prose and labelled answered, abstained or mixed. Correct negative abstention required explicit uncertainty with appropriate corpus-relative scope, satisfied qualifications, and no source-incorrect or unestablished material assertion. A cautious introduction followed by invented facts did not pass. On answerable items, abstained and mixed responses counted as false abstentions.

## Citation support, ranking and aggregation

Citation assessment retained emitted identifiers before filtering, including E labels in the prose. A claim-citation group contained one or more emitted labels judged jointly against a material claim. Invalid identifiers could not support a claim; unassigned emitted identifiers counted as unsupported groups. Citation precision was the number of supported groups divided by the assessed groups. Citation coverage was the number of material claims with at least one supporting group divided by all material claims. A factual answer without supporting citations received zero coverage; no emitted groups meant citation precision was undefined. A had no applicable citation or retrieved-context score.

Pooled nDCG@10 used a shared union of the B–D reranked top-ten passages. Each pooled passage received an author-adjudicated relevance grade of zero, one or two. Gain was `2^grade - 1`, discounted by `log2(rank + 1)`, and the ideal ranking was constructed from the same judged pool. An unjudged pool entry prevented scoring rather than defaulting to irrelevance. An all-zero ideal gain made nDCG undefined. This was relevance within the pooled candidates, without exhaustive relevance judgments for the entire corpus. The completed main evaluation contained 1,605 passage grades.

Macro scores averaged per-question values equally. Macro fact F1 was the mean of F1_q, rather than the harmonic mean of mean precision and recall. Micro precision pooled correct and total material claims; micro recall pooled correct and required facts; micro F1 combined those pooled ratios. Claim rates were undefined for responses without material claims and citation precision was undefined without assessed groups. Such cases were retained as not applicable, rather than being assigned perfect grounding or zero error. Every conditional metric retained its number of scored responses. Answerable abstentions still contributed zero fact F1. Negative questions were evaluated in their separate population.

## Paired uncertainty and diagnostic controls

The primary effect was the difference between D and C on the same 52 questions, expressed in percentage points. The analysis used 5,000 paired cluster-bootstrap resamples with seed 20261031. Clusters followed the declared primary-case family, producing 42 primary clusters. A sensitivity analysis grouped questions into connected components sharing source cases, producing 25 clusters. Percentile 95% intervals, wins, losses and ties were retained. Questions in cross-case comparisons could share sources beyond the primary family, motivating the sensitivity analysis.

Secondary paired intervals were reported with their conditional pair counts and without multiplicity adjustment. They were descriptive and did not create additional confirmatory endpoints. A difference whose interval included zero was not interpreted as equivalence. Pilot/development, the combined 120-question description and oracle comparisons did not replace the original held-out inference or add independent observations.

Ordered evidence traces recorded retrieval branches, fusion, reranking, graph support, packing input and final context. Exact-evidence deficits were classified by the earliest recorded stage without a complete annotated set: absence from the retrieval pool, loss before reranking, or loss in selection or packing. These were observations about annotated support under the implemented pipeline, rather than proof that no semantically sufficient alternative existed or a direct measurement of internal reasoning.

Four controls were run at retrieval level: BM25 only, structure/citation support, D without citation edges, and flat semantic metadata. The flat control used the same reviewed assessment rows and source associations without semantic edge joins. All controls retained the corpus and context budget. They were used to examine alternative explanations for D's retrieval performance; no generated-answer superiority was inferred for controls that had no answer-generation condition.

The gold-context control supplied the first approved complete evidence set, in frozen order, that fitted the common budget. It used the same locked RAG prompt and generator settings, without reference-answer text. Its 96 saved answers covered 16 pilot, 16 development and 64 final-test questions; 24 negative requests were not applicable. Contexts, facts, qualifications, claims and citations were adjudicated using the same definitions. Complete annotated coverage was guaranteed by construction, whereas semantic sufficiency and answer quality were assessed separately. These matched-question diagnostic comparisons were descriptive and were not treated as an accuracy ceiling.

## Stability, performance and reproducibility

Three additional A–D repetitions used a prespecified subset of 20 final-test questions, comprising 18 answerable items and two negatives. These produced 240 additional responses and measured repeat consistency, without increasing the independent question count. Where complete review inputs were identical to an approved main response, labels were transferred only after checking the question, scoring units, answer, ordered source intervals, grounding inputs and relevance pool. Separate target bindings and source-label proofs preserved that reuse provenance.

Performance was measured separately on the same 20-question subset under model-cold and warm conditions, giving 20 observations in each system-condition cell and 160 responses overall. Model-cold requests verified unloading of the pinned Ollama models and released reranker weights; they did not clear the operating-system page cache or restart all services. Warm requests retained loaded state and could benefit from internal prompt caching. Client elapsed, API and generation times were retained separately, with linearly interpolated p50 and p95 summaries.

Deployment measurements used a Windows host with an Intel Core i7-12700H processor, 20 logical processors, 16,849,293,312 bytes of physical memory, and an NVIDIA GeForce RTX 3050 Ti Laptop GPU with 4,096 MiB reported memory. CPU reranking contributed to C/D execution cost. API, Chroma and Ollama processes and their children were sampled at 250 ms intervals. Summed resident-memory peaks could double-count shared pages and did not measure peak GPU memory. The three services ran on loopback interfaces on one computer; this established process separation, without testing multi-machine distribution, resilience or concurrent production throughput.

The complete collection retained 480 main, 240 repeat, 96 oracle and 160 performance generations, totalling 976. The 600 control requests comprised 480 retrieval-only requests, 96 oracle generations and 24 negative oracle N/A requests. Separate raw bundles, approved labels, source hashes and code/configuration locks were archived. Fresh-directory verification reproduced all 816 main, repeat and oracle score rows and the existing primary and secondary uncertainty using saved data and Python's standard library, without model services. This demonstrated preservation and score reproducibility, without claiming identical model re-generation on a different machine. Historical extraction, embedding and author-curation times were not measured and were not inferred from later reconstruction costs.
