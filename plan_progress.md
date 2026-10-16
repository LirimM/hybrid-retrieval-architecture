# Plan progress — 17 October 2026

## Milestone bars

Bars show completed deliverables, not elapsed time or an estimate of thesis completion.

| Deliverable | Progress | State |
|---|---|---|
| Pilot vector database and local retrieval | `██████████` 100% | Built and verified on eight provisional documents |
| Reviewed and frozen corpus | `░░░░░░░░░░` 0% | Source review and selection pending |
| Verified semantic graph | `░░░░░░░░░░` 0% | Assertions and provenance pending |
| Complete A–D pipelines | `░░░░░░░░░░` 0% | Retrieval foundation exists; generation, reranking, and graph integration pending |
| Frozen benchmark and evaluation | `░░░░░░░░░░` 0% | Pending |

## Current milestone: pilot vector database ready

- [x] Kept every PDF in `resources/` unchanged. All code, virtual environment, canonical text, and indexes are under `derived/`.
- [x] Created an explicitly provisional eight-document pilot: six Kosovo judgments and the Kosovo and Albania constitutions. This is **not** the reviewed or frozen thesis corpus.
- [x] Recorded source SHA-256 hashes, provisional selection status, translation flags, and unresolved date/source metadata in `derived/artifacts/source_manifest.json`.
- [x] Extracted canonical page text and created SQLite mappings for documents, structural units, chunks, page numbers, and character offsets.
- [x] Removed Constitute table-of-contents and topic-index pages from the searchable body, while preserving their text in canonical files.
- [x] Embedded 733 chunks with the installed Ollama `nomic-embed-text` model (digest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`) and built a persistent 768-dimensional Chroma cosine collection. HNSW uses `max_neighbors=16`, `ef_construction=200`, `ef_search=100`.
- [x] Saved an exact NumPy vector reference and exposed dense, exact, BM25, and RRF hybrid retrieval with jurisdiction/version filters and corpus-hash checks.
- [x] Started the local three-process arrangement: Ollama `:11434`, Chroma `:8000`, retrieval API `:8001` on loopback. The API returned Kosovo Constitution Article 40 first for a filtered “freedom of expression” query.
- [x] Verified 733/733 chunk offsets against canonical text and all eight source hashes; sampled 20 stored vectors and measured mean/minimum approximate Recall@10 of 1.00/1.00 against exact search. A wrong corpus hash returned HTTP 409.

## Known limits and next gate

- [ ] Review selection and source metadata, resolve duplicates and defective PDFs, and freeze the actual corpus before scaling the index. The pilot includes one nearly empty final page in `KI04-24.pdf`; inspect it visually before promotion.
- [ ] Check paragraph/article boundaries and attribution in the extracted text. Page continuation text can still include repeated headers and may lack a carried article label. Do not use these pilot spans as gold evidence without source review.
- [ ] Build and verify the small semantic graph, including scoped assessments and source-supported rights/issues. No semantic claims have been inferred from the current index.
- [ ] Add the reranker, answer generation, and graph service; then complete systems A–D on the reviewed pilot. Current hybrid retrieval is a pre-reranking baseline, not complete system C or D.
- [ ] Evaluate fixed-window chunking and further embedding models on development questions; freeze the chosen settings before final testing.

## Reproduction

See `derived/README.md`. Run `derived/.venv/Scripts/python.exe derived/verify.py` for the current integrity and approximate-search check. Generated data is in `derived/artifacts/` and is rebuildable from `derived/pilot.json` plus unchanged PDFs.
