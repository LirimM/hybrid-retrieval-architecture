# Local hybrid retrieval

Current evaluation closeout: all 120 main questions, prescribed repeats and 96 gold-context answers are adjudicated and scored. Use the [integrated thesis presentation v3](benchmark/thesis_results_v3/README.md) and [final reproducibility handoff](benchmark/reproducibility_handoff_v1/README.md) for current results and offline verification commands. Earlier pending-status passages below and in historical reports describe their preparation stage. No new model run, service startup or manual evaluation batch is needed for the completed evaluation.

`resources/` is the unchanged source archive. Reviewed notes, adjusted source copies, code, model files, and generated indexes live under `derived/`. The eight-document development pilot is frozen in `pilot_freeze.json`. The final 66-document corpus, its vector index, reviewed Kosovo graph, and all 120 reference/evidence gold records are frozen separately. See [fresh evaluation workflow](#fresh-evaluation-workflow) for the current scoring and experiment stage.

The extraction rules, pinned PDF libraries, original-font defect, in-memory ligature repair, provenance checks, and remaining review limits are documented in [extraction_method.md](extraction_method.md).
Judgment `numbered_N` labels are unverified numbering leads: quoted legislation can use the same numbering as Court paragraphs. Generate or verify the source-linked review queue with `derived/.venv/Scripts/python.exe derived/audit_candidate_spans.py` or `derived/.venv/Scripts/python.exe derived/audit_candidate_spans.py --check`. See [review/numbering_example.md](review/numbering_example.md) before treating any candidate judgment span as a Court finding.
For full-corpus graph review, run `derived/.venv/Scripts/python.exe derived/audit_graph_leads.py --check`; the generated section and in-corpus case-mention queues are under `review/`. They are leads for source review and are not loaded as semantic or citation edges.
The 28 in-corpus case mentions have a separate provisional visual attribution pass in `review/case_mention_review.json`. Rebuild and check its isolated RDF/GraphML citation layer with `derived/.venv/Scripts/python.exe derived/build_candidate_citations.py` and `derived/.venv/Scripts/python.exe derived/verify_candidate_citations.py`. This layer is not the final semantic graph and is never loaded by candidate system D.
Run `derived/.venv/Scripts/python.exe derived/transfer_pilot_semantics.py --check` to verify that the eight previously source-checked pilot assessments still resolve to unique spans in the full candidate index. Their mapping is saved in `review/candidate_semantic_seed.json`; it does not cover the remaining judgments.
Run `derived/.venv/Scripts/python.exe derived/build_candidate_graph.py` followed by `derived/.venv/Scripts/python.exe derived/verify_candidate_graph.py` and `derived/.venv/Scripts/python.exe derived/verify_candidate_graph_retrieval.py` to build and check the **development-only Kosovo judgment graph**. Its small application ontology is defined in `kosovo_graph_ontology.ttl`; `candidate_semantic_shapes.ttl` validates the assessment-scoped structure. A case links to an assessment, which links to its right, issue, Kosovo article, and merits outcome. The graph covers 46 judgment nodes, 63 assessments (315 reified semantic assertions), and 25 Court citation occurrences. The 20 constitutions remain in the 66-document Chroma corpus and source manifest, but have no document nodes in this graph. RDF, GraphML, a fingerprinted index, and a 46-judgment semantic coverage CSV are written to ignored `artifacts/candidate/development_graph/`. This original graph retains its provisional status for development and is not loaded into candidate system D by default. The separate author-reviewed promotion is described below.
`prepare_semantic_review.py` writes 46 reproducible judgment packets with source-page section excerpts and case-mention leads under ignored `artifacts/candidate/semantic_review_packets/`; use `--check` to verify the saved packets. The durable `review/candidate_semantic_annotations.json` now contains 55 assistant-checked provisional development assessments across 40 judgments beyond the pilot seed. `validate_candidate_semantics.py` checks exact PDF pages, adjusted-text offsets, chunks, hashes, and review declarations before the graph consumes them. Where issue wording and outcome are in different chunks, both spans are retained. Read [review/semantic_review_method.md](review/semantic_review_method.md) and the numbered semantic round notes under `review/` for the method and current review limits.

## View the development knowledge graph

From the repository root on Windows, run:

```powershell
.\derived\view-graph.cmd
```

The command rebuilds and validates the development graph, writes a self-contained offline HTML file at `derived/artifacts/candidate/development_graph/view.html`, and opens it in your default browser. The focused viewer lists cases on the left; selecting one shows only its proposed findings, direct case citations, and other cases with the same recorded issue. Select a finding or citation to read its source quotation or context and open the original PDF page. No Ollama, Chroma, or API service is needed. The viewer is read-only and does not enable candidate system D. To regenerate without opening the browser, run `derived/.venv/Scripts/python.exe derived/visualize_candidate_graph.py`; `--check` verifies that the saved viewer matches current graph inputs.

For author review, use `review/graph_review_sheet.md` and `review/graph_review_decisions.csv` (`review_id`, `decision`, `reviewed_on`, `pdfverification`). The 63 author-reviewed findings have concise PDF-page verification notes in the last column; the original supplied review is preserved in `review/review_inputs/graph_findings_author_review_2026-10-31.csv`. Accepted citation rows need no repeated note. Put explanations for `revise` or `reject` in `review/graph_review_corrections.csv` under the matching review ID. `prepare_graph_review.py --check` validates these files.

Promote those 91 accepted rows with `derived/.venv/Scripts/python.exe derived/promote_reviewed_graph.py`; run the same command with `--check` to verify the saved freeze against current sources and review decisions. The promoted RDF/GraphML lives under ignored `artifacts/candidate/reviewed_graph/`; the tracked [reviewed graph freeze](review/reviewed_graph_freeze.json), [coverage audit](review/reviewed_graph_coverage.json), and [KI113/21 citation reconciliation](review/ki11321_citation_reconciliation.md) record its fingerprint and limits. The reviewed ontology and SHACL shapes require author status on every admitted finding and citation assertion. Coverage checks operative constitutional article mentions across all 46 judgments, but the graph remains a selected-issue representation; it does not claim every legal issue or provision in each PDF.

## Full candidate index

The user selected all distinct usable local files. `candidate_pipeline.py` verifies each source hash, omits the duplicate KI185/23 PDF and defective Italy PDF, and includes the Italy structured replacement. The 66 cleaned canonical texts are under `adjusted_sources/candidate_text/`; the independent Chroma index, SQLite lookup, exact vectors, and build manifest are under ignored `artifacts/candidate/`. `candidate_layout.json` records constitution body-page ranges, so contents and topic indexes are not embedded. The two verified Constitute font-map defects are repaired in memory before extraction; any other null glyph fails, and other unreadable glyphs are marked `�` and counted.

```powershell
.\derived\start-local.ps1 -Stop -Corpus candidate
derived/.venv/Scripts/python.exe derived/candidate_pipeline.py build
derived/.venv/Scripts/python.exe derived/verify_candidate.py
.\derived\start-local.ps1 -Corpus candidate
Invoke-RestMethod http://127.0.0.1:8001/health
.\derived\start-local.ps1 -Stop -Corpus candidate
```

Ollama must be running for a rebuild. Stop the Chroma/API services before rebuilding; the build resumes an interrupted candidate collection. With the promoted artifact present, the candidate API loads the author-reviewed graph by default and enables A–D; `/health` reports `graph_status=author_reviewed` and the frozen graph hash. After graph promotion, restart the API with `.\derived\start-local.ps1 -Stop -Corpus candidate` followed by `.\derived\start-local.ps1 -Corpus candidate`. If the reviewed artifact is absent, graph retrieval and D return 503. The explicit `-DevelopmentGraph` option loads the older provisional graph for historical experiments. The existing pilot profile supports A–D with its verified small graph; start it with `-Corpus pilot`. Only one profile uses ports 8000/8001 at a time.
If embedding is interrupted after text preparation, use `candidate_pipeline.py build --resume`; it checks source hashes, adjusted-text hashes, chunk offsets, and extraction-version IDs before adding missing vectors. Transient Ollama transport failures receive two bounded retries.

## Setup and build

Use Python 3.12. From the repository root, with Ollama running:

```powershell
py -3.12 -m venv derived/.venv
derived/.venv/Scripts/python.exe -m pip install -r derived/requirements.txt
ollama pull nomic-embed-text
ollama pull qwen3.5:4b
derived/.venv/Scripts/python.exe derived/audit_sources.py
derived/.venv/Scripts/python.exe derived/make_candidate_register.py
derived/.venv/Scripts/python.exe derived/freeze_pilot.py
derived/.venv/Scripts/python.exe derived/pipeline.py build
derived/.venv/Scripts/python.exe derived/build_graph.py
derived/.venv/Scripts/python.exe derived/download_reranker.py
```

The first run downloads the reranker into ignored `derived/models/` and builds ignored data in `derived/artifacts/`. The frozen pilot manifest verifies each original PDF hash. Stop Chroma and the API before a rebuild. `audit/summary.json` and `audit/candidate_register.csv` are screening records, not source or legal verification. `adjusted_sources/` holds the separately sourced Italy XML/text replacement because the original Italy PDF is defective; it is included in the full candidate index but not the pilot.

## Final corpus review gate

The durable review file is `review/candidates.json`, separate from regenerated audit CSVs. Read [review/README.md](review/README.md) for the evidence fields and commands. All 66 usable texts have inclusion decisions and a frozen [source corpus manifest](review/final_corpus_manifest.json) tied to the vector and chronology freezes. `review_workflow.py status` reports source checks separately from graph/benchmark annotation checks. The 33 verified Gazette publication dates and 13 documented unknowns remain distinct. Final benchmark claims still require independently reviewed gold questions, claim/citation adjudication, and evaluation runs.

The 20 pilot and 20 development questions live in separate files under `benchmark/`. Their active ledger records 40 accepted question wordings after the ten reviewed revisions; all 40 reference/evidence gold records are now accepted and frozen separately. The KI185/21 compensation-route spans and Finland Section 21 residual category are source-checked. The eight negatives are reviewed only as corpus-relative abstention cases. Source and ledger checks are available through `apply_pilot_development_review_revisions.py --check`, `verify_pilot_questions.py --check-original-pdfs`, `verify_development_questions.py`, `prepare_question_review.py --check`, and `verify_question_review_decisions.py` under `derived/`. The 80 final-test gold records are accepted and frozen in [benchmark/final_test_gold.json](benchmark/final_test_gold.json), with 155 answerable and 27 negative premise spans, exact source offsets, required qualifications, and complete-set alternatives. Verify with `derived/.venv/Scripts/python.exe derived/freeze_final_test_gold.py check`; see [the gold status report](benchmark/final_test_gold_status.md). The [preparation archive](benchmark/gold_candidates/final_test_2026-11-01/README.md) retains its historical pending fields. Earlier A–D smoke runs do not constitute final results. Keep questions and answers outside Chroma and graph-construction inputs; see [benchmark/README.md](benchmark/README.md), [review/author_review_handoff.md](review/author_review_handoff.md), and `plan.md` §4.

The first author-reviewed graph integration run saved all 11 exact D answers and mechanical context checks in [benchmark/reviewed_graph_11_d_answer_review.md](benchmark/reviewed_graph_11_d_answer_review.md). Its raw resumable run is `artifacts/candidate/qa/fact_described_smoke_11_v7_reviewed_graph.json`. D used the same evidence IDs and produced the same answer text as the preceding development D run on all 11 prompts; this checks admission and reproducibility, not independent accuracy.

The [evaluation protocol](benchmark/evaluation_protocol_v1.md) fixes the final-test design and scoring before final results. The [40-draft review findings](benchmark/draft_question_review_findings_2026-10-31.md) document the original KI185/21 expiry-date conflict; the [applied revision sheet](benchmark/pilot_development_applied_revisions.md) shows its compensation-route replacement and the eight revised negative stems. All 40 pilot/development question wordings are accepted; their reference/evidence gold freeze and approved rubric are complete. The separate 80-record final-test gold freeze is also complete; final-test atomic scoring units and the common experiment run remain. The evaluator is implemented; see [the guide](benchmark/evaluator_v1.md) and [validation report](benchmark/evaluator_validation_v1.md).

The [pilot/development gold freeze](benchmark/pilot_development_gold_freeze.json) and [final ledger](benchmark/pilot_development_gold_final_author_decisions.csv) record all 40 accepts, including the two confirmed amendments. The [120-question inventory](benchmark/benchmark_gold_120_manifest.json) pins both snapshots and the 20/20/80 split membership: 96 answerable questions and 24 corpus-relative negatives. Run `derived/.venv/Scripts/python.exe derived/freeze_pilot_development_gold.py check` to validate both source chains, exact offsets, and gold/inventory hashes. See [current combined status](benchmark/pilot_development_gold_status.md). The original draft files and preparation snapshots retain their historical wording/status. Evaluator v1 now records exact evidence coverage, staged traces, separate correctness/grounding labels, and macro/micro aggregates under a [versioned supplement](benchmark/evaluation_supplement_v1.md). Next complete final-test atomic scoring units/rubric, configuration lock, fresh exploratory scoring calibration, and common A–D runs.

## Run and inspect

```powershell
.\derived\start-local.ps1
Invoke-RestMethod http://127.0.0.1:8001/health
$body = @{ query='What does Article 40 of the Kosovo Constitution guarantee?'; mode='hybrid'; jurisdiction='Kosovo'; top_k=8 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/search -ContentType application/json -Body $body
$answer = @{ question='What does Article 40 of the Kosovo Constitution guarantee?'; system='C'; jurisdiction='Kosovo' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/answer -ContentType application/json -Body $answer
.\derived\start-local.ps1 -Stop
```

Ollama `:11434`, Chroma `:8000`, and the retrieval API `:8001` are three separate loopback processes on one computer. `-Stop` stops Chroma and the API; stop Ollama separately with its own application controls. This is local process distribution, not multi-machine resilience.

`/search` modes are `dense`, `bm25`, `hybrid`, `exact`, and `graph`; `rerank=true` invokes the pinned Qwen3 0.6B reranker on up to 20 candidates. `/expand` returns graph candidates and support paths. The candidate reviewed graph selects issue-scoped assessments from up to four baseline case seeds, retrieves all RDF support spans for each assessment, and crosses to another case only for an explicitly comparative question with the same right, issue, and article. Shared Article 31 or a citation alone does not trigger expansion. The pilot graph retains its earlier two-hop traversal. `/answer` supports A (LLM only), B (dense), C (hybrid plus reranker), and D (hybrid plus graph plus reranker). Candidate D reserves complete support groups from the leading reranked judgment, or two judgments for a comparative prompt, before filling the same eight-span/3,000-token context with ranked spans. This versioned packing policy is logged with the chosen assessment IDs. For a single named article without a named case or comparison, C/D pack that article's retrieved spans together so a page continuation is not lost. Repeated query embeddings are cached in process under the pinned model. A–D share a generator, prompt, context and output limits. Answers log corpus, graph, graph retrieval policy, model, prompt, evidence policy, and generation settings in `artifacts/runs/`; new logs distinguish generator time from total API processing time, which excludes client retries. Cited passages reproduce the exact indexed span text. Generated citations are restricted to supplied evidence IDs but **claim support has not been adjudicated** (`citation_support_checked=false`).

The API checks the embedding digest, pinned generator digest in `model_lock.json`, Chroma count, and graph corpus hash on startup. If a model tag resolves to different bytes, inspect and deliberately update the lock only after review. A supplied wrong `corpus_hash` returns 409. Graph annotations in `graph_annotations.json` cite exact pilot spans and are validated by SHACL. `lookup.sqlite3` maps original source paths, pages, units, and chunk offsets. `artifacts/canonical/` contains extracted source text. `artifacts/chroma/` is the persistent vector database; `exact_vectors.npz` is the exact-search reference.

## Verification and limits

```powershell
derived/.venv/Scripts/python.exe derived/verify.py
derived/.venv/Scripts/python.exe derived/verify_graph.py
```

The source audit found a byte-identical joined judgment under KI184/23 and KI185/23, visually blank pages, and a defective Italy PDF that was subsequently replaced. Constitution extraction excludes marginal topic labels. All 120 reference/evidence gold records are author accepted and frozen. The pilot graph covers six judgments; the author-reviewed Kosovo candidate graph has selected-issue coverage of all 46 judgments. Unknown publication dates and amendment coverage are documented in the frozen corpus. Final quality evaluation remains open; pilot or candidate smoke performance does not establish final thesis results.
## Fresh evaluation workflow

The common runner is `run_experiment.py`. It creates a new hash-bound configuration
before collecting A–D responses, excludes historical answers, records native
evidence stages, and supports explicit resume within that same experiment.
The main run is 120 questions × four systems; calibration does not replace any
main response. See [execution supplement](benchmark/experiment_supplement_v1.md)
for configuration, cache/timing policy, repeat design, commands and remaining controls.
Use [calibration v2](benchmark/fresh_calibration_v2/README.md) for the current
fresh answer/context review after the jurisdiction-aware article-packing fix.
The separate v1 archive retains the before-fix baseline; no responses are mixed.

The [approved v2 scoring sidecar](benchmark/final_test_atomic_units_v2.status.md)
contains 239 units from the 64 answerable final references after the reviewed
remedy/non-annulment split; 16 negatives have no answer-fact points. The
[reconciled calibration](benchmark/scoring_review_reconciliation_v1/README.md)
imports all 52 fact labels and completes all 15 context judgments. Seven answer
claim inventories are complete; 17 still need detailed source/citation fields.
The [v2 supplement](benchmark/evaluation_supplement_v2.md) records the qualification
clarification. Use `final_test_atomic_units_v2.approved.json` for the future main lock.
