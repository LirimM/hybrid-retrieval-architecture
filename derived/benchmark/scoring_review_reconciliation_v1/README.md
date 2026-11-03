# Reconciled scoring-unit and calibration review

The supplied CSVs and both narrative summaries were checked against the original
scoring-sheet hash, all 238 proposed fact texts, the frozen question records, the
exact fresh v2 response bundle and all sample bindings. The imported CSV tables
and original file hashes are in `supplied_reviews.json`. Redundant identity/date
columns are not added. Source downloads and archived responses are untouched.

## Decisions applied

- Adopt the reviewed FT-B3-08 F8 split. Final-test fact units are now **239 approved
  units** in 64 questions, with a separate v2 sidecar/ledger. The original v1
  candidate and its 63-accept/one-revise decisions remain historical.
- Clarify dev_kosovo_005 Q1: finality is essential; naming both implementing
  institutions is contextual. Q2 remains a prohibition against inferring later
  implementation. One of the three pending qualification summaries satisfies
  finality; two do not. This resolves their summary status without changing gold.
- Retain all 52 supplied fact labels: **36 correct, 8 missing, 8 contradicted**.
- Retain 11/15 sufficient-context verdicts and attach actual source E labels.
  Correct one reason: the Gjakova introduction already states an Article 46
  holding, although the context still lacks the complete comparison mechanisms.
- Confirm KI278/23 §192's Article 24 non-violation and its supplied-but-uncited E4
  support. Correctness, grounding and citation coverage are scored separately.

## Current exploratory calibration results

| System | Correct / required facts | Macro fact recall (5 questions) | Micro fact recall | Sufficient context | Exact complete evidence |
|---|---:|---:|---:|---:|---:|
| A | 2/13 | 8% | 15.4% | N/A | N/A |
| B | 10/13 | 60% | 76.9% | 3/5 | 1/5 |
| C | 11/13 | 70% | 84.6% | 3/5 | 2/5 |
| D | 13/13 | 100% | 100% | 5/5 | 3/5 |

These are five selected answerable questions per system, not held-out estimates
or overall answer accuracy. A and B fail the one negative; C and D correctly
scope their abstention. Report those negatives separately. D's complete fact
recall does not excuse its added claims or missing qualifications.

`calibration_metrics.json` contains full fact denominators and preserved/reconciled
summary decisions. Summary pass/fail judgments are not substituted for missing
claim counts. The exact primary evidence endpoint and all generated text remain
unchanged; the held-out primary comparison is still not run.

## Native evaluator validation and remaining annotation fields

All **15 context reviews** are complete in `context_labels.json`. **Seven answer
reviews** have complete native claim/citation inventories. The remaining 17
retain reviewed facts, qualification decisions where available and source summary
notes, while their detailed claim inventories remain pending.

`native_evaluator/` contains actual evaluator output with scored/population
denominators. The selected seven complete answers validate arithmetic and schema;
do not rank systems from that selected subset. Full 20-answer fact recall comes
from the 52 provided fact labels, as shown above. Factual precision, Fact F1 and
citation rates for the entire batch remain unavailable until the remaining claim
inventories are completed. nDCG also needs the separate pooled relevance grades.

For the detailed KI278/23 example, the evaluator gives fact recall 1, factual
precision 1, context faithfulness 1, citation coverage 0.75 and strict success 0.
The last result follows from the missing finality qualification. This is the
intended separation between fact coverage, qualifications and citations.

Editable native working copies are under:

`derived/artifacts/candidate/experiments/fresh_calibration_v2/reconciled_review_v1/`

The same current answer and context annotations are preserved here as JSON.
Use the working copy for further edits. Reapplying the importer refuses to
overwrite different partial or completed judgments.

## Next instruction

> Complete the remaining 17 claim inventories using `claim_completion_draft.json`
> and the existing calibration v2 answer/context packets. Keep the imported fact
> labels and accepted question/reference records. Split each material proposition
> from the actual answer and provide its exact quotation, source-correctness label,
> source interval, supplied E support, and emitted citation association. Check
> incidental dates and claims accompanying abstention too. Use the seven completed
> examples as the format. Return only unresolved substantive judgments for author
> review. Keep unprovided labels pending; do not generate final-test answers.

This completes annotation detail absent from the summary CSVs; no repeat question
or blanket PDF review is requested. The control adapters and controlled performance
measurements remain implementation work that can proceed alongside this task.

## Reproduce

```powershell
.\derived\.venv\Scripts\python.exe derived/reconcile_benchmark_review.py check
```

35 software tests passed, including eight review-import tests for exact IDs,
stale hashes, duplicate/inconsistent decisions, lossless unit revision, missing
metric handling and source/citation/qualification separation.
