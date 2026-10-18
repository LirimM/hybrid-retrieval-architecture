# Local development pilot

`resources/` is the unchanged source archive. Reviewed notes, adjusted source copies, code, model files, and generated indexes live under `derived/`. The eight-document development pilot is frozen in `pilot_freeze.json`; the **final thesis corpus is not frozen**.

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

The first run downloads the reranker into ignored `derived/models/` and builds ignored data in `derived/artifacts/`. The frozen pilot manifest verifies each original PDF hash. Stop Chroma and the API before a rebuild. `audit/summary.json` and `audit/candidate_register.csv` are screening records; unresolved candidates require source review before final selection. `adjusted_sources/` holds a separately sourced Italy XML/text candidate because the original Italy PDF is defective; it is not part of the pilot index.

## Final corpus review gate

The durable review file is `review/candidates.json`, separate from regenerated audit CSVs. Read [review/README.md](review/README.md) for the evidence fields and commands. `review_workflow.py status` checks all original source hashes, the Italy replacement text, duplicate treatment, and selection coverage. `review_workflow.py freeze` currently refuses to write a final manifest because 66 candidate decisions remain pending. The existing pilot index stays a development artifact until a reviewed final manifest is frozen and the index/graph are rebuilt from it.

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

`/search` modes are `dense`, `bm25`, `hybrid`, `exact`, and `graph`; `rerank=true` invokes the pinned Qwen3 0.6B reranker on up to 20 candidates. `/expand` returns bounded two-hop graph candidates and support paths. `/answer` supports A (LLM only), B (dense), C (hybrid plus reranker), and D (hybrid plus graph plus reranker). For a single named article without a named case or comparison, C/D pack that article's retrieved spans together so a page continuation is not lost. A–D share a generator, prompt, context and output limits. Answers log corpus, graph, model, prompt, evidence policy, and generation settings in `artifacts/runs/`. Cited passages reproduce the exact indexed span text. Generated citations are restricted to supplied evidence IDs but **claim support has not been adjudicated** (`citation_support_checked=false`).

The API checks the embedding digest, pinned generator digest in `model_lock.json`, Chroma count, and graph corpus hash on startup. If a model tag resolves to different bytes, inspect and deliberately update the lock only after review. A supplied wrong `corpus_hash` returns 409. Graph annotations in `graph_annotations.json` cite exact pilot spans and are validated by SHACL. `lookup.sqlite3` maps original source paths, pages, units, and chunk offsets. `artifacts/canonical/` contains extracted source text. `artifacts/chroma/` is the persistent vector database; `exact_vectors.npz` is the exact-search reference.

## Verification and limits

```powershell
derived/.venv/Scripts/python.exe derived/verify.py
derived/.venv/Scripts/python.exe derived/verify_graph.py
```

The source audit found a byte-identical joined judgment under KI184/23 and KI185/23, visually blank pages, and a defective Italy PDF. The pilot constitution extraction now excludes marginal topic labels and carries article labels across pages; its article text still needs manual quality review before becoming gold evidence. The graph covers the six pilot judgments only. Candidate source URLs, publication dates, amendment coverage, full corpus selection, benchmark questions, and quality evaluation remain open gates. Do not treat pilot performance as final thesis results.
