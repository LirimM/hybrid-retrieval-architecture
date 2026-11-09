# Current evaluation closure and remaining judgments

The completed main 120-question evaluation is preserved. The prescribed repeats now have verified provenance-bound semantic labels in a separate diagnostic folder. Only new oracle judgments remain before all planned answer-quality diagnostics can be closed.

| Population | Saved responses | Current status |
|---|---:|---|
| Main 120 questions × A–D | 480 | Complete: 288 applicable contexts and 1,605 relevance grades; primary and supplementary scores unchanged. |
| Three repeats of the same 20 questions × A–D | 240 | Complete by exact-input label reuse: 162 contexts and 852 relevance grade slots; all non-timing scores equal their approved main counterparts. |
| Gold-context oracle | 96 | One fully reused; four inherit source judgments only; 91 contain new prose. New work is 95 context reviews, 91 full answer reviews and four grounding/citation completions. |

## Repeats — no manual review remains

The [repeat reuse results](../repeat_label_reuse_v1/README.md) certify equality of every run field except the explicitly excluded operational fields: run ID, generation/API elapsed time and Ollama timing/token telemetry. This includes the exact raw response, answer prose, model/options, prompt hash, full evidence trace, final E ordering, citations and selected assessments. Relevance pools match by their content hashes and passage membership.

Each copied annotation retains its approved source verdicts and receives the actual target-record binding plus source/target IDs, source-label hash and input-equivalence fingerprint. Original main labels and native repeat templates remain unchanged. The frozen evaluator accepts and scores the separate copies, and every non-timing metric matches the corresponding main result.

Repeats measure consistency on 20 distinct stability questions; source/case dependence still applies. They do not add 240 independent questions, enlarge the main-120 denominator or replace any main response.

## Oracle — review only new cells

The [oracle handoff](../oracle_review_v1/README.md) uses the original saved gold-context generations and exact frozen sources. No new model invocation occurred. The 24 negative gold-context requests were N/A and have no generated oracle answer. No oracle pooled-relevance/ranking judgments are needed.

FT-B3-14 has identical answer prose and the same ordered E-label/source intervals/text as an approved main response. Its answer and context judgments are reused. Opaque span IDs and prompt hashes still differ; this is equivalence of judgment inputs, not identical generation.

For pilot_comparative_001, pilot_comparative_002, dev_comparative_001 and dev_comparative_002, prose is identical but the oracle span omits a trailing newline found in the main span. Facts, source correctness, qualifications, behavior and inventories transfer. Grounding, citations and context support remain pending under the strict source-interval comparison. Existing source verdicts agree across all eligible matching main responses; donor selection never uses performance.

| Review batch | Population | Context reviews | Full new answer reviews | Grounding/citation only |
|---|---|---:|---:|---:|
| [01](../oracle_review_v1/batch_01/01_context_reading.md) | 16 pilot + 16 development | 32 | 28 | 4 |
| [02](../oracle_review_v1/batch_02/01_context_reading.md) | Final-test oracle diagnostic, first part | 32 | 32 | 0 |
| [03](../oracle_review_v1/batch_03/01_context_reading.md) | Final-test oracle diagnostic, second part | 31 | 31 | 0 |

Within each batch, read `01_context_reading.md` and label `01_context_worksheet.md` first. Then use `02_answer_reading.md` and `02_answer_worksheet.md`. The [instructions](../oracle_review_v1/instructions.md) define the labels and identify locked reused fields. Gold-set coverage alone is not automatic context sufficiency or correct answering; the previously noted KI108/22 pilot hearing-anchor limitation is retained.

All new cells remain pending rather than zero. No aggregate oracle semantic result is published yet. The control condition stays outside the A–D main-run schema and all primary/supplementary main outputs.

After source-based oracle adjudication, produce the separate oracle diagnostic metrics and integrate the supplementary/diagnostic evidence into the thesis presentation. The existing 80-question primary results and 120-question descriptive results are already usable and unchanged.

Next-step prompt:

> Review Oracle Batch 01 using only the new pending cells. Preserve the reused source judgments and all completed main results. Flag only unresolved interpretations before importing the new oracle judgments.
