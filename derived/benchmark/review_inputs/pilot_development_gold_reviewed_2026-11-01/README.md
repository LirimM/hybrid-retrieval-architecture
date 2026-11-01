# Supplied pilot/development gold review

The supplied review records 38 accepts, two revisions, eight corpus-relative
negative acceptances, and approval of the existing scoring rubric. The original
five file checksums and normalized stored-file checksums are in
`import_manifest.json`; redundant attribution/date fields are omitted locally.

The review's technical span adjustments contain 87 exact answerable ranges.
Each is a subset of an already PDF-verified source interval, with local quote
and PDF/text hashes checked again. The two substantive revisions are applied
in the [reviewed gold layer](../../gold_candidates/pilot_development_reviewed_2026-11-01/README.md).
They remain awaiting confirmation because their supplied decisions are revise.

Reproduce with:

`derived/.venv/Scripts/python.exe derived/apply_pilot_development_gold_review.py --check`
