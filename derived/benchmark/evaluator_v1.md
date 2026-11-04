# Running the evaluator

## Current execution status

Use the [completed calibration mappings](calibration_mappings_v1/README.md)
and [fresh controls/performance validation](research_calibration_v1/README.md).
All 24 existing calibration inventories have source/E/citation associations;
accepted human judgments and repository-derived supplemental annotations retain
different provenance. The human-only final scoring path is unchanged. The
approved final-test v2 sidecar has 239 fact units. Main outputs are collected
afresh; generated answer/relevance labels are supplied after collection.

The historical validation walkthrough below remains a reproducible earlier
software check and does not substitute for the fresh experiment.

`derived/evaluation_core.py` calculates metrics from source intervals and
adjudicated labels. `derived/evaluate_benchmark.py` imports compatible historical
outputs, prepares blinded review packets, and scores saved runs. It does not
generate answers, install an LLM judge, or modify frozen gold.

The definitions are in [evaluation_supplement_v1.md](evaluation_supplement_v1.md).
The [validation report](evaluator_validation_v1.md) distinguishes source-oracle
tests, historical replay, and semantic judgments still pending.

## Development validation already prepared

Local working files live under the ignored folder
`derived/artifacts/candidate/evaluation_v1_validation/`. The saved D run uses the
current corpus; nine unchanged questions are eligible. Its older prompts and
missing intermediate traces keep it exploratory. The older A-C responses use
another corpus and cannot be merged into it.

```powershell
$py = '.\derived\.venv\Scripts\python.exe'
$work = 'derived/artifacts/candidate/evaluation_v1_validation'
& $py derived/evaluate_benchmark.py import-smoke --input derived/artifacts/candidate/qa/fact_described_smoke_11_v7_reviewed_graph.json --output "$work/runs.json"
& $py derived/evaluate_benchmark.py prepare --input "$work/runs.json" --output "$work/review"
& $py derived/evaluate_benchmark.py score --input "$work/runs.json" --reviews "$work/review" --output "$work/scores"
```

Preparation refuses to overwrite edited annotations. Reuse the existing packet
when labels have been filled. Scores can be regenerated from the same runs and
labels. Missing labels remain null; no final accuracy is available from the
prepared packet until its semantic decisions are completed.

Review `review/context_packets.json` before `review/answer_packets.json` and fill
their respective label files, following `review/README.md`. Context packets omit
generated answers. Both packet types omit system identity and rankings. Keep
`mapping_private.json` hidden during annotation. Relevance judgments use the
shared `relevance_packets.json` pool when native rankings exist; legacy logs
cannot populate that pool. No identity/date columns are required.

## New run format

Save a wrapper containing schema `benchmark_runs_v1`, purpose
`development_validation`, the current `inventory_hash`, and `records`. Each
record has `question_id`, `run` (the full updated `/answer` response), optional
`client_latency_seconds`, and provenance `native_trace`. Only send the neutral
question and declared jurisdiction/version filters to the answering API. Keep
fact units, gold evidence, and answerability evaluator-side.

The updated API reports `evidence_trace_schema=evidence_trace_v1` and its runtime
file fingerprints in `/health`. Restart the API through the existing local
service workflow before collecting new traces if it is still running old code.
The API records supplied passage text and offsets, full stage IDs, raw generator
response/citations, and runtime fingerprints in each saved answer log. Tracing
does not change retrieval ranks, evidence packing, or prompts.

The CLI rejects changed question wording, another corpus, invalid source text or
offsets, duplicate runs, and context budget violations. Historical import is an
explicit compatibility adapter that reconstructs final context only; it cannot
claim native intermediate-stage coverage.

## Final-test atomic units and configuration

Frozen final-test gold has approved reference prose, not separately approved
atomic scoring units. This implementation does not split that prose silently.
Use `--units PATH` for a separately approved sidecar with fields:

```json
{
  "inventory_hash": "current combined inventory hash",
  "status": "author_approved",
  "questions": {
    "FT-B1-01": {
      "question_hash": "canonical SHA-256 of the frozen question record",
      "atomic_facts": [{"fact_id": "FT-B1-01-F01", "text": "approved fact", "mandatory": true}]
    }
  },
  "units_hash": "canonical SHA-256 of this object excluding units_hash"
}
```

Incomplete sidecar coverage leaves affected answer/context scores pending;
attempting completed semantic scoring without approved atoms fails. Exact
retrieval scores do not depend on the atom sidecar. The pilot/development gold
already contains 78 approved units and needs no new units review.

Final run bundles use purpose `final_evaluation` and require `--experiment-lock`.
The lock must have status `frozen`, inventory_hash, scoring_units_hash (pinning
all 64 answerable final-test fact-unit records), supplement_sha256 (normalized
UTF-8 text), evaluator_files_sha256 for evaluation_core.py,
evaluate_benchmark.py, evaluation_traces.py, and `configuration` matching each
run's model_digest, generator_options, runtime_fingerprint, and corpus_hash.
It is sealed with canonical `lock_hash`. `derived/run_experiment.py` creates this
lock before generation; see [execution supplement](experiment_supplement_v1.md).
The separate [unit-boundary review](final_test_atomic_units_v1.review.md) prepares
all 64 final-test answerable records without changing frozen references. Final C/D must actually use the configured
reranker, D must use the frozen reviewed graph, and historical reconstruction is
rejected. The primary result stays not_run until all 52 eligible C/D pairs exist.

Results are exported as `metrics.json`, `per_response.json`, `per_response.csv`,
and `report.md`. They include scored counts, macro/micro aggregates, trace-stage
coverage, strict correctness, grounding, citation scores, abstention, latency,
and category/query-style breakdowns. Primary uncertainty and the shared-case
clustering sensitivity appear only when the entire primary population exists.

Automated judge proposals, if added later, must remain separate from the human
label files until adjudication. Tests using synthetic labels validate arithmetic
only and are never imported as actual author judgments.

Use [reconciled calibration](scoring_review_reconciliation_v1/README.md) and
[review supplement v2](evaluation_supplement_v2.md) for current annotation status.
The approved final-test sidecar is `final_test_atomic_units_v2.approved.json`
(239 units), superseding the original 238-unit candidate. Use [fresh calibration](fresh_calibration_v2/README.md) for the saved answer/context
calibration. Previous smoke runs and the historical evaluator-validation packet
are excluded from the new experiment. Pass its experiment lock when preparing or
scoring the new native bundle so model, request and experiment identities are checked.
