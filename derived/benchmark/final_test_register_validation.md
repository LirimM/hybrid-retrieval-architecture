# Final-test candidate register validation

Generated from archived review inputs. Candidate fingerprint: `ff193adb61c9e3ee0467d2c2ba51d2cbff99f293e6aecae8e279e12daa9c1526`. No A–D outputs were used.

## Mechanical checks passed

- 80 unique final-test slots and 80 unique candidate IDs; all slots have nonempty question text.
- Composition: 52 Kosovo answerable, 12 constitution answerable, 12 Kosovo negatives, four constitution negatives.
- Kosovo answerable categories: 13 each of direct factual, linked case/provision, cross-case, and attribution/outcome. Query styles: 26 fact-described and 26 explicit-case-ID.
- All referenced PDFs and adjusted texts match the frozen SHA-256 manifest. The 80 candidates cite 54 distinct source documents.
- All cited PDF page numbers fall within the corresponding indexed page ranges; 164 exact adjusted-text **page** ranges are recorded for navigation. These whole-page ranges are not gold evidence spans.
- All 16 negatives have a recorded corpus-search summary. No negative-only corpus-scope prefix or `if any` phrase appears in question text; no fact-described prompt contains a KI case number.
- No duplicate question strings or frozen complete-evidence sets; all 80 author decisions remain pending.

## Review status, not gold approval

- `provisional_accept`: 25
- `retain_for_author_review`: 14
- `revise_proposed`: 38
- `revised_pending_author`: 2
- `source_supported_pending_author`: 1

## Targeted author checks

1. Review the revised XC-06 fact-described stem: the supplied adjudication used KI IDs, while the predeclared 26/26 query-style balance requires a case description. Its required facts and PDF passages were preserved.
2. Review XC-08 against FT-B2-01: the same KI124/24 Supreme Court conflict-resolution fact appears in both. Keep the dependency visible or replace/reallocate the slot before freeze.
3. Review NEG-K04 against KI266/24 p.5 §23: €1,932.84 is an arbitration-cost award, not proof of payment after the constitutional judgment. Review NEG-C02 against Austria p.5 Article 8(3); its old Article 7(1) statistic was replaced.
   The 13 negative stems formerly using `if any` were presentation-normalized; confirm that none now implies a later event was established. The common A–D instruction permits abstention for every question.
4. Resolve all source-review `revise` proposals and author decisions. Check completeness of required facts, qualifications, and possible alternative cases against the original PDFs, not just the page-number validation here.
5. Select the minimal supporting paragraphs, generate exact adjusted-text `[start,end)` spans and complete AND/OR evidence sets, verify they fit the eight-span/3,000-token budget, and only then freeze gold. The current page ranges are navigation coordinates, not evidence sets.
6. Complete the separate author decisions for the 40 pilot/development drafts, including their eight negative drafts and the KI185/21 licence-date inconsistency.

The 80 final-test candidates are ready for source-based author adjudication. They are not ready for the common A–D benchmark run.
