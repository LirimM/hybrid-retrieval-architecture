# Reanalysis of the supplied final-test evidence review

The supplied review records **79 accept and one revise** across the 80 accepted final-test questions. It is a source-review proposal, not thesis-author gold approval. The accepted question wording and frozen corpus are unchanged.

## Repository reconciliation

- **FT-B2-16:** The sole revision asks for an Italy Article 24 indexed-text offset. The repository already has `constitution_italy.txt` and the canonical 51-page PDF. The complete Italy Article 24 span is `[9151,9539)` on PDF p.10, with raw file and quote hashes checked; the Germany Article 19(4) span is also checked. This removes the stated technical reason for revision. The legal content still awaits thesis-author approval.
- **FT-B1-20:** The supplied review also describes Italy as PDF-only. Its negative provenance span is now anchored to the same canonical indexed text. This remains a corpus-relative negative; no claim is made about an external Italian legal-aid threshold.
- The supplied page shingle audit covers 154 text-backed answerable spans and omits the Italy span. Seven page-list labels differ from the repository-normalized spans; use the checked page lists. The repository validator's stronger full-span PDF extraction check covers all 155 answerable spans and 27 negative provenance spans. The eight low-overlap shingle rows are therefore not treated as failed source matches.
- The 16 supplied negative audits include 78 search expressions. Their reported hit-file sets reproduce on all 66 canonical adjusted texts. This lexical result cannot prove semantic absence; the proposed negative answers remain limited to the frozen corpus.
- All 76 complete answerable evidence sets fit the project's `pipeline.TOKEN` packing estimate: at most 5 spans and 1619 tokens, below the eight-span/3,000-token limit. This is the project's packing estimate, not the model's internal tokenizer count.

## Status and next gate

The 79 supplied accepts are retained as review proposals. FT-B2-16's stated technical issue is resolved, making all 80 records ready for thesis-author adjudication. The active gold-decision fields remain pending; no gold set is frozen or used to tune A–D. Review answer coverage, qualifications, alternative sets, and the 16 corpus-relative negative conclusions against the cited PDFs before recording author decisions. Once approved, build a separate hashed gold freeze and then run the common 120-question A–D evaluation.
