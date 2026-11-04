# Prepared final execution

The two linked configurations are frozen; **zero final answers collected**.
All 120 question/reference records and the approved 239-unit final-test sidecar
remain unchanged. The primary contrast is D−C AllEvidence@3000 on 52 answerable
Kosovo final questions. Report pilot/development/final and negatives separately.

- Main: 480 new answers (120 × A–D).
- Stability: three additional 80-response bundles, not independent questions.
- Research: 600 control requests, of which
  96 generate oracle answers; negatives have no oracle generation.
- Performance: 160 fresh responses, model-cold/warm on 20 prespecified questions × A–D.

This is a collection/analysis workload, not a request for more question or PDF
eligibility review. New answer, context and pooled-relevance labels are supplied
after collection. Unrecorded human effort remains unknown. Calibration outputs
never substitute for main answers. Run phases sequentially.

## Main collection (PowerShell from repository root)

```powershell
.\derived\.venv\Scripts\python.exe derived/run_experiment.py check --experiment derived/artifacts/candidate/experiments/final_main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment derived/artifacts/candidate/experiments/final_main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
# Use --resume only for an interrupted ordered prefix under this same lock.
# Then collect repetitions 1, 2 and 3 in separate bundles:
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment derived/artifacts/candidate/experiments/final_main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json --repetition 1
```

For research controls, explicitly enable the final oracle after locking by
setting the API's `ENABLE_FINAL_RESEARCH` to this inventory hash:
`e05ff4a4c960b2b34e09b715d14abd3b8fc37148fb2ffa6f7a0a62326fd20c39` and restart using
`derived/start-local.ps1 -Corpus candidate -EvaluationControls`.
The normal A–D main route does not depend on that flag.

```powershell
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py check --experiment final_research_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py controls --experiment final_research_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\derived\.venv\Scripts\python.exe derived/run_research_measurements.py performance --experiment final_research_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
```

Software/source checks and the fresh component studies are documented in
[the calibration report](../research_calibration_v1/README.md). Its separate
control/performance locks disclose the bounded unload-readiness correction;
the final research lock includes that corrected setup from the outset.
