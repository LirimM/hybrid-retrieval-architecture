# Only the remaining oracle judgments

All 240 prescribed repeat answers, 162 contexts and 852 relevance grade slots are now covered by [verified, separately bound reuse](../repeat_label_reuse_v1/README.md). No repeat review remains.

Of 96 saved oracle answers, FT-B3-14 has identical prose and the same ordered E-label/source intervals/text as an approved main answer; its answer/context judgments are reused with explicit provenance. Its opaque span IDs and prompt hash differ, so this is judgment reuse, not a claim of identical generation.

Four further answers have identical prose but different context intervals: pilot_comparative_001, pilot_comparative_002, dev_comparative_001 and dev_comparative_002. Each oracle span omits one trailing newline present in the main span. Only source-independent judgments transfer; context grounding/citations remain pending without silently normalizing this difference.

**New work: 91 full answer reviews plus four grounding/citation-only completions; 95 corresponding context-support reviews.** No new pooled-relevance labels, negative-question decisions, main-120 labels or generations are needed.

Start with [instructions.md](instructions.md), then open the context reading and worksheet for Batch 01. The pilot/development/final identities remain explicit, and oracle results will remain separate diagnostics.

| Batch | Population | Contexts | Full new prose reviews | Grounding/citation-only | Files |
|---|---|---:|---:|---:|---|
| batch_01 | pilot/development | 32 | 28 | 4 | [Contexts](batch_01/01_context_reading.md), [context worksheet](batch_01/01_context_worksheet.md), [answers](batch_01/02_answer_reading.md), [answer worksheet](batch_01/02_answer_worksheet.md) |
| batch_02 | final-test diagnostic, first part | 32 | 32 | 0 | [Contexts](batch_02/01_context_reading.md), [context worksheet](batch_02/01_context_worksheet.md), [answers](batch_02/02_answer_reading.md), [answer worksheet](batch_02/02_answer_worksheet.md) |
| batch_03 | final-test diagnostic, second part | 31 | 31 | 0 | [Contexts](batch_03/01_context_reading.md), [context worksheet](batch_03/01_context_worksheet.md), [answers](batch_03/02_answer_reading.md), [answer worksheet](batch_03/02_answer_worksheet.md) |

[Reuse audit](reuse_audit.json) and [preparation validation](preparation_validation.json) record exact identities. Pending cells are not zero scores. Original 120-question main results and all raw responses remain unchanged.

Next-step prompt:

> Review Oracle Batch 01 using only its new pending cells. Preserve approved reused source judgments, flag any genuinely unresolved interpretations, and keep all main results unchanged.
