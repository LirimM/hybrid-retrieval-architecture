# Historical pilot/development gold review

All 40 records are now accepted and frozen in [current gold](../../pilot_development_gold.json),
with the [final ledger](../../pilot_development_gold_final_author_decisions.csv),
[status report](../../pilot_development_gold_status.md), and
[120-question inventory](../../benchmark_gold_120_manifest.json).
No further confirmation is needed here. The pending fields in this folder
describe the earlier 38-accept/two-revise stage.

The [historical gold-decision ledger](../../pilot_development_gold_author_decisions.csv)
retains the 38 accepts and the two original revise decisions. The
[reviewed reference JSON](pilot_development_gold_reviewed_40.json) contains the
amended facts/question, accepted qualification guards, and exact page-bounded
evidence. See [the status report](review_status.md),
[span checks](span_review_checks.csv), and [approved rubric](scoring_rubric.md).

The eight negative judgments are accepted only as corpus-relative conclusions.
All 32 E1 sets fit eight spans and 3,000 packing-estimate tokens. The previous
preparation folder is a historical pending snapshot. The legacy question
drafts are preserved; the revised gold layer supplies the proposed wording
in that intermediate review stage. Use the current frozen gold JSON as the
evaluation input.

The 80 final-test gold records remain frozen with their original hash.
The complete pilot/development gold freeze includes the final confirmation of
both amended records. Verify it and both source chains with
`derived/.venv/Scripts/python.exe derived/freeze_pilot_development_gold.py check`.
