# Completed fresh experiment — measured results and review handoff

All planned collection is complete: **480 main + 240 repeat + 96 oracle + 160 performance = 976 measured generations**.
Controls contain 600 requests, including 480 retrieval-only requests and 24 negative oracle requests without generation.
Excluded warmups remain outside measured counts. Frozen source, graph, gold and experiment settings are unchanged.

## Primary retrieval result

On 52 answerable Kosovo final-test questions, C retrieved complete annotated evidence for **9/52 (17.3%)**, and D for **16/52 (30.8%)**.
D−C is **13.46 percentage points**, with a 95% case-family cluster-bootstrap interval of **[1.89, 25.00]** (42 clusters, 5,000 resamples; seed 20261031).
There are nine D wins, two losses and 41 ties. Shared-case-component sensitivity uses 25 clusters: [3.77, 23.64] points.

AllEvidence@3000 checks complete approved span sets in the final context under the common eight-passage/3,000-token budget.
Absolute annotated coverage remains limited. Alternative sufficient wording may require the separate semantic context review.
Answer correctness, fact precision/recall/F1, context sufficiency, grounding, citation support, negative abstention and nDCG remain **pending**.

## Split-specific retrieval

| Split | System | Complete annotated evidence | Macro span recall |
|---|---|---:|---:|
| pilot | B | 3/16 (18.8%) | 25.0% |
| pilot | C | 5/16 (31.2%) | 43.2% |
| pilot | D | 7/16 (43.8%) | 46.9% |
| development | B | 3/16 (18.8%) | 32.3% |
| development | C | 3/16 (18.8%) | 35.4% |
| development | D | 6/16 (37.5%) | 63.6% |
| final_test | B | 11/64 (17.2%) | 30.0% |
| final_test | C | 16/64 (25.0%) | 40.9% |
| final_test | D | 22/64 (34.4%) | 49.9% |

Pilot/development are exploratory. The 64 answerable final questions include 52 Kosovo and 12 comparative items.
A has no retrieval score. Negative questions are outside the evidence-coverage denominator.

## Controls

| Population | Control | Complete annotated evidence |
|---|---|---:|
| development | bm25_only | 2/16 |
| development | flat_metadata | 6/16 |
| development | gold_context | 16/16 |
| development | no_citations | 6/16 |
| development | structure_citations | 6/16 |
| final_kosovo | bm25_only | 9/52 |
| final_kosovo | flat_metadata | 16/52 |
| final_kosovo | gold_context | 52/52 |
| final_kosovo | no_citations | 16/52 |
| final_kosovo | structure_citations | 16/52 |
| final_test | bm25_only | 11/64 |
| final_test | flat_metadata | 21/64 |
| final_test | gold_context | 64/64 |
| final_test | no_citations | 22/64 |
| final_test | structure_citations | 22/64 |
| pilot | bm25_only | 6/16 |
| pilot | flat_metadata | 7/16 |
| pilot | gold_context | 16/16 |
| pilot | no_citations | 7/16 |
| pilot | structure_citations | 7/16 |

Gold-context coverage is a construction check; its 96 generated answers still require semantic scoring.
The structure/citation control matches D's overall final-test coverage count (22/64); flat metadata reaches 21/64.
This limits claims about an added benefit from semantic traversal or ontology topology: reviewed support membership also helps.
No-citation final contexts equal main D for 120/120 questions.
Citation edges are inactive in D, so that control checks equivalence. These controls do not establish a topology-specific causal effect.

## Controlled performance

Each cell has 20 prespecified questions; seconds are client elapsed p50/p95.

| System | Model-cold p50 / p95 | Warm p50 / p95 |
|---|---:|---:|
| A | 9.8 / 22.9 | 1.9 / 16.0 |
| B | 34.9 / 51.9 | 22.4 / 39.0 |
| C | 109.7 / 130.6 | 98.7 / 119.9 |
| D | 119.8 / 147.1 | 111.9 / 136.4 |

Model-cold verifies model unload; OS caches, services and framework state remain. Warm can reuse Ollama prompt cache.
C/D CPU reranking contributes substantial overhead. Memory covers the shared three-service deployment, including idle services for A; summed RSS can double-count shared pages.
Sampled peak summed RSS across cells ranges from 5.01 to 7.37 GiB; this is neither standalone minimum RAM nor GPU peak usage.
Memory sampler errors: 0; unobserved deployment-root occurrences: 0.

## Stability and technical quality

| System | Identical prose in all four runs / 20 | Identical final context / 20 |
|---|---:|---:|
| A | 20 | 20 |
| B | 20 | 20 |
| C | 20 | 20 |
| D | 20 | 20 |

Exact prose agreement measures consistency, not correctness. The repeats do not increase the number of independent questions.
Main responses with JSON parse errors: 4; generator length-limit hits: 4.

## Review files — start with contexts

Main final-test review folder: [reviews/main/final_test](../final_experiment_v1/reviews/main/final_test/).

1. Read `context_packets.json`; fill `context_labels.json` using supplied E passages and approved facts/qualifications.
2. Read `answer_packets.json`; fill `answer_labels.json` for facts, qualifications, prose claims, source correctness, grounding, citation associations and negative scope.
3. Read `relevance_packets.json`; fill `relevance_labels.json` with 0/1/2 passage grades and reasons.
The folder README defines the fields. Keep `mapping_private.json` hidden while grading; no reviewer name or review-date fields are required.

| Main split | Answer reviews | Context reviews | Pooled passage grades |
|---|---:|---:|---:|
| pilot | 80 | 48 | 299 |
| development | 80 | 48 | 269 |
| final_test | 320 | 192 | 1037 |

Pilot and development have their own sibling review folders; repeats stay under `reviews/repeat_1`, `repeat_2` and `repeat_3`.
The [main system-labelled answers](../final_experiment_v1/main_answers.md) provide a convenient comparison view after blinded review.
Separate [oracle prose](oracle_answers.md) is unscored; full oracle evidence and generation records remain in `research/controls.json.gz`.
No old calibration labels were transferred to these fresh responses. All 720 main/repeat response labels and oracle correctness remain unadjudicated.

## Next

Review a manageable context batch first, then the corresponding answers/citations and pooled passage relevance. Compute semantic scores only from completed bound labels.
Preserve the held-out results and configuration; use later implementation changes as a separate experiment rather than tuning this run.

Reproduce this verification/report with `derived/.venv/Scripts/python.exe derived/summarize_full_experiment.py`.
