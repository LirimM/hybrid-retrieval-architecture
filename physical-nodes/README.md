# One-machine and two-node setup

The same `main` commit supports both layouts. Select **one** pinned generator
per run: `qwen` is `qwen3.5:4b` and `gemma` is `gemma4:e2b-it-qat`.
`nomic-embed-text:latest` is the pinned embedding model for the frozen
candidate index. Chroma, BM25, exact matching, reviewed knowledge graph,
CPU reranker, and retrieval API stay together. Only the generator Ollama moves
to the other node. Both layouts use the same A–D questions and evaluator.

| Service | One machine | Two nodes |
| --- | --- | --- |
| Generator Ollama (`THESIS_OLLAMA_URL`) | Local port 11434 | Model node private Wi-Fi IP, port 11434 |
| Embedding Ollama (`THESIS_EMBED_OLLAMA_URL`) | Same local Ollama | Retrieval node loopback, port 11435 |
| Chroma, retrieval API, BM25, graph, reranker | Local | Retrieval node |
| Experiment client | Local | Retrieval node by default |

Run commands from the repository root in PowerShell. On the retrieval node,
use Python 3.12 and install `derived/requirements.txt` in `derived/.venv`.
Both nodes must use the **same commit**. The model-only node needs Ollama
and the launcher script, but no Chroma, Python environment, or candidate data.

## One machine

Use a local Ollama on `127.0.0.1:11434` with the embedding model and your
chosen generator installed. The default remains Qwen. `start-local.ps1`
checks the exact generator and embedding digests before starting the API.

```powershell
ollama pull nomic-embed-text
ollama pull qwen3.5:4b               # if selecting qwen
# or: ollama pull gemma4:e2b-it-qat # if selecting gemma
Remove-Item Env:THESIS_OLLAMA_URL,Env:THESIS_EMBED_OLLAMA_URL -ErrorAction SilentlyContinue
Remove-Item Env:THESIS_LOW_MEMORY -ErrorAction SilentlyContinue
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls -Model qwen
# Use -Model gemma for the secondary run.
Invoke-RestMethod http://127.0.0.1:8001/health |
  Select-Object model,model_digest,embedding_model,embedding_digest,profile,graph_status,chunks,service_endpoints
```

`start-local.ps1` starts Chroma and the retrieval API as **hidden background
processes**. Ollama is separate. Stop the two hidden processes with
`.\derived\start-local.ps1 -Stop -Corpus candidate`.

For a memory-limited *quality* run, set `$env:THESIS_LOW_MEMORY='1'` before
starting the API, and collect small `--max-requests` batches. This unloads
models and isolates the reranker between answers; batching does not cap peak
RAM. Its latency cannot be compared with warm-model performance runs. The
previous Gemma local calibration stopped at 15/24; the code changes here
invalidate that old lock, so use a fresh experiment directory. The 12B Gemma
that crashed the node is not selected by either launcher.

## Two nodes on one private Wi-Fi

Choose a **model node** and a **retrieval node** with stable private IPv4
addresses. The retrieval node calls the generator over Wi-Fi. Embedding and
Chroma remain loopback on the retrieval node. No router port forwarding or
public address is needed. Restrict access to the unauthenticated Ollama API.

1. On the retrieval node, clone the same commit and install dependencies:

   ```powershell
   py -3.12 -m venv derived/.venv
   .\derived\.venv\Scripts\python.exe -m pip install -r derived/requirements.txt
   ```

   The required frozen retrieval files and pinned reranker are packaged under
   [`retrieval-node/`](retrieval-node/README.md). The ZIPs are **not in Git**:
   copy `physical-nodes/retrieval-node/assets/` from the original node using a
   USB drive into the clone's corresponding folder. With Chroma and the API
   stopped, install the files and verify the index:

   ```powershell
   .\derived\.venv\Scripts\python.exe physical-nodes/retrieval-node/bundle.py install
   .\derived\.venv\Scripts\python.exe derived/verify_candidate.py
   ```

   Do not rebuild the candidate index merely to move it. The installer
   verifies hashes and refuses to overwrite differing local assets.

2. On the model node, pull the selected generator through the normal
   Ollama service, then stop that service so port 11434 is free. Replace
   `192.168.1.20` with this node's Wi-Fi IPv4 address. The script starts
   Ollama in the **foreground**, limits it to one loaded model and one parallel
   request, and stops with Ctrl+C.

   ```powershell
   ollama pull gemma4:e2b-it-qat
   .\physical-nodes\scripts\start-ollama.ps1 -Role Generator -Model gemma -BindAddress 192.168.1.20
   # For Qwen, pull qwen3.5:4b and use -Model qwen.
   ```

   Allow inbound TCP 11434 only from the retrieval node's IP on the
   **Private** firewall profile. Example for retrieval IP `192.168.1.21`, in
   an elevated PowerShell on the model node:

   ```powershell
   New-NetFirewallRule -DisplayName 'Thesis Ollama peer 11434' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 11434 -RemoteAddress 192.168.1.21 -Profile Private
   ```

