# Revised thesis plan: a small semantic graph, strong baselines, and staged evaluation

## 1. Assessment and research objective

**Adopt all five suggestions, with the qualifications below.** They improve feasibility while strengthening the central experiment.

| Suggestion | Decision and reasoning |
|---|---|
| Require semantic relationships | **Accept.** A required, source-verified semantic layer makes the knowledge-graph contribution explicit. Automated extraction remains optional. |
| Preserve the judgment-selection strategy | **Accept.** Continue the existing shortlist review, document selection criteria, and freeze the corpus before constructing final-test questions. |
| Start with 120 questions | **Accept.** This reduces annotation work. It is a feasibility target, not a statistically established minimum. |
| Limit LegalBench-RAG’s validation role | **Accept.** Use it to check retrieval and scoring implementation, not constitutional-law competence. |
| Get A–D working before expanding the ontology | **Accept.** System D first uses a small, verified semantic graph; advanced extraction and graph-ranking refinements come later. |

Two refinements are essential:

- A judgment can contain different outcomes for different articles or issues. Avoid a single case-level `Violation / NoViolation` label.
- Distinguish **mentioning**, **citing**, **assessing under**, and **applying** an article. These relations cannot be inferred interchangeably.

The principal research question remains:

> Does a source-grounded semantic and citation graph improve complete evidence retrieval and factual answer quality over strong lexical-plus-vector retrieval, using the same local language model and context budget?

