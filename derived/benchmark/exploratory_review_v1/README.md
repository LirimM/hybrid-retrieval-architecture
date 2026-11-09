# Review the remaining 40 pilot/development questions

**Closed after author approval.** All six worksheets are imported: 160 answers/citations, 96 contexts and 568 passage grades. The [120-question supplementary results](../supplementary_120_results_v1/interpretation.md) are published, with the held-out 80-question results preserved. See the [approval/import closure](closure.md). The preparation instructions below describe the original blank handoff; no new main-run labeling is needed.

**All responses already exist. Only the semantic judgments are pending. No rerun is needed.** Two larger batches retain split membership: Batch 01 has 20 pilot questions; Batch 02 has 20 development questions. The 80-question final-test report is already complete and is preserved.

## Start here

1. Read [review_guide.md](review_guide.md).
2. Open [Batch 01 context instructions](batch_01_pilot/01_contexts/instructions.md) and fill [its context worksheet](batch_01_pilot/01_contexts/worksheet.md).
3. Complete [Batch 02 contexts](batch_02_development/01_contexts/worksheet.md) using [its instructions](batch_02_development/01_contexts/instructions.md), before reading generated answers.
4. Continue to the answer/citation and passage-relevance worksheets listed in each batch README. You may return each stage separately.

| Batch | Questions | Contexts | Answers/citations | Passage grades | Open |
|---|---:|---:|---:|---:|---|
| 01 Pilot | 20 | 48 | 80 | 299 | [Batch files](batch_01_pilot/README.md) |
| 02 Development | 20 | 48 | 80 | 269 | [Batch files](batch_02_development/README.md) |

Edit only the six `worksheet.md` files, returning completed copies. Reading parts and R/E/P aliases provide the evidence. Do not edit source PDFs, adjusted texts, native JSON packets, `_private` mappings or original final-test records. Reviewing these outputs does not re-open the already approved question/reference gold.

## If reviewing in another application

[review_bundle_pilot.zip](review_bundle_pilot.zip) and [review_bundle_development.zip](review_bundle_development.zip) include the readable evidence, instructions and blank worksheets, with no private mappings. Original PDFs are linked locally but are not copied into the ZIPs. Attach the relevant original PDF if a claim needs full-page inspection. [questions_40.txt](questions_40.txt) lists all questions without model answers.

## After adjudication

Validated imports go to separate working labels, preserving the original native pending templates and all final-test artifacts. Run `derived/import_exploratory_review.py --help` for validation/import; `--apply` writes only adjudicated decisions. The source-based reconciliation/approval process remains the same as for earlier batches.

```powershell
& derived/.venv/Scripts/python.exe derived/summarize_benchmark_120.py
```

This command reports pending counts now. It refuses to publish supplementary semantic results until both batches have complete validated labels and import receipts. After adjudication it writes a new split-specific and combined descriptive 120-question report; the original 80-question report and 52-question Kosovo primary estimate stay unchanged. Fact F1 uses 96 answerable questions in the combined view; 24 negatives are separate. Oracle and repeat reviews are outside these 40 questions.

Return prompt: "Double-check my completed pilot context worksheet against the supplied E passages and approved targets. Flag proposed changes before import."
