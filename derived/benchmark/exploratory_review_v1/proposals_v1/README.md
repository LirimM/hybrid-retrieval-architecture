# Remaining 40 questions — reviewed proposals

All 40 saved pilot/development questions have proposed source, answer and citation judgments. No new answers were generated. These are agent proposals awaiting author adjudication; no human label or final-test result has been replaced.

| Population | Questions | Answerable / negative | Contexts | Answers | Pooled passages |
|---|---:|---:|---:|---:|---:|
| Pilot | 20 | 16 / 4 | 48 | 80 | 299 |
| Development | 20 | 16 / 4 | 48 | 80 | 269 |
| Total | 40 | 32 / 8 | 96 | 160 | 568 |

Start with [approval_points.md](approval_points.md). It isolates ten interpretation points rather than asking for another complete labeling pass. All six proposed worksheets are filled. If you disagree, identify the approval-point ID and response alias; the proposals can be corrected before import.

| Split | Contexts first | Answers and citations | Pooled relevance |
|---|---|---|---|
| Pilot | [48 contexts](pilot/01_contexts_proposed.md) | [80 answers](pilot/02_answers_proposed.md) | [299 passages](pilot/03_relevance_proposed.md) |
| Development | [48 contexts](development/01_contexts_proposed.md) | [80 answers](development/02_answers_proposed.md) | [269 passages](development/03_relevance_proposed.md) |

The original reading files remain in `../batch_01_pilot/` and `../batch_02_development/`. Each worksheet identifies its question, phase-specific aliases and source references. An answer alias and a context alias with the same suffix need not identify the same system. Original unblinded answers remain in `../../final_experiment_v1/main_answers.md`.

The source pass preceded the answer pass. Judgments distinguish source correctness, supplied-context grounding, emitted-citation support and corpus-relative abstention. See [review_method.md](review_method.md) for the scope and limitations; [validation.json](validation.json) records structural/source-identity checks.

The official working labels remain pending. After author approval, import the six proposed worksheets with `derived/import_exploratory_review.py`, then run `derived/summarize_benchmark_120.py`. Its readiness guard still blocks certified supplementary results before adjudication. The held-out 80-question results remain primary; the 40-question and combined 120-question reports are supplementary/descriptive. Repeats and oracle responses are outside this review.

Next-step prompt:

> I approve the pilot/development review proposals, including the judgments in approval_points.md. Import all six proposed worksheets, preserve the final-test labels and frozen responses, and generate the split-specific and supplementary 120-question results using the existing evaluator.