Generic legal GraphRAG integration already exists. The defensible contribution is the controlled evaluation of a small, auditable graph under local hardware constraints, including its construction effort and failure modes. [LegalGraphRAG, ACL 2026](https://aclanthology.org/2026.acl-long.1738/)

Use two separately reported tracks:

- **Primary:** Kosovo constitutional provisions and explicit findings in constitutional judgments.
- **Secondary:** factual questions about individual constitutions and bounded comparisons between two countries.

Without legal reviewers, evaluate faithful retrieval and reporting of explicit source statements. Exclude legal advice, judgment prediction, and resolving novel legal scenarios from the principal benchmark.

## 2. Finalize the corpus and build A–D end-to-end

### 2.1 Preserve and formalize case selection

**Implementation scope decision, 19 October 2026:** The user chose to include all distinct, usable files already in the local source archive. The candidate index therefore covers 46 unique judgments and 20 constitution texts, using the Italy structured replacement and omitting the byte-identical KI185/23 copy. Repetitive legal issues remain in the corpus. Source, text-quality, and legal-finding review still gate the final benchmark manifest; they do not block building or searching the candidate vector database.

Treat the downloaded judgments as a coverage-first local cohort. Deduplicate identical files and replace unusable sources; do not exclude a distinct readable judgment because its topic overlaps another.

Review the existing local files against publication records. Record actual decision and publication dates; the year in a case identifier is not necessarily the judgment year.

For each candidate, record:

- Explicit constitutional rights and articles discussed.
- Legal issues identifiable from the court’s own wording.
- Substantive findings and operative consequences.
- Procedural context and outcome.
- Citations to other cases.
- Repetition of issues already represented.
- Translation availability and text quality.
- Inclusion or exclusion decision and reason.

Include all distinct readable local texts. Examine source quality, legal-content diversity, shared articles, and citations to describe the resulting corpus, without selecting for expected retrieval gains.

Retain repetitive length-of-proceedings cases and naturally disconnected cases; document their frequency and effects in the evaluation.

Document the duplicate exclusion and Italy replacement. Do not add documents simply to reach a larger count.

**Freeze order:**

1. Publish the selection rubric within the project.
2. Complete source review and deduplication.
3. Freeze the corpus manifest.
4. Build graph annotations from that corpus.
5. Construct and freeze the final-test questions.
6. Freeze system configurations before final evaluation.

Pilot questions may be developed during source review, but pilot system performance must not determine which judgments enter the corpus.

### 2.2 Source material and quality controls

Start from:

- Kosovo Official Gazette records and amendment information.
- Court publication records and complete judgments, including operative clauses and separate opinions.
- Constitute’s structured text, version metadata, and published topic vocabulary where accessible.
- Official Convention text for explicitly referenced ECHR provisions.

Prefer structured constitution text over reconstructing document hierarchy from PDFs. Retain original PDFs for visual checking and provenance.

Resolve the previously identified issues:

- Represent the duplicate joined judgment KI184/23 and KI185/23 once, with both identifiers.
- Replace the defective Italy PDF.
- Distinguish amendment coverage from download and PDF-generation dates.
- Preserve unofficial-translation status.
- Resolve extraction defects before indexing.
- Keep decision, publication, and effective dates separate.

Use explicitly dated snapshots. Do not claim that every constitution reflects current law unless that has been verified.

### 2.3 Canonical data and interfaces

Keep original source bytes immutable.

Maintain:

- A source manifest containing identifiers, URLs, hashes, language, jurisdiction, version, dates, translation status, rights, and selection decisions.
- Canonical normalized text.
- Structural units with stable identifiers and source offsets.
- An SQLite lookup connecting chunks, structural units, and source locations.

For judgments, distinguish applicant submissions, other submissions, court assessment, operative clauses, and separate opinions.

Minimum shared types:

| Type | Required information |
|---|---|
| Evidence | Document version, span identifier, location, text, retrieval method |
| Semantic assertion | Subject, relation, object, attribution, qualification, supporting span, review status |
| Answer | Atomic claims, citations, supporting quotations, abstention status |
| Run | Corpus, graph, model, prompt, software, and configuration fingerprints |

Never place benchmark questions or gold answers in searchable indexes.

### 2.4 Local tools and model policy

Use:

- Python 3.12 and pinned dependencies.
- `pdfplumber`, `pypdf`, and Poppler for PDF handling.
- Chroma for vector storage.
- NumPy exact cosine search as the indexing reference.
- `bm25s` for lexical retrieval.
- RDFLib, NetworkX, and `pySHACL` for graph handling.
- FastAPI and Pydantic for service boundaries.
- Ollama for local generation.
- `ir_measures` and explicit offset-based evidence metrics for evaluation.

Pilot Qwen3.5 4B on the laptop’s approximately 16 GB RAM and 4 GB GPU memory. Use the 2B variant if reliable execution or runtime requires it.

Start with:

- 8,192-token runtime context.
- At most 3,000 evidence tokens.
- At most 768 output tokens.
- Thinking disabled.
- Temperature zero.
- Fixed model digest and quantization.

Keep Llama 2 available, but do not add a full legacy-model comparison to the committed workload.

Begin with the installed Nomic embedding model. Once A–D work, compare it against Harrier 270M and Qwen3 Embedding 0.6B on development data. Follow each model’s documented input formatting and select one model for the principal experiments.

### 2.5 Establish the vector baseline

Use structure-aware chunks:

- Articles and clauses for constitutions.
- Numbered paragraphs for judgments.
- Target 256–512 tokens; maximum 768.
- No crossing document versions, jurisdictions, or attribution boundaries.
- Preserve article numbers, case identifiers, qualifications, and negation.

Compare against one fixed-window configuration: 384 tokens with 64-token overlap.

Supply embeddings explicitly to Chroma. Keep incompatible models and extraction versions in separate collections.

Initial HNSW configuration:

- Cosine distance.
- `max_neighbors = 16`.
- `ef_construction = 200`.
- `ef_search = 100`.

Compare against exact search. Increase search effort on development data if needed; target nearest-neighbour Recall@10 of at least 0.99. Use exact search in the experiments if approximate loss cannot be controlled.

For the strong retrieval baseline:

1. Retrieve 50 BM25 and 50 dense candidates.
2. Deduplicate by source-span identity.
3. Fuse with Reciprocal Rank Fusion, constant 60.
4. Rerank up to 100 candidates with Qwen3 Reranker 0.6B.
5. Pack at most eight evidence spans within 3,000 generator tokens.

Apply explicit jurisdiction and version filters consistently across systems.

### 2.6 First milestone: all four systems working

| System | Initial working pipeline |
|---|---|
| **A** | Question → local LLM → answer |
| **B** | Question → dense Chroma retrieval → evidence → LLM |
| **C** | Question → BM25 + dense retrieval → fusion → reranking → LLM |
| **D** | Question → baseline retrieval + small semantic graph → reranking → LLM |

Implement these on a pilot subset of approximately six judgments and two constitutions before expanding graph extraction.

System D’s initial graph must already contain verified rights, articles, issues, and scoped assessments. A graph-service placeholder does not satisfy this milestone.

Use the same answer schema and logging across A–D. At this stage, straightforward graph traversal is sufficient.

## 3. Make a small semantic knowledge graph mandatory

### 3.1 Required graph content

Maintain three distinct layers:

1. Document structure.
2. Explicit citations.
3. Source-verified semantic relationships.

The third layer is a required deliverable. Its extraction method can be manual, rule-based, or LLM-assisted.

| Relationship | Meaning and evidence requirement |
|---|---|
| `Case → concerns_right → Right` | Supported by identified source wording; retain attribution |
| `Case → concerns_issue → LegalIssue` | Uses a controlled label supported by explicit text |
| `Case → cites → Case` | An explicit case reference, with its location |
| `Assessment → under_article → Article` | Identifies the article addressed by that assessment |
| `Case → has_assessment → Assessment` | Connects the judgment to a scoped assessment |
| `Assessment → merits_outcome → Outcome` | An explicit violation or non-violation finding |

Use `applies_article` only where the court’s assessment supports that stronger meaning. Otherwise use a more precise citation or assessment relation.

Represent:

- Merits outcome.
- Whether an issue was examined separately.
- Admissibility.
- Remedy or operative consequence.

Keep these distinct. “No separate examination” is not “no violation”; a violation finding does not automatically mean the challenged judgment was annulled.

Every selected judgment receives an extraction record showing which required relation types were found, absent, or unresolved. Never manufacture a relationship to meet a coverage target.

### 3.2 Connect cases through shared meaning

Two cases can connect through a validated shared right or issue even when neither cites the other:

`Case A → concerns_issue → ReasonableTime ← concerns_issue ← Case B`

This enables a direct test of semantic retrieval beyond citation navigation.

However:

- A shared topic does not prove that cases are legally equivalent.
- Similar wording does not establish identical legal tests.
- Do not introduce `same_precedent`, `legally_equivalent`, or similar relations without appropriate validation.

Report the naturally occurring number of non-citing case pairs linked through verified concepts. Do not select additional cases merely to create favourable examples.

### 3.3 Keep the ontology small

Use:

- SKOS for labels, aliases, and concept hierarchy.
- PROV-O for derivation.
- Akoma Ntoso principles for document structure.
- A small application vocabulary for rights, issues, and assessments.

Consult LKIF-Core only where it solves a specific modelling need.

Store the canonical graph in RDF/Turtle and generate a NetworkX retrieval projection. Export CSV, GraphML, and one readable thesis figure.

Neo4j, broad ontology engineering, and autonomous extraction agents remain outside the committed implementation.

### 3.4 Validate the mandatory semantic subset

Because the corpus is small, **review every semantic assertion admitted to the principal graph**, including its supporting span, attribution, article identity, and qualification.

Use rules and optional local-LLM extraction to propose assertions. Admit them only after source verification.

This review is source checking by the thesis author, not independent legal review.

Require:

- Complete provenance for admitted semantic assertions.
- Explicit review status.
- Stable article and case identities.
- Separate treatment of allegations and court findings.
- Missing or ambiguous facts recorded as unresolved.
- No question-specific graph additions after benchmark freeze.

Use SHACL for structural validation. Audit a stratified sample of structural and citation edges separately.

If extraction is unreliable, reduce automation and manually curate the bounded semantic subset. Do not silently remove the semantic layer and continue making semantic-KG claims.

### 3.5 Final hybrid retrieval

After A–D work:

1. Seed the graph from the top ten baseline evidence units and identifiers explicitly present in the question.
2. Expand up to two hops through permitted citation and semantic relationships.
3. Exclude generic jurisdiction and institution hubs.
4. Cap expansion at 200 nodes and 20 neighbours per high-degree node.
5. Rank the bounded subgraph using Personalized PageRank, damping 0.85.
6. Map graph results back to source spans.
7. Fuse with ordinary retrieval.
8. Rerank at most 100 candidates.
9. Apply the same eight-span, 3,000-token evidence budget.

The generator receives original source passages. Graph paths remain in the audit trace.

Implement `/search`, `/expand`, and `/answer` as independent local service interfaces. Reject mismatched corpus and graph versions and record fallback behaviour.

## 4. Use a staged, source-grounded evaluation

### 4.1 Initial benchmark: 120 questions

| Split | Kosovo | Comparative | Total |
|---|---:|---:|---:|
| Pilot | 16 | 4 | 20 |
| Development | 16 | 4 | 20 |
| Final test | 64 | 16 | 80 |
| **Total** | **96** | **24** | **120** |

Run and score all 120 questions against A–D under one frozen configuration, preserving answers and evidence traces. Report pilot, development, and final-test results separately. Pilot/development scores are exploratory because those questions informed implementation; the 80-question final split is the held-out evaluation and supplies the predeclared primary comparison. An all-120 summary is descriptive and must state its split composition.

Include 24 corpus-relative unanswerable questions:

- Four in the pilot.
- Four in development.
- Sixteen in the final test: twelve Kosovo and four comparative.

The final test therefore contains 52 answerable Kosovo and twelve answerable comparative questions.

This is a feasible starting design. It does **not** guarantee adequate precision for detecting a five-percentage-point improvement.

Record pilot time for question writing, evidence annotation, source review, relevance assessment, and answer scoring. Examine paired variability and dependence between questions sharing cases.

Treat 240 questions as an uncommitted stretch target. Expansion must be decided and documented before final-test questions are authored or results examined. It must fit the remaining annotation schedule and improve expected precision through additional source coverage, rather than mostly adding paraphrases.

The committed delivery remains 120 unless that feasibility review supports expansion. Never expand because the final result was not statistically significant.

### 4.2 Question composition

The 52 answerable Kosovo test questions target four categories:

- Thirteen direct factual questions.
- Thirteen linked case-and-provision questions.
- Thirteen cross-case questions.
- Thirteen attribution, qualification, and operative-outcome questions.

Include naturally occurring non-citing case pairs within cross-case questions. If the corpus cannot support the planned cross-case count without interpretation or repetition, reallocate the shortfall to direct factual questions before freezing the benchmark and document why.

The comparative test contains six single-country and six two-country answerable questions.

Track query cues separately from question category. A case-number prompt tests retrieval and interpretation of a known judgment; a fact-described prompt tests discovery of the relevant judgment from the facts. Target 26 of the 52 answerable Kosovo final-test questions in each style, spread across the four categories. Include fact-described cross-case questions where their descriptions distinguish the intended judgments without supplying the requested outcome. Identify jurisdiction and indexed version in metadata or the prompt so the applicable corpus scope remains clear. At evaluation time, pass only the question and common jurisdiction/version filters to each system; source-case IDs, gold evidence, and diagnostic variants remain evaluator-only. Check ambiguous fact descriptions against the full corpus before freezing gold. Retain case-number rewrites only as paired diagnostic variants within the same question family; never count variants as independent test items. Report D versus C separately for both styles and their interaction with the four categories, alongside the pooled primary result. Do not select or revise final-test questions after viewing system performance.

Use source passages and the predefined rubric to construct questions. Do not generate the main benchmark by sampling convenient paths from the experimental graph.

### 4.3 Gold evidence and annotation

Each question must have:

- Explicit version and jurisdiction scope.
- Expected atomic facts.
- Required qualifications.
- Source spans with stable offsets.
- Alternative acceptable evidence sets.
- Answerability and ambiguity status.

Represent alternative evidence sets as OR alternatives, with all necessary spans required within each set.

Build gold records from source text independently of graph outputs. Keep graph assertions and benchmark annotations in separate artifacts.

The thesis author reviews and adjudicates the questions against the source PDFs and frozen adjusted text. Record revisions and resolve open decisions before freezing gold; a timed second pass is not required (evaluation protocol Amendment 1, 31 October 2026). Hide system identities during final answer assessment. Disclose that gold annotation has one reviewer.

Keep duplicate proceedings and paraphrase families in one split. Separate primary target case families across splits where feasible. Do not treat every citation-connected case as one group, since common citations could collapse the corpus into a single component.

All systems may search the complete frozen corpus. The held-out material is the question set.

Present answerable and unanswerable questions in the same neutral form. Keep the corpus-relative negative label and source scope in evaluator metadata, not in a negative-only question prefix (evaluation protocol Amendment 3, 31 October 2026). Use the same abstention instruction and jurisdiction/version filters for all questions.

### 4.4 Comparisons and controls

The primary comparison is **D versus C on Kosovo evidence retrieval**.

Use identical generation settings, source access, evidence formatting, and context budgets.

Required supplementary checks:

- A versus B for the proposal’s standalone-versus-vector comparison.
- Gold-context generation to identify generator limitations.
- BM25-only retrieval.
- Structure-and-citation graph versus the full semantic graph.
- Full graph with citation edges removed.
- Flattened semantic metadata retrieval, to distinguish extra curated information from graph structure.

A shuffled-topology control is required only if the thesis makes a topology-specific causal claim. Otherwise keep it as a stretch analysis.

Run these controls as retrieval experiments wherever possible, avoiding several additional complete generation studies.

Count semantic curation time as part of the proposed method’s cost. Do not attribute benefits from additional human annotations entirely to the graph algorithm.

### 4.5 Metrics and analysis

**Primary endpoint**

`AllEvidence@3000`: proportion of answerable questions for which final packed context contains one complete acceptable supporting evidence set.

**Supporting retrieval measures**

- Recall@5, @10, and @20.
- nDCG@10.
- Evidence-span coverage.
- Wrong-jurisdiction and wrong-version rates.
- Results separately for direct, linked, cross-case, and attribution questions.

**Answer measures**

- Grounded factual accuracy.
- Atomic-fact precision, recall, and F1.
- Unsupported assertion rate.
- Citation validity and support.
- Attribution and outcome errors.
- Correct and false abstention.

**Operational measures**

- Cold and warm latency.
- p50 and p95 latency.
- Memory use.
- Indexing and graph-construction time.
- Manual curation and annotation effort.

Pool final top-ten retrieval results for blinded relevance checking. Report assessment coverage and incomplete judgments.

Run the frozen final generation experiment once. Repeat a fixed twenty-question subset three times for stability; repeats are not independent observations.

Report paired differences and 95% confidence intervals. Bootstrap by primary case family, with sensitivity analysis for questions depending on multiple cases. Report comparative uncertainty separately.

Keep five percentage points as an aspirational practical effect, not an effect this sample is guaranteed to detect. Wide intervals require qualified conclusions; a nonsignificant result does not establish equivalence.

### 4.6 External validation and its limits

Use fifty fixed, published LegalBench-RAG examples to check source offsets, retrieval outputs, and scoring behaviour. Do not regenerate the benchmark.

Its repository supplies character-indexed evidence and describes source datasets including ContractNLI, CUAD, MAUD, and PrivacyQA. It also states that benchmark construction uses LLMs. Describe this accurately rather than calling every example independently lawyer-validated. [Official LegalBench-RAG repository](https://github.com/zeroentropy-ai/legalbenchrag)

This check supports evaluation implementation. It does not validate the Kosovo annotations or demonstrate constitutional-law understanding.

The principal correctness evidence remains:

- Official source statements.
- Traceable gold evidence.
- Reviewed semantic assertions.
- Exact-search and metric checks.
- Controlled comparisons.
- Reproducible artifacts.

Source-grounded question design and careful assessment are particularly important because GraphRAG evaluations can otherwise overstate gains. [GraphRAG evaluation study](https://arxiv.org/abs/2506.06331)

## 5. Sixteen-week delivery and acceptance criteria

| Weeks | Required outcome |
|---|---|
| **1–2** | Finalize selection criteria, audit sources, resolve defects and duplicates, freeze corpus, prepare twenty pilot questions |
| **3–4** | Get A–D working end-to-end with a small verified semantic graph; measure runtime and annotation effort |
| **5–6** | Complete vector development comparisons and the required semantic subset across the selected corpus; validate provenance and graph structure |
| **7–8** | Complete the 120-question benchmark, second-pass annotation, graph retrieval, and service integration |
| **9–10** | Tune on development data only; run external scoring and gold-context checks; freeze configurations and analysis protocol |
| **11–12** | Run final experiments, blinded scoring, required retrieval controls, and stability checks |
| **13–14** | Analyse uncertainty and failure modes; write results, limitations, and figures |
| **15** | Finish thesis and reproducibility package; prepare a paper-style manuscript |
| **16** | Reproduce key results, finalize formatting, and prepare the defence |

Write the introduction, related work, corpus methodology, and architecture during development.

Required verification includes:

- Idempotent ingestion and joined-case identity.
- Correct jurisdiction and version boundaries.
- Allegation versus finding separation.
- Article citation versus application separation.
- Mixed outcomes within one judgment.
- Connections between non-citing cases through verified concepts.
- Exact source-location and quotation checks.
- Graph and vector version compatibility.
- Context-budget enforcement.
- Recorded service failures and fallbacks.
- No benchmark answers in indexes or graph-construction prompts.
- Reproducible metrics and run fingerprints.

Deliver the maintained plan, corpus audit, canonical text, rebuildable indexes, mandatory semantic graph, ontology and validation shapes, benchmark and annotation notes, raw experimental outputs, statistical analysis, error report, thesis, and defence materials.

**Defaults:** local inference, English evaluation, Kosovo as the principal experiment, comparative constitutions as a secondary track, no fine-tuning or infrastructure expansion.

**Completion criterion:** every research question receives an evidence-supported answer and the results reproduce. A carefully explained null or negative graph result remains a successful thesis outcome; publication acceptance cannot be guaranteed.
