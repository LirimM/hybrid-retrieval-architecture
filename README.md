# hybrid-retrieval-architecture
Master's thesis project

Current status: [plan progress](plan_progress.md). Sources, vectors, reviewed
Kosovo graph and 120 reference/evidence records are frozen. Main A–D answers are
collected afresh under a configuration lock.

- [Evaluator](derived/benchmark/evaluator_v1.md)
- [Completed calibration mappings](derived/benchmark/calibration_mappings_v1/README.md)
- [Controls and performance methods](derived/benchmark/evaluation_controls_supplement_v1.md)
- [One-machine and two-laptop setup](physical-nodes/README.md)

With Ollama already running locally, start Chroma and the retrieval API with
research routes. Use `-Model qwen` (default) or `-Model gemma`:

```powershell
.\derived\start-local.ps1 -Corpus candidate -EvaluationControls -Model qwen
```

If the API is already running without those routes, stop it with
`.\derived\start-local.ps1 -Stop -Corpus candidate`, then start it again.
The launcher starts Chroma and the API as hidden processes. Stop them with
`-Stop -Corpus candidate` when finished.
