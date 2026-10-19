# Plan progress — 20 October 2026

Bars mark completed implementation gates, not a thesis-completion estimate. The full candidate index is available for development; final corpus review and evaluation remain separate.

| Gate | Progress | Evidence |
|---|---|---|
| Pilot source inventory and freeze | `██████████` 100% | 67 PDFs screened; eight source hashes and review notes frozen for development only |
| Pilot vector and hybrid retrieval | `██████████` 100% | Chroma, exact vectors, BM25, three local processes; rebuilt after extraction repair |
| Pilot semantic graph | `██████████` 100% | Eight scoped assessments, 40 source-checked assertions, SHACL and offset checks |
| A–D end-to-end wiring | `██████████` 100% | A abstention, B dense abstention, C sourced answer, D distinct findings observed in smoke tests |
| Final source-review workflow | `██████████` 100% | Durable candidate decisions, source-hash checks, duplicate rules, guarded manifest freeze |
| Full candidate vector and hybrid index | `██████████` 100% | 46 distinct judgments, 20 constitutions, 6,450 chunks after extraction repair; Chroma/BM25/exact checks passed |
| Candidate extraction repair | `██████████` 100% | 4,575 original null glyphs fixed; 95 constitution headings split from article chunks; source PDFs unchanged |
| Judgment numbering triage | `██████████` 100% | Candidate labels now say `numbered_N`; 461 source-linked resets/skips queued across 46 judgments; visual sample confirms quoted numbered provisions |
| Full-cohort graph review leads | `██████████` 100% | 267 section leads and 28 in-corpus case mentions with source pages and offsets; section attribution remains unreviewed |
| Provisional citation attribution pass | `██████████` 100% | All 28 in-corpus mentions visually triaged: 25 Court-reasoning occurrences in 13 directed pairs, 3 applicant mentions kept separate; SHACL passed |
| Pilot semantic seed in full candidate index | `██████████` 100% | Eight pilot source-checked assessment anchors relocated to unique full-corpus chunks with hashes and offsets verified |
| Candidate development graph scaffold | `██████████` 100% | 66 document nodes; 8 mapped assessments / 40 semantic assertions; 25 provisional citation occurrences; dual SHACL and tamper checks; D still disabled |
| Full-cohort semantic review packets | `██████████` 100% | 46 reproducible, source-linked packets; 40 explicitly queued for review; excerpts are navigation leads only |
| Manual semantic intake and validation | `██████████` 100% | Empty durable intake; exact PDF page/quote/chunk/hash validation; graph fingerprint includes future approved entries |
| Full-cohort semantic annotation | `██░░░░░░░░` 13% | Pilot findings cover 6 of 46 judgments; 40 explicitly unreviewed in generated coverage ledger |
| Pilot question drafting | `██░░░░░░░░` 20% | Four source-linked Kosovo development drafts of 20 planned pilot questions; no frozen gold |
| Final thesis corpus freeze | `░░░░░░░░░░` 0% | All 66 inclusion decisions recorded; source/legal review incomplete; no final manifest |
| Frozen benchmark and evaluation | `░░░░░░░░░░` 0% | No final-test questions or quality claims yet |

## Completed in this milestone

