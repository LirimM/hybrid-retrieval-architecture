# Plan progress — 18 October 2026

Bars mark completed implementation gates within the **eight-document development pilot**, not a thesis-completion estimate.

| Gate | Progress | Evidence |
|---|---|---|
| Pilot source inventory and freeze | `██████████` 100% | 67 PDFs screened; eight source hashes and review notes frozen for development only |
| Pilot vector and hybrid retrieval | `██████████` 100% | Chroma, exact vectors, BM25, three local processes; rebuilt after extraction repair |
| Pilot semantic graph | `██████████` 100% | Eight scoped assessments, 40 source-checked assertions, SHACL and offset checks |
| A–D end-to-end wiring | `██████████` 100% | A abstention, B dense abstention, C sourced answer, D distinct findings observed in smoke tests |
| Final source-review workflow | `██████████` 100% | Durable candidate decisions, source-hash checks, duplicate rules, guarded manifest freeze |
| Final thesis corpus freeze | `░░░░░░░░░░` 0% | 66 final selections remain pending; no final manifest exists |
| Frozen benchmark and evaluation | `░░░░░░░░░░` 0% | No final-test questions or quality claims yet |

## Completed in this milestone

- [x] Preserved every file in `resources/`; all adjusted sources, code, notes, models, and generated data are under `derived/`.
- [x] Audited 47 judgment and 20 constitution PDFs. Identified the byte-identical KI184/23–KI185/23 pair, visually blank pages, and defective Italy PDF. Saved a separate Italy structured-text candidate with provenance; it is not indexed.
- [x] Published a selection rubric and candidate register. Froze the eight-document **development pilot** with explicit source hashes, review reasons, and unresolved metadata.
- [x] Corrected constitution extraction to use the main text column and carry article identity across pages. Rebuilt the persistent Chroma index and graph against this extraction.
- [x] Built RDF and GraphML from reviewed court findings, with scoped article/issue/outcome relationships and supporting chunks. Verified ten non-citing case pairs connected by a reviewed fair-trial right.
- [x] Installed and pinned the local Qwen3.5 4B generator and Qwen3 0.6B reranker. Exposed `/search`, `/expand`, and A–D `/answer`; logged evidence, model identity, and fingerprints.
- [x] Rechecked Article 40 after narrowing single-article evidence packing: C used both page 13 and 14 spans and returned the specific limitation grounds with citations to both.
- [x] Verified chunk offsets/source hashes, sampled approximate Recall@10 against exact vectors, graph SHACL and support links, and local service health.
- [x] Added `derived/review/candidates.json` for 67 original PDFs and the Italy XML replacement. Two source-defect/duplicate exclusions are recorded; 66 final selections remain pending, including eight development-pilot sources. A freeze attempt correctly refused to write a final manifest. The review validator checks hashes, completeness, scoped findings, and source evidence, and protects an existing frozen manifest from replacement.
- [x] Generated `derived/review/triage.csv` with 47 judgment operative-section leads and clearly unverified date hints; the review workflow tests cover blocked, valid synthetic, and immutable-freeze cases.

## Open gates before final experiments

- [ ] Review the 66 pending final selections against official records: source URLs, decision/publication dates, translation status, amendment coverage, legal-content diversity, operative findings, and exclusions. This includes the 57 previously unresolved PDFs, eight pilot sources awaiting final selection, and the Italy XML replacement. Then freeze the **final** corpus.
- [ ] Manually quality-check article and judgment spans, including continuation and attribution, before using them as gold evidence. The corrected extraction has only automated integrity checks so far.
- [ ] Develop and freeze questions and gold spans after the final corpus freeze; use development questions to compare chunking, embeddings, candidate depth, and reranker quality. The reranker overranked generic constitutional passages in one Article 40 probe.
- [ ] Adjudicate answer claims and citations. A generated citation being within supplied evidence does not establish claim support; run logs mark `citation_support_checked=false`.
- [ ] Freeze system settings and run the planned A–D retrieval, answer-quality, latency, and ablation evaluation. The smoke tests establish execution, not accuracy.

## Reproduce

See [derived/README.md](derived/README.md) for setup, build, start/stop, API calls, and verification commands. Generated indexes and run logs are local under ignored `derived/artifacts/`.
