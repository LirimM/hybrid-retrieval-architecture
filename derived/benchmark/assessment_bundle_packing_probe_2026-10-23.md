# Development D evidence-packing probe — 23 October 2026

**Source-audit correction:** This historical table used the then-current four-span draft evidence set for `dev_kosovo_011`. A later check of the original KI185/21 page 47 found that the expected no-compensation/no-transition reason needs a fifth span (`50251e76828df2732c91a722`). Under the corrected draft evidence set, this run's complete-context count is **10/11**, not 11/11. The original run data and table below remain intact for comparison; the newer graph and answer run are reported separately.

The eleven previously reviewed fact-described Kosovo drafts were rerun with the same 66-document corpus, graph v3, Qwen3 reranker, Qwen3.5 4B generator, eight-span limit, and 3,000-token evidence budget. Only candidate development D's final-context packing changed. The preceding A/B/C results remain in `../artifacts/candidate/qa/fact_described_smoke_11_v3_retrieval.json`; the new D responses and retrieval screens are in ignored `../artifacts/candidate/qa/fact_described_smoke_11_v4_packing.json`. Exact new answers and packed span IDs are also tracked in [assessment_bundle_11_answer_review.md](assessment_bundle_11_answer_review.md). Run IDs, full passage text, model settings, and token estimates are in the raw JSON files.

The new `candidate-assessment-bundles-v1` policy selects the leading judgment from reranked results, or two leading judgments for a comparative prompt. It reserves complete issue/outcome support groups from the matching development-graph assessments, then fills remaining space with reranked spans from those judgments. It does not use question IDs, expected answers, or gold span IDs. The policy and selected assessment IDs are logged. Corpus and graph bytes were unchanged.

| Diagnostic on eleven development drafts | Prior D ranked packing | D assessment-bundle packing |
|---|---:|---:|
| Complete *draft* evidence set in final context | 6/11 | 11/11 |
| Complete draft evidence in unreranked top 20 | 11/11 | 11/11 |
| Final context limit | 8 spans / 3,000 tokens | 8 spans / 3,000 tokens |

The `_008` answer now names Articles 31, 32, and 54; previously it omitted Article 32. `_010` retained the arbitration finality and substantial-and-compelling-reason result with both draft evidence anchors. `_011` now receives both two-span property assessments, but its answer still omits the limitation to the unexpired licence period and the compensation/transition qualification. The licence-date draft `_004` remains on hold because the original judgment conflicts internally. The other seven answers retain the main requested direction; no claim-level citation review has been completed, so this is not an eleven-question accuracy score.

The graph assessments and draft evidence anchors overlap, and these prompts were used for development. This result shows that the prior D retrieval bottleneck was largely the rerank-to-context handoff on this set. It does not establish generalization, independent KG advantage, or final answer correctness. Review new development prompts, adjudicate claims and cited spans, and freeze corpus, graph, questions, and settings before the final C–D comparison. The first `_011` generation attempt encountered transient Ollama HTTP 500/timeouts and completed on the runner's bounded retry; local reliability still needs a timed-run check.

Reproduce after starting `./derived/start-local.ps1 -Corpus candidate -DevelopmentGraph` from the repo root:

```powershell
.\derived\.venv\Scripts\python.exe derived\run_question_smoke.py --output derived\artifacts\candidate\qa\fact_described_smoke_11_v4_packing.json --systems D
```
