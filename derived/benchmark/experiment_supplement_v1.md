# Experiment execution supplement v1

This supplement implements the existing protocol and evaluator supplement. It
does not change frozen questions, references, source evidence, corpus, graph or
the primary D–C AllEvidence@3000 endpoint on 52 answerable Kosovo final questions.
Final-test outputs have not been collected to choose these settings.

The scoring-unit gate below was subsequently resolved by the [v2 approved
sidecar](final_test_atomic_units_v2.status.md), with 239 units. The original
238-unit preparation description is retained for provenance. Apply the
[review clarification](evaluation_supplement_v2.md) for current qualification and
annotation rules, and use the v2 sidecar in the main lock.

## Fresh runs and fixed configuration

The new experiment starts without any earlier responses. Historical development
files remain historical and are never imported by `run_experiment.py`. A
calibration response does not substitute for a response in the main experiment.
All 120 questions will receive fresh A–D answers: 480 main responses, reported
separately as 20 pilot, 20 development and 80 final-test questions.

The runner creates an immutable, self-hashed configuration lock before collection:

- Frozen inventory, corpus and reviewed graph identities; source-side data hashes.
- Generator digest, options, JSON mode, disabled Qwen thinking, and model residency.
- Loaded API code fingerprints, runner/evaluator file hashes, model lock,
  reranker file hashes, Python/platform and dependency versions.
- Exact question identities and execution schedule; equal, empty jurisdiction and
  version filters for A–D. Every retrieval system can search all 66 frozen sources.
  No expected document IDs, gold facts, answerability labels, or evidence are sent
  to the answering API.
- One request at a time. Systems rotate ABCD, BCDA, CDAB, DABC across successive
  questions. This balances position over complete four-question blocks; the
  six-question calibration is only approximately balanced.
- Query-embedding and reranker score caches are cleared before each measured
  request. Loaded model weights remain warm. D may reuse scores inside its own
  retrieval operation, as part of the architecture.
- One excluded, fresh C warm-up request on a generic question at each collection
  invocation. Its response is retained separately. It never enters answer scores.

Both the runner and evaluator reject mismatched code/model/request identities.
Retrieval data and reranker hashes are checked before and after a collection.
The lock records dependency versions; keep the pinned environment for collection.
The API must be restarted after its source files change. Collection checks its
loaded fingerprints against disk before sending benchmark questions.

Existing experiment directories cannot be relocked or silently overwritten.
Explicit `--resume` accepts only an ordered, unique prefix from the same locked
experiment. It collects missing responses only; it cannot import historical
answers. Failed/invalid returned responses are saved separately and cause an
error, rather than a silent rerun chosen for a better answer. A transport timeout
may leave a separate server log; it is not included without a validated response.
Only one collection process should use an experiment/service at a time.

## Scoring units

`final_test_atomic_units_v1.candidate.json` proposes 238 mandatory units for the
64 answerable final questions. The 16 negatives have no answer-fact units. The
builder uses an explicit boundary map, not a model's generated answers. Each unit
retains its exact character range in the approved reference; concatenating those
ranges reconstructs the entire reference with no omitted characters.

Compound identity, a conditional proposition, and the enumerated scope of one
right can remain one unit. Different constitutional rights, invalidated acts,
case outcomes, or remedial orders receive separate units. Display expansions
restore subjects, shared predicates or case attribution; the original full
reference and qualifications govern interpretation. Comparison units must
actually connect both cases. Review these boundaries before awarding points.

All units carry equal weight *within a question*. Macro answer metrics give equal
weight to questions; separately reported micro metrics weight individual fact
counts. More detailed cross-case references therefore do not silently dominate
the macro answer result. Positive/prohibitive qualifications remain separate
strict-success checks, not additional fact-recall points. A fact appearing in a
qualification does not acquire a second fact point.

The candidate and its hash-bound decision ledger are separate from frozen gold.
Approval concerns scoring granularity and faithful representation of the already
accepted substance. No new PDF review or waiting interval is required unless a
specific ambiguity is found. Pending units cannot be loaded as approved units,
and the main experiment cannot be locked without all 64 approved records.

## Pilot-derived named-article correction

