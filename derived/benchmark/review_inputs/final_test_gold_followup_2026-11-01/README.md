# Supplied final-test evidence review inputs

The four CSVs here are the supplied 80-question decision and audit records.
The detailed decision sheet omits redundant identity and date columns and uses
`source_review_basis` for its evidence-basis field. The original file hashes,
including the accompanying narrative summary, are in `input_manifest.json`.
The narrative summary was superseded by the repository-side
[reanalysis](../../gold_candidates/final_test_2026-11-01/final_test_all80_followup_reanalysis.md)
because it treated the Italy adjusted text as unavailable.

These are source-review proposals. They do not overwrite the pending thesis-
author gold decisions. Reproduce the reconciliation with
`derived/.venv/Scripts/python.exe derived/reconcile_final_test_gold_followup.py --check`.
