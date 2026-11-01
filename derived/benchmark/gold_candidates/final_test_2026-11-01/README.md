# Final-test evidence leads — not gold

This folder holds the 1 November 2026 package supplied by the thesis author from
a prior GPT-6 review. The 80 question texts and the candidate-register and corpus
fingerprints match the repository. The 64 answerable records contain proposed
source-page sets; the 16 negatives contain corpus-search records and provenance
anchors. All 80 `complete_evidence_offsets` fields are null, and all 80 focused
review decisions remain pending. The source PDF file hashes for all 165 proposed
passages match 54 repository PDFs. The package's page-text hashes have not
been independently reproduced. These checks do not establish that a page
contains every required fact or that a negative is unanswerable.

Use `final_test_gold_focused_review_sheet.md` for navigation and
`final_test_gold_focus_review.csv` for decisions. The `review_notes` column is
free-form; no reviewer identity or review date is required. Exact adjusted-text
`[start,end)` spans, complete AND/OR evidence sets, fact coverage, alternative
sets, and negative corpus searches must be adjudicated before freezing gold.
Do not feed these files into Chroma or graph construction.

Recheck the import with:

`derived/.venv/Scripts/python.exe derived/import_benchmark_review_package.py <path-to-original-zip> --check`