The first new calibration exposed a C/D packing defect: Finland Section 21 was
retrieved, but matching article numbers from earlier-sorting countries filled
the final context. The correction scopes the single-article shortcut to one
country explicitly named in the question, matched against corpus jurisdiction
metadata, or an explicit request filter. Multiple-country, absent-country and
conflicting-country cases retain ordinary ranking. No gold document IDs or
answerability labels influence this rule; country aliases not matched explicitly
also fall back to ordinary ranking rather than an arbitrary country ordering.

Two regression tests exercise article-number collisions, casing/word boundaries,
multiple countries, absent scope and conflicting filters. The unchanged frozen
inventory is used for a second complete fresh six-question calibration under a
new runtime lock. The before-fix batch and matching API source snapshot remain
under `fresh_calibration_v1/`; the current batch is `fresh_calibration_v2/`.
Do not pool them or replace individual baseline answers. This correction uses
pilot/development evidence only and precedes every final-test model run.

## Calibration and human judgments

The six preselected pilot/development questions are `pilot_kosovo_001`,
`dev_kosovo_003`, `dev_kosovo_005`, `dev_kosovo_011`, `dev_comparative_002`, and
`dev_kosovo_015`. They cover direct lookup, qualified outcomes, multiple rights,
cross-case reasoning, a constitution question, and a corpus-relative negative.
They are exploratory, not a representative estimate of the final comparison.

Generate 24 fresh answers. Evaluate mechanical evidence metrics immediately.
Prepare 24 blinded answer records and 15 applicable answerable B–D context
records. Review contexts before generated answers. Correctness against frozen
sources, grounding in supplied passages, and citation support remain separate.
Pending semantic judgments stay null. The secondary nDCG requires the separate
pooled relevance labels; unjudged passages never count as irrelevant by default.

The runner records native candidate/fusion/reranking/packing/final traces,
prompt hashes, actual output, raw emitted citations, API and client latency,
and Ollama generation/load/token counts plus termination reason. Generation
limit hits and JSON parse failures must be reviewed, not silently discarded.
These latency records describe the warm-model policy. Dedicated cold-start,
memory, build-time and curation-cost measurements remain separate work.

## Main run, repeats and controls

After approval and calibration, create a **new** main lock and generate all 480
main answers. The lock preselects 20 stability questions using seed 20261031:
one per Kosovo answerable category in each final batch, plus a constitution
question in batches 1/3 and a negative in batches 2/4. Selection uses design
metadata, not performance. Collect three **additional** A–D repetitions of that
subset, each in a separate 80-response bundle: 240 extra responses. They do not
increase the number of independent benchmark questions. Main and repeat scores
must never be pooled as independent observations.

The common runner implements A–D. The protocol's control adapters and operational
measurement runner are now implemented separately; see the versioned
[controls supplement](evaluation_controls_supplement_v1.md) and
[fresh calibration report](research_calibration_v1/README.md). Research outputs
have separate schemas and cannot replace main answers. The main controls and
20-question performance study still need collection under their final locks.
Do not make a topology-specific causal claim from A–D alone.

## Commands (PowerShell, repository root)

```powershell
# Validate the reconciled, approved 239-unit sidecar and calibration import.
.\derived\.venv\Scripts\python.exe derived/reconcile_benchmark_review.py check

# Fresh main lock; this refuses pending or missing final units.
.\derived\.venv\Scripts\python.exe derived/run_experiment.py lock --scope main --experiment derived/artifacts/candidate/experiments/main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment derived/artifacts/candidate/experiments/main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json

# Repeat N = 1, 2, 3, after the main collection, each with the same lock.
.\derived\.venv\Scripts\python.exe derived/run_experiment.py collect --experiment derived/artifacts/candidate/experiments/main_v1 --units derived/benchmark/final_test_atomic_units_v2.approved.json --repetition 1
```

Fresh-calibration results, exact answers, and review instructions are linked from
`fresh_calibration_v2/README.md`. Its compressed JSON archive preserves every
native response and staged passage trace; it is independent of ignored local
working artifacts. The private mapping and system-labelled answers should be
consulted after blinded judgment.