3. On the retrieval node, pull the embedding model through its normal
   Ollama service, then stop that service. Start an **embedding-only** Ollama
   on loopback port 11435 in a foreground terminal:

   ```powershell
   ollama pull nomic-embed-text
   .\physical-nodes\scripts\start-ollama.ps1 -Role Embedding
   ```

4. In another retrieval-node terminal, launch Chroma and the API with the
   same generator selection. The script verifies both pinned digests and
   endpoints first. It starts Chroma and the API as **hidden background
   processes** and prints how to stop them.

   ```powershell
   .\physical-nodes\scripts\start-retrieval.ps1 -Model gemma -GeneratorUrl http://192.168.1.20:11434
   $health = Invoke-RestMethod http://127.0.0.1:8001/health
   $health | Select-Object model,model_digest,embedding_model,embedding_digest,profile,graph_status,chunks,service_endpoints
   ```

   Confirm `profile=candidate`, `graph_status=author_reviewed`, `chunks=6473`,
   the intended generator URL, and embedding URL `http://127.0.0.1:11435`.
   These endpoints are saved in each new experiment lock and response.

Keep the experiment client on the retrieval node. This avoids exposing the
API or copying candidate artifacts to a remote client: the current runner
checks artifact hashes locally. If a remote client is required, restart with
`-ApiHost 0.0.0.0`, restrict inbound TCP 8001 to that client on the Private
firewall profile, set `THESIS_API_URL` to the retrieval node IP, and copy
the frozen artifacts/reranker required by the runner to the client.

To stop, run `.\physical-nodes\scripts\start-retrieval.ps1 -Stop` on the
retrieval node, then press Ctrl+C in both foreground Ollama terminals.
Remove the temporary model-node firewall rule with
`Remove-NetFirewallRule -DisplayName 'Thesis Ollama peer 11434'` when finished.
The scripts do not start either Ollama process in the background.

## Fresh experiments and evaluation

Run the following on the retrieval node after checking health. Set the
matching model lock in the **client terminal**; `-Model` sets the API process
environment only. Use new directories for each generator and topology. New
locks record the API URL, generator/embedding identities, endpoints, source
fingerprints, and artifact hashes, and reject a changed topology on resume.
Do not run two collectors against one evaluation API concurrently; its cache
resets are serialized.

```powershell
$env:THESIS_MODEL_LOCK = (Resolve-Path physical-nodes/configs/model-secondary.json).Path # Gemma
# For Qwen: Remove-Item Env:THESIS_MODEL_LOCK -ErrorAction SilentlyContinue
$units = 'derived/benchmark/final_test_atomic_units_v2.approved.json'
$cal = 'derived/artifacts/candidate/experiments/gemma_two_node_calibration_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope calibration --experiment $cal --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $cal --units $units --max-requests 4
# Later batches of this new lock: add --resume --max-requests 4.
$main = 'derived/artifacts/candidate/experiments/gemma_two_node_main_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope main --experiment $main --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $main --units $units --max-requests 4
```

The main schedule has 480 fresh A–D responses across 120 questions. A
completed collection produces `run/responses.json`. Prepare blinded review
with `evaluate_benchmark.py prepare --input <responses.json> --output
<new-review-dir> --units $units --experiment-lock <experiment_lock.json>`;
complete answer, claim, citation, context, and relevance judgments before
`score`. Pending judgments stay pending. Follow the
[experiment protocol](../derived/benchmark/experiment_supplement_v1.md) and
[evaluator guide](../derived/benchmark/evaluator_v1.md).

## Performance measurement after both nodes are ready

This setup does not establish two-node results yet. For a matched measured
run, record hardware, software versions, Wi-Fi conditions, UTC clock
alignment, model-load policy, and both sampler CSVs. Start these **foreground**
samplers before the workload; stop each with Ctrl+C:

```powershell
# Model node:
.\physical-nodes\scripts\sample-resources.ps1 -Node model -Output derived/artifacts/model-node-samples.csv
# Retrieval node: API, Chroma, embedding Ollama and their children.
.\physical-nodes\scripts\sample-resources.ps1 -Node api -EmbeddingPort 11435 -Output derived/artifacts/retrieval-node-samples.csv
```

The standard journal records client/API latency and Ollama timings. The
specialized `run_research_measurements.py` process monitor still assumes
local listeners and is **not yet a two-node collector**; adapt and validate
it before cold-start or process-level comparisons.
