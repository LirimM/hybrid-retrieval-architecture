# Fresh controls and performance calibration

**30 control requests; five oracle generations; eight fresh cold/warm A–D generations. Zero held-out answers.**

These are implementation checks on six selected pilot/development questions, not final benchmark estimates. The original calibration answers and frozen artifacts are unchanged.

Controls and performance have separate locks. The performance setup adds a bounded Ollama-unload readiness wait after the initial guard stopped before any measured response. Source snapshots/AST checks verify that only `reset_models` changed; A–D answering/retrieval code, data, prompts and model settings are identical. All eight performance answers use the same corrected service version. This setup revision is complete before the final main lock.

## Control evidence checks

| Control | Complete annotated evidence / answerable | Negatives (N/A) |
|---|---:|---:|
| bm25_only | 2/5 | 1 |
| structure_citations | 3/5 | 1 |
| no_citations | 3/5 | 1 |
| flat_metadata | 3/5 | 1 |
| gold_context | 5/5 | 1 |

Gold-context coverage is an oracle construction check, not a retrieval win. Generated oracle answers have no automatic semantic accuracy score. Other controls are retrieval-only.

No-citation final contexts match the earlier fresh v2 D contexts for 6/6 questions. Citation edges are inactive in D's algorithm; this is an equivalence check.

The structure/citation control retains author-selected support membership but removes semantic labels from ranking. It therefore does not estimate an annotation-free graph. Flat metadata retains the same reviewed knowledge and support rows without semantic edge joins. These comparisons do not isolate topology alone.

## Controlled model-cold/warm smoke

One pilot question per system/condition; **n=1 per cell**. p50 equals p95 here and cannot describe a latency distribution. The final design uses 20 prespecified questions per cell.

| Condition / system | Client p50=p95 (s) | Generator-call (s) | Sampled peak deployment RSS (MiB) |
|---|---:|---:|---:|
| model_cold/A | 15.113 | 15.090 | 2848.0 |
| model_cold/B | 28.307 | 26.685 | 2911.9 |
| model_cold/C | 104.800 | 34.282 | 6314.9 |
| model_cold/D | 100.885 | 23.942 | 5544.5 |
| warm/A | 7.759 | 7.709 | 2848.2 |
| warm/B | 15.711 | 14.689 | 3543.3 |
| warm/C | 82.887 | 21.013 | 7130.7 |
| warm/D | 89.373 | 12.350 | 7182.9 |

RSS covers the shared three-service deployment and descendant workers, including idle services for A. It is not the minimal standalone footprint of each architecture. Shared pages can be counted more than once; private-commit and per-process counters are retained in the raw data. GPU peaks are not measured. Ollama `size_vram` snapshots are separate model-residency observations.

Model cold means verified pinned-model unload plus reranker release; OS caches, service/framework state and allocators remain. Warm repeats retain model/prompt-cache state while clearing query and score caches. No controlled-performance request overlapped the isolated construction profile or another benchmark request.

## Isolated reconstruction costs

| Stage | Seconds |
|---|---:|
| frozen_input_load_seconds | 0.159 |
| bm25_tokenize_index_save_seconds | 0.768 |
| chroma_create_insert_seconds | 5.673 |
| approved_graph_parse_seconds | 0.133 |
| graph_materialize_serialize_seconds | 0.249 |
| graph_shacl_hash_validation_seconds | 0.065 |

Validated all 6,473 frozen vectors and the 178-node/340-edge graph in a separate directory. SHACL and before/after input hashes passed. These are reconstruction/materialization timings from cached embeddings and approved RDF, not historical extraction or human annotation time.

Construction memory also has an external process-tree sampler: native index construction cannot hold its Python GIL. The inner thread sampler and observed gaps remain in the archive for audit. The external scope includes library imports and validation as well as construction; all memory peaks remain sampled observations.

Human effort is recorded separately in [curation_effort_v1.json](../curation_effort_v1.json); unrecorded minutes remain null. The [hardware/runtime snapshot](../research_environment_v1.json) records CPU, RAM, GPU/driver, power scheme, dependency and Ollama versions.

## Saved outputs

- `controls.json.gz`: complete control traces, requests and five raw oracle answers.
- [Performance archive](../research_performance_v1/performance.json.gz): eight native A–D answers, model-residency checks, memory and timing records.
- `oracle_answers.md` and `performance_answers.md`: readable exact answer prose.
- `research_lock.json`, `source_snapshot.zip`, `validation.json`: locked settings, exact source bytes and input hashes.
- `controls_summary.json`, [performance summary](../research_performance_v1/performance_summary.json), `construction_profile.json`: numerical measurements.

## Next

No new substantive judgment blocks main collection. Lock the main and research configurations with the approved 239-unit sidecar, then collect all 120 × A–D answers afresh, the prescribed repeats and controls. Review newly generated answer claims/citations and pooled relevance afterwards. Keep pilot/development/final and answerable/negative populations separate. Do not tune from held-out results.
