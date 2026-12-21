# Gemma review: remaining work

The frozen Gemma run contains 120 questions × four systems = 480 answers.
Every question now has a blinded reading packet. The native evaluator reports
54 complete answer reviews and 426 pending. Accepted context/relevance labels
are tracked separately in the comparison report.

| Stage | Questions | Answers | Status |
|---|---:|---:|---|
| [Batches 01–02](batch_01/worksheet_proposed.md) | 8 | 32 | Answer-level approved; 14 fully reviewed and imported, 18 claim/citation reviews pending |
| [Batch 03](batch_03/README.md) | 10 | 40 | Answer-level approved; 13 fully reviewed abstentions imported, 27 claim/citation reviews pending |
| [Batch 04](batch_04/README.md) | 12 | 48 | Answer-level approved; 7 fully reviewed abstentions imported, 41 claim/citation reviews pending |
| [Batch 05](batch_05/README.md) | 12 | 48 | Answer-level approved for nonpending labels; 7 fully reviewed abstentions imported, 41 claim/citation reviews pending |
| [Batch 06](batch_06/README.md) | 12 | 48 | Answer-level approved; 13 fully reviewed abstentions imported, 35 claim/citation reviews pending |
| [Batch 07](batch_07/README.md) | 13 | 52 | Held-out final test; assistant answer-level assessment prepared under blanket approval; claim/citation judgments pending |
| [Batch 08](batch_08/README.md) | 13 | 52 | Held-out final test; assistant answer-level assessment prepared under blanket approval; claim/citation judgments pending |
| [Batch 09](batch_09/README.md) | 20 | 80 | Pilot/development; assistant answer-level assessment prepared under blanket approval; claim/citation judgments pending |
| [Batch 10](batch_10/README.md) | 20 | 80 | Pilot/development; assistant answer-level assessment prepared under blanket approval; claim/citation judgments pending |

Totals: 54 complete and 426 pending in the native human evaluator. The 162
remaining answers from batches 01–06 have author-approved answer-level labels
but incomplete claim/citation review. The 264 answers from batches 07–10 have
assistant answer-level assessments under blanket approval; the user did not
inspect each one. Some negative-scope judgments and five batch-05
qualifications remain explicitly pending. Do not describe those assistant
assessments as individual human judgments. The evaluator requires
complete claim inventories, source correctness, grounding and citation
dispositions before answer-quality tables can be produced.

Retrieval and mechanical comparison values already available appear in the
[Qwen–Gemma comparison](../gemma_qwen_main_comparison_v1.md). Full Gemma
fact F1, strict answer success, grounding, citation and negative-question
metrics remain pending.
