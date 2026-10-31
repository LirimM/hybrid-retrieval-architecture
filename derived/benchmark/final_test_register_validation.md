# Final-test candidate register validation

Generated from archived review inputs. Candidate fingerprint: `bc334d76266c0d6d0ced80d941b9889e2ccb730ed3cb3265d48ccb5df32788a1`. No A–D outputs were used.

## Mechanical checks passed

- 80 unique final-test slots and 80 unique candidate IDs; all slots have nonempty question text.
- Composition: 52 Kosovo answerable, 12 constitution answerable, 12 Kosovo negatives, four constitution negatives.
- Kosovo answerable categories: 13 each of direct factual, linked case/provision, cross-case, and attribution/outcome. Query styles: 26 fact-described and 26 explicit-case-ID.
- All referenced PDFs and adjusted texts match the frozen SHA-256 manifest. The 80 candidates cite 54 distinct source documents.
- All cited PDF page numbers fall within the corresponding indexed page ranges; 165 exact adjusted-text **page** ranges are recorded for navigation. These whole-page ranges are not gold evidence spans.
- All 16 negatives have a recorded corpus-search summary. No negative-only corpus-scope prefix or `if any` phrase appears in question text; no fact-described prompt contains a KI case number.
- No duplicate question strings or frozen complete-evidence sets; author ledger: 68 accept, 12 revise, 0 pending.

## Review status, not gold approval

- `provisional_accept`: 31
- `retain_for_author_review`: 11
- `revise_proposed`: 35
- `revised_pending_author`: 2
- `source_supported_pending_author`: 1

## Targeted author checks

1. Review the revised XC-06 fact-described stem: the supplied adjudication used KI IDs, while the predeclared 26/26 query-style balance requires a case description. Its required facts and PDF passages were preserved.
2. Review XC-08 against FT-B2-01: the same KI124/24 Supreme Court conflict-resolution fact appears in both. Keep the dependency visible or replace/reallocate the slot before freeze.
3. Review NEG-K04 against KI266/24 p.5 §23: €1,932.84 is an arbitration-cost award, not proof of payment after the constitutional judgment. Review NEG-C02 against Austria p.5 Article 8(3); its old Article 7(1) statistic was replaced.
   The author's non-presupposing negative revisions were adapted to avoid a repeated `record establishes` opener. The word `record` occurs in 0/16 negative stems and 0/64 answerable stems. The yes/no-and-detail format may still be an answerability cue; assess it before gold freeze and report negative results by subtype. The common A–D presupposition instruction applies to all questions.
   Eleven of twelve Kosovo negatives concern later events or postjudgment determinations. Preserve this subtype concentration in reporting and consider source-near alternatives before freeze if one becomes available without changing the quota.
4. Fifteen author-directed revisions were applied with a controlled ledger-fingerprint migration. Twelve Kosovo negative stems were adapted to remove a repeated wording cue and remain `revise` pending author wording approval. Check completeness of required facts, qualifications, and possible alternative cases against the original PDFs, not just the page-number validation here.
5. Select the minimal supporting paragraphs, generate exact adjusted-text `[start,end)` spans and complete AND/OR evidence sets, verify they fit the eight-span/3,000-token budget, and only then freeze gold. The current page ranges are navigation coordinates, not evidence sets.
6. Complete the separate author decisions for the 40 pilot/development drafts, including their eight negative drafts and the KI185/21 licence-date inconsistency.

The 80 final-test candidates have author decisions; twelve wording revisions remain open. They are not ready for the common A–D benchmark run until gold evidence is annotated and frozen.
