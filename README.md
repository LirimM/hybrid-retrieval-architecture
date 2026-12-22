# Hybrid Retrieval Architecture

**From legal documents to source-grounded answers.** This repository contains
the implementation and experiments for a master's thesis on combining vector
search, lexical search, reranking, and a reviewed knowledge graph with a local
large language model. It includes the source corpus, indexing and retrieval
code, evaluation data, saved results, and scripts for running the prototype on
one computer or two physical nodes.

| Corpus | Evaluation | Compared systems | Physical deployment |
| --- | --- | --- | --- |
| 66 legal documents: 46 Kosovo court decisions and 20 constitutions | 120 questions across pilot, development, and final test | A–D, from LLM-only to hybrid retrieval with a graph | Two laptops; 320 measured requests in the supplementary deployment test |

## How it works

```mermaid
flowchart LR
    PDFs[Legal PDFs] --> Prep[Extract, clean and split into traceable passages]
    Prep --> Vectors[(Chroma vector index)]
    Prep --> Lexical[BM25 lexical index]
    Prep --> Review[Source-linked review]
    Review --> Graph[Reviewed knowledge graph]

    Question[Question] --> API[FastAPI: choose system A–D]
    API -->|A: no retrieval| LLM[Ollama generator]
    API -->|B: dense search| Vectors
    API -->|C and D: hybrid search| Vectors
    API -->|C and D| Lexical
    API -->|D only| Graph
    Vectors --> Candidates[Candidate passages]
    Lexical --> Candidates
    Graph --> Candidates
    Candidates --> Rank[Combine and rerank where applicable]
    Rank --> Context[Pack source evidence]
    Context --> LLM
    LLM --> Answer[Answer, citations and retrieval trace]
```

The graph links selected legal findings to their case, issue, outcome, and
supporting source passages. It guides retrieval in **D**; it does not replace
the original documents. The API keeps the passage identifiers and source
locations through retrieval, context construction, and answer generation.
See the [architecture notes](derived/architecture_notes.md) for the actual
service boundaries and the [method and evaluation guide](derived/README.md)
for implementation details.

| System | Evidence supplied to the generator |
| --- | --- |
| **A** | No retrieved document context |
| **B** | Dense vector retrieval |
| **C** | Vector + lexical retrieval, followed by fusion and reranking |
| **D** | C plus graph-guided evidence and source support |

The main comparison uses `qwen3.5:4b` under fixed experimental settings. A
separate, descriptive [generator sensitivity analysis](derived/benchmark/gemma_answer_review_batches_v1/focused_model_sensitivity_v1.md)
compares it with `gemma4:e2b-it-qat` on the same 80 final-test questions.
The findings describe this legal corpus and these tested settings; they do not
establish performance in other domains.

## Find your way around

| Path | Contents |
| --- | --- |
| [`resources/`](resources/) and [`resources/links.txt`](resources/links.txt) | Original corpus files and source links |
| [`derived/`](derived/) | Extraction, indexing, API, retrieval, graph construction, review and evaluation code |
| [`derived/benchmark/`](derived/benchmark/) | Questions, frozen evaluation inputs, saved responses, labels, and result reports |
| [`physical-nodes/`](physical-nodes/) | One-machine and two-node launch instructions, scripts, configurations, and deployment measurements |

The [held-out results](derived/benchmark/final_test_results_v1/README.md)
contain the primary comparison. The [results chapter artifacts](derived/benchmark/results_chapter_v1/README.md)
provide thesis tables and figures. The [reproducibility handoff](derived/benchmark/reproducibility_handoff_v1/README.md)
maps the authoritative saved responses and labels and explains how to rescore
them. Historical development runs remain in the repository and are labeled in
their own reports.

## Run the prototype locally

Use Windows PowerShell, Python 3.12, and Ollama. Prepare the candidate index
and reviewed graph as described in the [full setup guide](derived/README.md)
before starting the API. With Ollama already running and the prepared assets
available, start Chroma and the retrieval API with research routes:

```powershell
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls -Model qwen
Invoke-RestMethod http://127.0.0.1:8001/health
```

The launcher starts Chroma and the API as hidden processes. To stop them:

```powershell
.\derived\start-local.ps1 -Stop -Corpus candidate
```

Choose `-Model gemma` for the separate generator run. The
[deployment guide](physical-nodes/README.md) covers both local and two-node
setups, including the split between the retrieval laptop and the generator
laptop. To recompute the saved evaluation scores without starting model
services, follow the [reproducibility instructions](derived/benchmark/reproducibility_handoff_v1/README.md).
