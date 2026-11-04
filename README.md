# hybrid-retrieval-architecture
Master's thesis project

Current status: [plan progress](plan_progress.md). Sources, vectors, reviewed
Kosovo graph and 120 reference/evidence records are frozen. Main A–D answers are
collected afresh under a configuration lock.

- [Evaluator](derived/benchmark/evaluator_v1.md)
- [Completed calibration mappings](derived/benchmark/calibration_mappings_v1/README.md)
- [Controls and performance methods](derived/benchmark/evaluation_controls_supplement_v1.md)

Start the three local services with optional research routes:

```powershell
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls
```

If the API is already running without those routes, stop it with
`.\derived\start-local.ps1 -Stop -Corpus candidate`, then start it again.
Ollama must already be running. No source files are modified by these commands.
