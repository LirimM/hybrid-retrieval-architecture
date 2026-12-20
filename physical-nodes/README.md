# Secondary generator and two laptop runs

The original `derived/model_lock.json` remains the default. The optional
`THESIS_MODEL_LOCK` selects the pinned Gemma generator in
`configs/model-secondary.json`. Both locks retain the same reranker revision.
The API rejects a missing or changed Ollama digest, and the experiment runner
checks the API model and source fingerprints before collection. Keep separate
experiment directories for each generator. Do not run two collection processes
against one evaluation service at the same time: its cache resets are serialized.

## One laptop: secondary model

Run from the repository root in PowerShell. Ollama must be running with the
Gemma and `nomic-embed-text:latest` models installed. The pinned Gemma digest is
`07ea59a474013479c8b6b802bef095c40e964a1d776ba02f264c0e30e1aede0c`.

For a memory-limited local quality run, set `THESIS_LOW_MEMORY=1` before starting
the API. This unloads the embedding model after retrieval, scores reranker
passages one at a time in a short-lived child process, and unloads Gemma after
each answer. It changes
model-load timing; do not compare its latency with warm-model results or use it
for physical-node performance measurements. `--max-requests 4` stops after four
saved answers. Restart the services with the same environment and use
`--resume --max-requests 4` for each later batch. Each invocation also issues
one excluded C warmup. `start-local.ps1` launches Chroma and the API as hidden
processes; stop them with `start-local.ps1 -Stop -Corpus candidate` after a batch.
Batching caps the work per session; it does not cap the peak RAM of one reranker
request. The first low-memory approach left reranker memory in the API process:
a supervised C warmup reduced free RAM to about 0.13 GiB and was stopped.
The isolated-reranker version subsequently completed one exact pilot C and D
question with a foreground 2 GiB RAM guard; the lowest observed free RAM was
2.30 and 2.39 GiB, respectively. This is a feasibility check, not proof that
every question or a long campaign will remain above the threshold. Attach the
guard to the API PID in another foreground terminal before each batch:

```powershell
$apiProcessId = (Invoke-RestMethod http://127.0.0.1:8001/research/health).pid
.\derived\.venv\Scripts\python.exe derived/supervised_memory_guard.py --pid $apiProcessId --min-free-gib 2
```

```powershell
$env:THESIS_MODEL_LOCK = (Resolve-Path physical-nodes/configs/model-secondary.json).Path
$env:THESIS_LOW_MEMORY = '1'
$env:THESIS_OLLAMA_TIMEOUT = '600'
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls
Invoke-RestMethod http://127.0.0.1:8001/health | Select-Object model,model_digest,profile,graph_status
$units = 'derived/benchmark/final_test_atomic_units_v2.approved.json'
$cal = 'derived/artifacts/candidate/experiments/gemma_calibration_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope calibration --experiment $cal --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $cal --units $units --max-requests 4
$main = 'derived/artifacts/candidate/experiments/gemma_main_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope main --experiment $main --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $main --units $units --max-requests 4
```

The main schedule generates 480 fresh A–D responses across 120 questions.
Evaluate the saved bundle using the existing `evaluate_benchmark.py` review
workflow. New answer, claim, citation, and context judgments are required for
new outputs; pending labels must remain pending. Preserve the original results.

## Two physical laptops

Check out the same commit and Python dependencies on both machines. Transfer
the frozen candidate artifact directory to the API laptop while both Chroma and
the API are stopped, and verify its hashes against the original manifest. Keep
the benchmark gold on the client laptop. Use a trusted private LAN with stable
addresses. Restrict inbound TCP 11434 on the Ollama laptop to the API laptop,
and inbound TCP 8001 on the API laptop to the client laptop. Do not expose
either unauthenticated API to the public internet.

On the model laptop, run Ollama bound to its private LAN address using
`OLLAMA_HOST`, with only the selected generator active for a measured run. On
the API laptop, set `THESIS_OLLAMA_URL` to that address, then start Chroma and
the API:

```powershell
$env:THESIS_MODEL_LOCK = (Resolve-Path physical-nodes/configs/model-secondary.json).Path
Remove-Item Env:THESIS_LOW_MEMORY -ErrorAction SilentlyContinue
$env:THESIS_OLLAMA_URL = 'http://<model-laptop-private-ip>:11434'
$env:THESIS_OLLAMA_TIMEOUT = '600'
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls -ApiHost 0.0.0.0
```

On the client laptop, set `THESIS_API_URL` to
`http://<api-laptop-private-ip>:8001`, select the same model lock, and use the
runner commands above with new experiment directory names. Confirm health
reports the intended model, candidate corpus, reviewed graph, and 6,473 chunks.
Run matched local and two laptop performance schedules separately; the topology
changes hardware placement as well as network communication. Record both
laptops' hardware, software versions, network conditions, and resource samples
with the saved responses before making performance claims.

Start `scripts/sample-resources.ps1 -Node model -Output <new-model-csv>` on
the Ollama laptop and `-Node api -Output <new-api-csv>` on the API laptop before
each measured workload; stop each sampler with Ctrl+C afterward. The CSV records
UTC time, process tree identity, cumulative CPU seconds, working set, and private
memory. The sampling interval and any missed samples belong in the report.
The current evaluation service serializes requests, so parallel client load
does not establish parallel server processing without a separate concurrency
implementation and test.
