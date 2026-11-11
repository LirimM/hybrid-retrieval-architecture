# Authoritative artifacts and their roles

All paths below are relative to the repository/archive root. Historical preparation files remain unchanged; their pending status is not the current review status.

| Role | Location | Status / boundary |
|---|---|---|
| Evaluation overview | [Summary and subgroup results](../evaluation_summary_v1/README.md), [tables and figures](../results_chapter_v1/README.md) | Overall descriptive, held-out, Kosovo and diagnostic results |
| Held-out primary results | [final_test_results_v1](../final_test_results_v1/README.md) | 80 questions; F1 on 64 answerable, 16 negatives separate; primary Kosovo n=52 |
| Split and combined main results | [supplementary_120_results_v1](../supplementary_120_results_v1/interpretation.md) | All 120 adjudicated; combined reporting descriptive |
| Readable main answers | [main_answers.md](../final_experiment_v1/main_answers.md) | Original A-D outputs with pilot/development/final headings |
| Main/repeat raw bundles and lock | `derived/benchmark/final_experiment_v1/{main,repeat_1,repeat_2,repeat_3}.json.gz`, `main_lock.json` | 480 main + 240 repeats, same 20 stability questions |
| Final labels | `derived/benchmark/final_experiment_v1/reviews/main/final_test/` | Bound answer/context/relevance labels plus private mappings |
| Pilot/development accepted labels | `derived/benchmark/exploratory_review_v1/_private/working_labels/{pilot,development}/` | Native pending templates are historical; these are accepted imports |
| Repeat labels and scores | [repeat_label_reuse_v1](../repeat_label_reuse_v1/README.md) | Exact-input reuse with source/target proofs; no extra independent observations |
| Oracle labels | `derived/benchmark/oracle_review_v1/working_labels_v1/state.json` | All 96 pairs complete; three approval/closure receipts |
| Oracle results and answers | [oracle_diagnostic_v1](../oracle_diagnostic_v1/README.md), [scored prose](../oracle_diagnostic_v1/answers_with_scores.md) | Separate reference-fed diagnostic; 24 negative requests N/A |
| Control/performance archive | `derived/benchmark/final_experiment_v1/research/` | Controls 600, performance 160; research lock and archive digests |
| Timing and control report | [final_experiment_summary_v1](../final_experiment_summary_v1/README.md) | Retained collection snapshot; later semantic closure supersedes pending entries |
| Benchmark/gold/scoring identity | `derived/benchmark/benchmark_gold_120_manifest.json`, `final_test_atomic_units_v2.approved.json` | Approved inventory, 239 final-test fact units + 78 pilot/development units |
| Original PDF archive / adjusted texts | `resources/`, `derived/adjusted_sources/candidate_text/` | Source bytes preserved; adjusted text hashes and exact character offsets retained |
| Graph provenance | `derived/review/reviewed_graph_freeze.json`, reviewed coverage, ontology/SHACL files | 46 Kosovo judgments, selected issues; original 20 constitutions remain vector sources |

Private mapping here means system-blinding/annotation provenance, not a fresh independent review. The archive contains public-source legal materials and review histories; decide which source PDFs may be redistributed under their original terms before public deposit. No license is granted by this handoff.
