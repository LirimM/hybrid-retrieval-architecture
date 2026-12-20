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
`6114515d63c17436a7c0417d82820ac65ad643e2806c5a3c89cb62846436ed0b`.

```powershell
$env:THESIS_MODEL_LOCK = (Resolve-Path physical-nodes/configs/model-secondary.json).Path
$env:THESIS_OLLAMA_TIMEOUT = '600'
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls
Invoke-RestMethod http://127.0.0.1:8001/health | Select-Object model,model_digest,profile,graph_status
$units = 'derived/benchmark/final_test_atomic_units_v2.approved.json'
$cal = 'derived/artifacts/candidate/experiments/gemma_calibration_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope calibration --experiment $cal --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $cal --units $units
$main = 'derived/artifacts/candidate/experiments/gemma_main_v1'
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope main --experiment $main --units $units
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment $main --units $units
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
