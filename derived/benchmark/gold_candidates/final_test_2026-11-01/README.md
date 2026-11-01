# Final-test evidence preparation archive

All 80 final-test records are now author accepted and frozen in
[final_test_gold.json](../../final_test_gold.json), with an
[accepted decision ledger](../../final_test_gold_author_decisions.csv),
[freeze manifest](../../final_test_gold_freeze.json), and
[current status report](../../final_test_gold_status.md).

This folder preserves the earlier preparation stages. Its pending/proposed
fields describe those stages; use the accepted ledger above for current status.
Verify the accepted snapshot with
`derived/.venv/Scripts/python.exe derived/freeze_final_test_gold.py check`.

## Historical preparation notes

**Follow-up review:** The supplied 80-row source review recommends 79 accepts
and one revision. The revision for FT-B2-16 asked for Italy's indexed-text
offset; the repository check already supplies it, so that technical condition
is resolved. See the [reanalysis](final_test_all80_followup_reanalysis.md) and
[per-question reconciliation](final_test_all80_followup_reconciliation.csv).
All 80 thesis-author gold decisions remain pending. The 16 negative conclusions
remain limited to the frozen corpus.

**Repository-side update:** Both supplied preparation ZIPs are archived under
`../../review_inputs/final_test_gold_prepared_2026-11-01/`. The combined
[repository-checked JSON](final_test_all80_repository_checked.json),
[80-row approval CSV](final_test_all80_repository_review.csv),
[span check CSV](final_test_all80_span_checks.csv), and
[check report](final_test_all80_repository_check.md) cover all 80 questions.
The validator checked 155 answerable evidence spans and 27 negative provenance
spans against the frozen adjusted texts and full extracted PDF page text. Six
spans needed substantive reanchoring, including two Italy Article 24 spans;
eight page lists were corrected. The local ZIP copies have neutral field names;
their question, evidence, and decision values and the accepted question
register are unchanged. **All 80 gold approval decisions remain
pending.** Run `derived/.venv/Scripts/python.exe
derived/validate_final_test_prepared_gold.py --check` to reproduce this output.
The original package description below is retained for provenance; its
missing-Italy-text limitation is resolved in the repository-checked artifact.

This folder holds the supplied evidence preparation package. The 80 question texts and the candidate-register and corpus
fingerprints match the repository. The 64 answerable records contain proposed
source-page sets; the 16 negatives contain corpus-search records and provenance
anchors. All 80 `complete_evidence_offsets` fields are null, and all 80 focused
review decisions remain pending. The source PDF file hashes for all 165 proposed
passages match 54 repository PDFs. The package's page-text hashes have not
been independently reproduced. These checks do not establish that a page
contains every required fact or that a negative is unanswerable.

Use `final_test_gold_focused_review_sheet.md` for navigation and
`final_test_gold_focus_review.csv` for decisions. The `review_notes` column is
free-form. Exact adjusted-text
`[start,end)` spans, complete AND/OR evidence sets, fact coverage, alternative
sets, and negative corpus searches must be adjudicated before freezing gold.
Do not feed these files into Chroma or graph construction.

Recheck the import with:

`derived/.venv/Scripts/python.exe derived/import_benchmark_review_package.py <path-to-original-zip> --check`
