# Research setup readiness clarification v1

The first cold-start precondition returned HTTP 409 before any measured response.
Ollama's unload acknowledgement can precede removal from its resident-model
listing. The corrected setup waits at most ten seconds for the pinned models to
disappear, checking every 100 ms. A model still listed at the deadline causes a
hard failure. The answer timer starts after successful verification, so unload
setup time is excluded and no warm response is relabeled cold.

The completed 30-request control study remains under its original lock and exact
source snapshot in `research_calibration_v1/`. The eight A–D performance responses
are collected afresh under `research_performance_v1/`. No performance response was
collected by the failed precondition. The combined validation checks both source
archives and their locks and verifies, using Python ASTs, that `reset_models` is
the only changed function. Core A–D runtime fingerprints and model/data/prompt
configuration must be identical across these component studies. They are separate
calibration diagnostics, not a pooled answer-quality comparison. Final runs use
one subsequently prepared common configuration.

No frozen source, gold, vector, reviewed graph, primary endpoint or semantic
scoring rule changes. No new human decision is required for this software fix.

## Execution

Use the repository's `derived/.venv/Scripts/python.exe`. Start research routes
with `derived/start-local.ps1 -Corpus candidate -EvaluationControls`; Ollama,
Chroma and API remain three services.

```powershell
# New pilot/development research lock; an existing directory is never reused.
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py lock --experiment research_example_v1
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py controls --experiment research_example_v1
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py performance --experiment research_example_v1

# Resume only an interrupted, validated ordered prefix.
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py performance --experiment research_example_v1 --resume
```

For final research collection, create a new `--scope main` lock with
`--units derived/benchmark/final_test_atomic_units_v2.approved.json`. Final oracle
generation remains disabled until explicitly enabled after locking, by setting
the API process's `ENABLE_FINAL_RESEARCH` to the frozen inventory hash and
restarting with research routes. Main A–D answering does not use that flag.
Collect main answers, repetitions, controls and the larger performance study
sequentially, without simultaneous benchmark jobs. Preserve their separate
bundles, population denominators and review provenance.

The exact initial control code is retained in its archive. After the setup
revision, checking that old lock against current live research source correctly
fails; archive validation uses its original source bytes. The original A–D
calibration and frozen inventory checks remain compatible because their core
evaluator and answering files are unchanged.