- [x] Preserved every file in `resources/`; all adjusted sources, code, notes, models, and generated data are under `derived/`.
- [x] Audited 47 judgment and 20 constitution PDFs. Identified the byte-identical KI184/23–KI185/23 pair, visually blank pages, and defective Italy PDF. Saved a separate Italy structured-text candidate with provenance; it is not indexed.
- [x] Published a selection rubric and candidate register. Froze the eight-document **development pilot** with explicit source hashes, review reasons, and unresolved metadata.
- [x] Corrected constitution extraction to use the main text column and carry article identity across pages. Rebuilt the persistent Chroma index and graph against this extraction.
- [x] Built RDF and GraphML from reviewed court findings, with scoped article/issue/outcome relationships and supporting chunks. Verified ten non-citing case pairs connected by a reviewed fair-trial right.
- [x] Installed and pinned the local Qwen3.5 4B generator and Qwen3 0.6B reranker. Exposed `/search`, `/expand`, and A–D `/answer`; logged evidence, model identity, and fingerprints.
- [x] Rechecked Article 40 after narrowing single-article evidence packing: C used both page 13 and 14 spans and returned the specific limitation grounds with citations to both.
- [x] Verified chunk offsets/source hashes, sampled approximate Recall@10 against exact vectors, graph SHACL and support links, and local service health.
- [x] Added `derived/review/candidates.json` for 67 original PDFs and the Italy XML replacement. Two source-defect/duplicate exclusions are recorded. A freeze attempt correctly refused to write a final manifest while source and legal reviews remain incomplete. The validator checks hashes, completeness, scoped findings, and source evidence, and protects an existing frozen manifest from replacement.
- [x] Generated `derived/review/triage.csv` with 47 judgment operative-section leads and clearly unverified date hints; the review workflow tests cover blocked, valid synthetic, and immutable-freeze cases.
- [x] Byte-matched three pilot judgments (KI105/24, KI11/24, KI108/22) against official Constitutional Court PDFs. Recorded the official URLs, exact hashes, case IDs, and unofficial-translation notices in the review workspace. Their legal-content checks remain pending.
- [x] Verified operative decision dates and separate Official Gazette publication dates for four pilot judgments (KI02/23, KI04/24, KI108/22, KI11/24), with repeatable Gazette/operative checks and source URLs.
- [x] Flagged a source-quality inconsistency in KI105/24: its English cover names the Supreme Court, while its own paragraph 2 and operative clause, and the Albanian court PDF cover, identify the Court of Appeals. This remains a review flag, not a silently corrected source.
- [x] Applied the user's coverage-first selection: all 66 distinct usable texts included for the candidate corpus; duplicate KI185/23 and defective Italy PDF excluded, with Italy XML/text replacement included. `resources/` remains unchanged.
- [x] Built a separate full candidate collection from cleaned text under `derived/adjusted_sources/candidate_text/`: 6,450 chunks, 768-dimensional Nomic embeddings, persistent Chroma plus in-memory BM25 and exact vectors. Verified 6,450 offsets and sampled approximate Recall@10 mean/min 1.0 on 20 stored-vector probes. Search smoke checks found KI105/24, Kosovo Article 40 across pages, and Italy Art 3. This is technical integrity, not retrieval accuracy on gold questions.
- [x] Audited the 19 original Constitute PDF body texts: 4,575 null glyphs came from two Lato `/ToUnicode` ligature mappings. Checked both against rendered Albania pages 7 and 8, repaired the mappings in memory, and rebuilt all 66 adjusted texts. Split 95 PART/CHAPTER/TITLE/BOOK headings into separate chunks; automated check found zero headings absorbed by article chunks. The pinned rules, baseline counts, hashes, and reproduction commands are in `derived/extraction_method.md`.
- [x] Corrected candidate judgment unit labels from `paragraph_N` to `numbered_N` without changing text, offsets, chunk IDs, vectors, or corpus hash. Rendered original KI02/23 pages 14 and 18 to confirm that quoted numbered provisions can appear among Court paragraphs. Added a reproducible, source-hash-checked audit and queue of 461 numbering transitions across 46 judgments. These are review leads, not 461 confirmed errors or legal findings.
- [x] Corrected KI106/25 candidate and review case identity: the cover names KI106/25, while the first-two-page screening had also captured cited KI55/21. Added cover-ID and freeze-gate checks so cited cases cannot become a judgment's own ID. Rebuilt the 66-document candidate manifest with unchanged corpus hash, collection, and 6,450 vectors.
- [x] Generated reproducible full-cohort graph review leads: 267 section-heading locations and 28 mentions of included cases across 15 distinct source-target pairs, each with page and offset. Checked the Italy Constitute 2020 snapshot label and three article samples against the displayed English record; the XML byte match, later amendments, and translation status remain open.
- [x] Visually checked the 19 original PDF pages containing the 28 in-corpus case mentions. Recorded 25 Court-reasoning citation occurrences and excluded three applicant-attributed mentions from the `cites` relation. Built a separate provisional citation RDF/GraphML layer with 13 directed pairs, exact offsets and chunk support, source hashes, SHACL validation, and a tampered-review rejection check. This assistant pass is not final thesis-author confirmation and does not enable candidate system D. Flagged the KI113/21 applicant-name inconsistency between the KI185/21 citation and target cover.
- [x] Relocated all eight previously source-checked pilot semantic assessments to unique candidate-index chunks, checking original PDF anchors, unchanged source hashes, and exact candidate offsets. The resulting seed is for development only; it does not claim semantic coverage of the other judgments.
- [x] Built an isolated candidate development graph by combining the verified pilot seed and provisional citation layer. It contains all 66 source-identified documents, 40 pilot semantic assertions and 25 citation occurrences; both SHACL shapes pass. A fingerprinted 46-judgment ledger marks the 40 without semantic assessments as unreviewed. A modified seed finding is rejected. The graph remains outside candidate system D.
- [x] Generated 46 reproducible, source-hash-checked judgment review packets with section excerpts and case-mention leads. The queue identifies 40 judgments still lacking semantic assessments; headings and excerpts remain unverified navigation aids.
- [x] Added an empty durable intake for manually reviewed candidate findings. Its validator requires exact original-PDF page quotation, adjusted-text offsets, supporting chunk, source hashes, scoped article/issue/outcome, and explicit review declaration. The development graph incorporates valid entries into its fingerprint without enabling candidate D; synthetic tamper cases are rejected. No new legal finding was admitted in this round.
- [x] Drafted four Kosovo pilot questions from existing source-checked pilot assessments, with expected facts, qualifications, and exact evidence chunk links. They are development drafts, not frozen gold or the final-test set.

