# Local pilot index

This folder contains every generated or adjusted file. `resources/` remains the byte-for-byte source archive. The eight PDFs in `pilot.json` are an **unreviewed pilot shortlist**, not the frozen thesis corpus. `artifacts/` is generated and ignored by Git.

## Build

Use Python 3.12. On this machine the isolated interpreter is `derived/.venv/Scripts/python.exe`; the system `python` is Python 2.7. The environment was created with the bundled 3.12 runtime and `--system-site-packages`, then `derived/requirements.txt` was installed. For another machine, create a Python 3.12 virtual environment and install that requirements file. Ollama must serve `nomic-embed-text` at `127.0.0.1:11434`.

From the repository root:

```powershell
derived\.venv\Scripts\python.exe derived\pipeline.py build
.\derived\start-local.ps1
Invoke-RestMethod http://127.0.0.1:8001/health
$body = @{ query='freedom of expression'; jurisdiction='Kosovo'; mode='hybrid'; top_k=5 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/search -ContentType 'application/json' -Body $body
.\derived\start-local.ps1 -Stop
```

The three local processes are Ollama (embeddings, 11434), Chroma (vector database, 8000), and the retrieval API (BM25 plus vector fusion, 8001). The API rejects a mismatched `corpus_hash`; it also checks the Ollama model digest and Chroma count on startup. This is process-level distribution on one computer, not multi-node fault tolerance. Startup uses loopback ports only.

`artifacts/source_manifest.json` holds PDF hashes and unresolved source metadata. `artifacts/canonical/` holds extracted text. `lookup.sqlite3` maps documents, structural units, chunks, pages, and character offsets. `chroma/` is the persistent vector database, and `exact_vectors.npz` is the exact-search reference. Build inputs and model identity are recorded in `build.json`.

Current scope stops at pilot vector and lexical retrieval. It does not yet include corpus review, verified semantic graph assertions, reranking, generation, benchmark data, or final-test use. `mode=exact` is available for nearest-neighbour comparisons. The API returns original passages with provenance; its hybrid mode uses Reciprocal Rank Fusion with constant 60.

Before promoting the index to experiments, review source records, resolve extraction defects, freeze a versioned corpus manifest, and rebuild under a new corpus hash. In particular, Constitute PDF generation dates are not legal effective dates, and court case identifiers do not establish decision dates.
