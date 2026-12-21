# Qwen and Gemma local main-run comparison

Both experiments contain 120 questions × four systems = 480 fresh responses.
Qwen used `qwen3.5:4b` in `final_main_v1`; Gemma used
`gemma4:e2b-it-qat` in `gemma_e2b_local_qwen_mode_main_20261221`.
Both used the candidate corpus, the reviewed graph, and the pinned
Qwen3-Reranker-0.6B. Gemma's run resumed after a Windows-update restart;
its completed journal and bundle passed the frozen-lock evaluator.

## Final-test comparison

There are 80 final-test questions: 64 answerable and 16 negative. Percentages
below use the 64 answerable questions per system. A has no retrieval context.

| System | Qwen complete evidence at 3000 | Gemma complete evidence at 3000 | Qwen client latency p50 / p95 | Gemma client latency p50 / p95 |
|---|---:|---:|---:|---:|
| A | N/A | N/A | 2.4 / 18.8 s | 1.4 / 2.4 s |
| B | 17.2% | 17.2% | 26.8 / 42.9 s | 18.8 / 24.0 s |
| C | 25.0% | 25.0% | 81.5 / 112.7 s | 74.0 / 308.7 s |
| D | 34.4% | 34.4% | 91.3 / 126.8 s | 84.7 / 368.3 s |

The accepted Qwen final-test review gives the following additional values.
Gemma context and ranking values reuse those judgments only where the question,
final evidence text/source offsets and pooled passage IDs were verified equal.
Gemma answer-quality cells remain pending because its prose differs.

| Metric (64 answerable final-test questions unless noted) | Qwen A | Qwen B | Qwen C | Qwen D | Gemma A | Gemma B | Gemma C | Gemma D |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Macro factual F1 | 5.3% | 45.8% | 56.2% | 58.8% | Pending | Pending | Pending | Pending |
| Strict answer success | 0% | 17.2% | 20.3% | 23.4% | Pending | Pending | Pending | Pending |
| Semantically sufficient context | N/A | 28.1% | 42.2% | 50.0% | N/A | 28.1% | 42.2% | 50.0% |
| Pooled nDCG@10 | N/A | 0.539 | 0.691 | 0.764 | N/A | 0.539 | 0.691 | 0.764 |

The prespecified primary population is 52 answerable Kosovo final-test
questions. On both runs, complete evidence was 17.3% for C and 30.8% for D,
a D–C difference of 13.5 percentage points (case-family cluster bootstrap
95% CI: 1.9 to 25.0 points). Wins/losses/ties: 9/2/41. Retrieval scores are
identical because generation happens after retrieval; they do not measure
answer quality of the two LLMs. The latency values describe these local runs,
which were not controlled as a model-speed benchmark.

## Review status

The evaluator prepared 480 blinded Gemma review packets and scored all 480
responses mechanically. **Fifty-four Gemma answer reviews are accepted; 426 are
pending.** These 54 are approved subsets of batches 1–6 and do not support
system-wide answer-quality estimates. For the
held-out final test, 192 accepted Qwen context judgments and 64 graded
relevance pools were reused after verifying unchanged retrieval inputs. The
receipt is `review/retrieval_review_reuse_receipt.json`. Gemma and Qwen share
no identical answer text among the 480 paired main responses, so none of
Qwen's answer judgments can be transferred. Qwen's authoritative accepted
review, in `final_experiment_v1/reviews/main/`, is
complete; the earlier `final_experiment_v1/metrics/main/` files are historical
pending exports. Qwen's fully adjudicated values appear in
`evaluation_summary_v1/` and the thesis tables. Gemma's answer-specific
metrics—fact recall/F1, factual precision, grounding, faithfulness, citation
quality, and correct abstention—must remain unscored until valid judgments for this
run are completed. An assistant assessment cannot be recorded as `origin=human`.
Assistant answer-level assessments now cover the remaining 264 responses in
batches 7–10 under the user's blanket authorization; these were not
individually human-reviewed, and exact claim/source/grounding/citation
judgments remain pending. They are not included in the 54 complete native
reviews or in the thesis answer-quality table.
An explicitly preliminary comparison of paired factual recall and scoped
abstention appears in
`gemma_answer_review_batches_v1/preliminary_fact_recall_comparison.md`.
The focused full held-out generator-sensitivity summary is in
`gemma_answer_review_batches_v1/focused_model_sensitivity_v1.md`.
Qwen also has three separate stability-repeat collections; no Gemma repeat
collection has been made, so stability comparisons are unavailable.
Across pilot and development, 94 more unchanged context judgments and 31
identical relevance pools were reused. Two pilot contexts and one pilot pool
still need fresh review. Thus 286 of 288 applicable Gemma contexts and 95 of
96 relevance pools have accepted judgments. The remaining 426 answer
judgments are pending.

## Thesis table coverage

| Existing thesis table | Gemma status |
|---|---|
| 5.1 Retrieval and evidence | Complete for the same held-out questions; unchanged retrieval inputs |
| 5.2 Factual answer quality | Requires new Gemma answer judgments |
| 5.3 Domain comparison | Retrieval, sufficient context and nDCG available; factual F1 and strict success require new answer judgments |
| 5.4 Claim correctness, grounding and citations | Requires new Gemma claim and citation judgments |
| 5.5 Abstention on negative questions | Requires new Gemma answer judgments |
| 5.6 Retrieval controls | Qwen control measurements are separate; no Gemma control collection exists |
| 5.7 Reference-evidence control | Requires new Gemma reference-fed generations and judgments |

This is the main A–D comparison, not a completed replication of all Qwen
stability, control and oracle experiments.

Sources: Qwen's *mechanical* split metrics are under
`final_experiment_v1/metrics/main/{pilot,development,final_test}/metrics.json`;
its adjudicated results are in `evaluation_summary_v1/report_data.json`.
Gemma's frozen input is
`../artifacts/candidate/experiments/gemma_e2b_local_qwen_mode_main_20261221/run/responses.json`;
its prepared packets and evaluator output are in the adjacent `review/` and
`scores/` directories. The generated Gemma artifacts are ignored by Git under
`derived/artifacts/`; preserve them separately for thesis reproducibility.