## Open gates before final experiments

- [ ] Complete source/version, translation, extraction-quality, and scoped legal-finding checks for the 66 included texts; document repeated issues rather than excluding them. Then freeze the **final** corpus.
- [ ] Source-check scoped findings for the remaining 40 judgments, review provisional citations, then admit a full-cohort graph and enable system D on the candidate/final profile. The current full candidate API serves vector, BM25, and hybrid retrieval; D remains available only on the eight-document pilot.
- [ ] Thesis author to confirm the provisional citation annotations and reconcile the KI113/21 applicant-name inconsistency; admit only confirmed, attributed citations to the final graph. The section leads help separate allegations, relevant law, merits, and operative text; they do not establish attribution on their own.
- [ ] Manually quality-check article and judgment spans, including continuation and attribution, before using them as gold evidence. Use `derived/review/numbering_queue.csv` to prioritize the 461 judgment numbering transitions; the queue does not resolve their attribution.
- [ ] Complete the remaining 16 pilot questions (including comparative and unanswerable cases), then development questions as evidence review permits. Construct and freeze final-test questions and gold spans only after the corpus and graph annotations are frozen. Use development questions to compare chunking, embeddings, candidate depth, and reranker quality. The reranker overranked generic constitutional passages in one Article 40 probe.
- [ ] Adjudicate answer claims and citations. A generated citation being within supplied evidence does not establish claim support; run logs mark `citation_support_checked=false`.
- [ ] Freeze system settings and run the planned A–D retrieval, answer-quality, latency, and ablation evaluation. The smoke tests establish execution, not accuracy.

## Reproduce

See [derived/README.md](derived/README.md) for setup, build, start/stop, API calls, and verification commands. Generated indexes and run logs are local under ignored `derived/artifacts/`.
