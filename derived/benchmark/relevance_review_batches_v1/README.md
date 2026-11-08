# Final-test pooled-relevance review

Final-test main answer and citation adjudication is complete: **320/320 responses**.
Context adjudication is complete: **192/192 retrieval contexts**. This review adds
question–passage relevance judgments for ranking quality, using the existing
pooled nDCG@10 definition. It does not regrade the answers or the complete contexts.

There are **1,037 passages for 64 answerable questions**, divided into four packs.
Each pack has 13 Kosovo questions and three constitution questions. The 16
corpus-relative negatives have no native ranking pool. Pilot/development, repeats
and controls remain separate from this final-test main-run review.

## Start here

Batch 01 has been submitted and checked. The [reconciliation approval sheet](batch_01/reconciliation_notes.md)
retains 251 grades and proposes three changes from 2 to 1. The [proposed worksheet](batch_01/worksheet_proposed.md)
is ready for approval; no native grades have been imported. After Batch 01 is closed, continue with Batch 02.

1. Read [review_guide.md](review_guide.md).
2. Open [Batch 01 handoff](batch_01/handoff.md).
3. Fill [Batch 01 worksheet](batch_01/worksheet.md) using its four reading parts.

Give each P passage **one grade and a short reason**:

| Grade | Meaning |
|---|---|
| 2 | Directly establishes at least one requested fact for the correct case/country, actor and stage. |
| 1 | Useful partial support or background, with the missing link explained. |
| 0 | Does not help answer this question. |

For a multi-fact or comparative question, 2 does not require the whole answer.
Grade each passage alone. Do not combine passages or judge the model's answer.
Uncertainty stays pending with a note; pending is never silently converted to 0.

## Complete workload

| Batch | Questions | Passages | Instructions | Worksheet |
|---|---:|---:|---|---|
| 01 | 16 | 254 | [Open](batch_01/handoff.md) | [Label](batch_01/worksheet.md) |
| 02 | 16 | 261 | [Open](batch_02/handoff.md) | [Label](batch_02/worksheet.md) |
| 03 | 16 | 264 | [Open](batch_03/handoff.md) | [Label](batch_03/worksheet.md) |
| 04 | 16 | 258 | [Open](batch_04/handoff.md) | [Label](batch_04/worksheet.md) |
| Total | 64 | 1,037 | | |

All four packs are prepared, so they can be reviewed consecutively without another
preparation step. Return completed worksheets for reconciliation and approval.
The original templates and native relevance labels remain ungraded. The batch
manifests and [workload.json](workload.json) record technical identities and need
no manual editing. No reviewer-name or review-date fields are requested.

## What this measures

The same question-specific pool is the deduplicated union of the retrieval
systems' reranked top-ten candidates. System origin, retrieval scores, original
rank and generated answers are hidden. Passage order is a deterministic shuffle
independent of outcomes. The saved passage ID, source text, offsets, hash and PDF
page remain bound to the locked run and frozen corpus.

Once every passage in a question's pool is adjudicated, the existing evaluator
can compute nDCG@10 using gains 0, 1 and 3 and logarithmic rank discount. An
incomplete pool stays unscored; an all-zero pool has no ideal gain and is N/A.
This is ranking quality within the observed shared pool, not exhaustive corpus
relevance or generated-answer accuracy. The primary 52-question D-minus-C
AllEvidence@3000 endpoint and all aggregation definitions remain unchanged.

## Reproduce and validate

Run from the repository root:

```powershell
& derived/.venv/Scripts/python.exe derived/prepare_relevance_review_batch.py --batch all
& derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_relevance_review.py -v
```

The preparation command preserves existing files and rejects differing contents.
It verifies the raw main archive, gold/scoring identities, exact per-question
top-ten union, all 1,037 source intervals/hashes and question partition. It writes
review packages only, without changing native labels or invoking generation.

For a completed worksheet, validation is a dry run by default:

```powershell
& derived/.venv/Scripts/python.exe derived/import_relevance_review_batch.py --batch 01 --worksheet "path/to/completed_worksheet.md"
```

Import uses the same command with `--apply` only after explicit judgment approval.
The importer requires every batch row with a 0/1/2 grade and reason, verifies all
bindings and question memberships, preserves other pools, refuses changed prior
adjudications, and records an import receipt. It does not infer relevance from
gold overlap, similarity scores, previously reviewed answers or an LLM.

Next prompt: “Double-check my completed pooled-relevance Batch 01 worksheet and flag any changes for approval.”
