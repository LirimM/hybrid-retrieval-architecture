# Corpus selection rubric (before final-test questions)

This rubric governs inclusion; pilot retrieval performance must not affect selection.

## Scope decision, 19 October 2026

The user selected a coverage-first corpus: include every distinct, usable judgment and constitution snapshot already in the local source archive. Do not exclude a case because its issue repeats another case or it has weak citation connectivity. The exact duplicate KI185/23 PDF is represented once through the joined KI184/23–KI185/23 judgment. Replace the defective Italy PDF with the sourced Italy XML/text copy under `adjusted_sources/`. This yields 46 judgment texts and 20 constitution texts for the candidate index. Inclusion does not assert that legal metadata or extracted passages have completed final review.

## Judgment review

Record for each candidate: source URL and file hash; case identifiers; decision and publication dates separately; translation status; text and page quality; constitutional rights and exact articles discussed; issues in the court's wording; applicant allegations versus court assessment; operative findings and remedies; citations to other cases; and whether it adds a distinct issue, procedure, finding, or remedy. Record inclusion, exclusion, or unresolved status with a reason. Deduplicate joined proceedings by source hash and retain all case identifiers in one record.

Include every distinct judgment with a complete, attributable text. Do not require distinct legal-content coverage, citation connectivity, or a favourable retrieval result. Record repetitive issues and genuinely disconnected cases rather than removing them.

## Constitution review

Record source, language, revision year, known subsequent amendments, PDF generation date, and the actual legal effective date separately. Include every usable local snapshot, using the Italy replacement for the defective PDF. A generated PDF date is not a legal version date. Do not claim the corpus represents current law unless verified against official sources.

## Freeze gate

The final corpus manifest requires resolved identities, inclusion decisions and reasons, source/version metadata, a quality review of indexed text, and a stable hash. Graph annotations and benchmark questions follow this freeze. The automated inventory in `audit/` is a screening aid, not source verification or legal review.
