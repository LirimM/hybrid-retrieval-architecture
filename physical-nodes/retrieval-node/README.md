# Frozen retrieval-node assets

This folder carries the files needed beside the retrieval API: the candidate
Chroma index, lookup SQLite database, exact vectors, build/source manifests,
reviewed and development graph files, and the pinned Qwen3 reranker snapshot.
Experiment responses, logs, and temporary review exports are excluded. The
original corpus sources and code are already committed elsewhere in this repo.

The two ZIP files are kept locally at `assets/candidate.zip` and
`assets/reranker.zip`; they are **not pushed to GitHub**. Copy that `assets/`
folder from the original node to a USB drive, then into the same folder of the
retrieval-node clone. From the repository root, while Chroma and the API are
stopped:

```powershell
.\derived\.venv\Scripts\python.exe physical-nodes/retrieval-node/bundle.py install
.\derived\.venv\Scripts\python.exe physical-nodes/retrieval-node/bundle.py verify
.\derived\.venv\Scripts\python.exe derived/verify_candidate.py
```

`install` verifies both archive hashes and every extracted file against the
committed `manifest.json`. It refuses to replace a differing local asset. Run
it only on the retrieval node; a node serving only the generator does not
need these ZIPs or the candidate index.

The reranker is the pinned [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)
snapshot (Apache 2.0). The Ollama generator and embedding models remain Ollama
pulls; their exact digests are checked at API startup.
