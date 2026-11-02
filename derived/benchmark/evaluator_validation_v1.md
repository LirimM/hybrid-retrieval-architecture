# Evaluator validation v1 — 3 November 2026

The evaluator passed source-context oracle checks for all 32 answerable
pilot/development questions, 87 single-span omissions, and N/A
checks for all eight corpus-relative negatives. These are software checks
using the real frozen source intervals; they are not model performance results.

Compatible historical replay admitted 9 D responses from the reviewed
graph run. dev_kosovo_004 and dev_kosovo_005 were excluded because their question
wordings changed. The older 44-response A-D run was rejected: Run uses another corpus.
Missing historical retrieval stages remain unknown. No semantic accuracy label
was inferred, no new answer was generated, and no final-test output was used.

See evaluator_validation_v1.json for per-response source-span diagnostics and
the input hash. These observations cannot establish a common-configuration
D-C advantage. Original source, gold, vector, graph, and historical run files
are preserved.

Reproduce with:

```powershell
.\derived\.venv\Scripts\python.exe derived/test_benchmark_evaluator.py
.\derived\.venv\Scripts\python.exe derived/validate_benchmark_evaluator.py --check
.\derived\.venv\Scripts\python.exe derived/freeze_pilot_development_gold.py check
```

The unit/integration suite tests interval union, OR alternatives, wrong-source
and budget rejection, fact/claim denominators, correctness versus grounding,
pending labels, citation accounting, corpus-relative abstention, blinded packets,
pooled relevance, paired statistics, and A-D trace wiring with external calls
mocked. Run the suite for its current test count.

Next complete the final-test fact-unit sidecar and experiment configuration,
collect fresh pilot/development traces to calibrate the semantic review process,
then run the frozen final experiment and adjudicate its answers.
