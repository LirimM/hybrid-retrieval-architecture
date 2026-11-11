# Local retrieval architecture

FastAPI, Chroma and Ollama run as three processes on one host. Retrieval orchestration, graph lookup, reranking and evidence packing run inside the API process.

## Actual deployment boundary

| Component | Actual implementation | Boundary |
|---|---|---|
| Client / experiment caller | HTTP requests and the experiment runner | Outside the API; not a new inference service |
| API, router and orchestration | FastAPI, `search_api.py`; optional research routes in `evaluation_service.py` | One local API process, port 8001 |
| Dense vector store | Chroma HTTP server | Separate local process, port 8000 |
| Embedding and answer model runtime | Ollama | Separate local process, port 11434 |
| BM25 and structural lookup | `bm25s`, in-memory metadata and SQLite-derived chunk text | Inside the API process |
| Reviewed KG lookup | NetworkX projection plus RDF/source-support data loaded by `graph_retrieval.py` | Inside the API process; persisted files, not a separately deployed graph database |
| Cross-encoder reranker | Pinned Qwen3 reranker loaded on CPU | Inside the API process |
| Context packing and prompt construction | `evidence_packing.py` and API | Inside the API process |
| Source/index/graph persistence | Original PDFs, derived canonical text, SQLite, exact vectors, reviewed RDF/GraphML/index files | Local storage; not additional network services |

Authority: [startup script](start-local.ps1), [API](search_api.py), [graph loader](graph_retrieval.py), [reranker](reranker.py), [packing](evidence_packing.py). No running service is needed to read these artifacts.

## Runtime flow

C and D rerank candidates. B packs dense candidates directly. A bypasses retrieval.

```mermaid
flowchart LR
    Client[Client / experiment runner]
    subgraph APIProcess[FastAPI process: localhost 8001]
        Router[System router: A-D]
        Retrieval[Dense client / lexical / structure retrieval]
        KG[Reviewed KG and support lookup]
        Rank[Fusion and reranking: C/D]
        Pack[Evidence packing]
        Prompt[Prompt and answer handling]
        Router -->|B/C/D| Retrieval
        Router -->|D| KG
        Retrieval -->|C/D| Rank
        Retrieval -->|B| Pack
        KG --> Rank
        KG -->|assessment support| Pack
        Rank --> Pack
        Pack --> Prompt
        Router -->|A: no documents| Prompt
    end
    Client --> Router
    Chroma[Chroma service: localhost 8000]
    Ollama[Ollama service: localhost 11434]
    Retrieval <-->|vector search| Chroma
    Retrieval <-->|query embedding| Ollama
    Prompt <-->|generation| Ollama
    Prompt -->|answer and evidence trace| Client
    GraphFiles[Reviewed RDF / GraphML / graph index]
    GraphFiles -.->|loaded at startup| KG
```

The experiment used local loopback connections for the API, Chroma and Ollama. Its deployment measurements cover single-host execution.

## Offline data flow

Gold references and evaluation labels are stored separately from the searchable corpus. Source annotations and approved support spans feed the graph.

```mermaid
flowchart TD
    PDFs[Immutable original PDFs] --> Extract[Deterministic extraction and checked adjustments]
    Extract --> Text[Canonical text / pages / exact offsets]
    Text --> Chunk[Structural units and chunks]
    Chunk --> Embed[Frozen embedding model]
    Embed --> Vectors[Chroma collection and exact vectors]
    Chunk --> Lookup[SQLite source lookup]
    Text --> Annotate[Source-linked assessment / citation proposals]
    Annotate --> Review[Author adjudication and validation]
    Review --> KG[Reviewed RDF / GraphML / graph index]
    Text --> Benchmark[Separate question / gold preparation]
    Benchmark --> Gold[Approved frozen questions and evidence]
    Gold --> Eval[Offline evaluator and labels]
    Runs[Saved A-D / control responses] --> Eval
```

## Configuration values to take from implemented artifacts

| Topic | Executed description / authoritative source |
|---|---|
| Corpus/vector identity | 66 documents, 6,473 vectors, 768 dimensions; [vector freeze](review/vector_corpus_content_manifest.json) |
| HNSW | Cosine; max neighbours 16, construction effort 200, search effort 100; [candidate pipeline](candidate_pipeline.py) |
| Fusion and reranking | Source code implements rank fusion with constant 60 and structural weighting; answer retrieval requests up to 50 results, and the reranker scores the first 20 on CPU. See the [API](search_api.py) and [reranker](reranker.py) |
| Evidence packing | At most eight spans / 3,000 regex-estimated evidence tokens; assessment bundles for D and the shared named-article policy where applicable; [packing](evidence_packing.py), [API](search_api.py) |
| Generator | Pinned `qwen3.5:4b`, temperature 0, context setting 8,192, maximum predicted output 768, thinking disabled and JSON mode; [main lock](benchmark/final_experiment_v1/main_lock.json) |
| Model/dependency identity | See the [main lock](benchmark/final_experiment_v1/main_lock.json) and [environment snapshot](benchmark/reproducibility_handoff_v1/environment.json) |
| Graph authority | Reviewed graph, 46 judgments / 63 assessments / 315 semantic assertions / 25 citation occurrences; [freeze](review/reviewed_graph_freeze.json). Readable projection counts differ from RDF provenance triple counts |
| Citation traversal | Court citation edges are present but inactive in evaluated D; [controls](benchmark/final_experiment_summary_v1/README.md#controls) |
