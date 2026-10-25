# Final corpus review workspace

`candidates.json` is the durable decision file. `audit/candidate_register.csv` and `triage.csv` are generated screening aids. Never promote their article lists, date mentions, or operative excerpts to verified facts without checking the full source and its publication record. Every file in `resources/` remains unchanged.

Current scope: 67 source PDF records. The user selected all 66 distinct usable texts; the byte-identical KI185/23 copy remains excluded. On 25 October the author replaced the defective nine-page Italy PDF with a complete 51-page Italian Constitutional Court PDF. The provisional Italy XML candidate was retired. Text extraction and provenance are now recorded for all 66, while date/version and legal-content checks remain incomplete, so the **final** manifest remains unfrozen.

The thesis author's [25 October 2026 intake attestation](author_corpus_attestation_2026-10-25.md) confirms the collection-download sites and downloaded PDFs' filename identities and adopts a conservative policy of treating all indexed English texts as unofficial working translations. These author checks are recorded in `candidates.json` with a distinct provenance method from the four independent Court byte matches. Individual download URLs are optional corroboration under the corpus policy; legal-version dates and court findings remain separate.

The subsequent [PDF/TXT fidelity review](text_fidelity_review_2026-10-25.md) records the author's two original CSV audits, a supplemental KI105/24 audit, their artifact exceptions, six derived-text fragment corrections, and 80 Austria footer corrections. The new [Italy source replacement](italy_source_replacement_2026-10-25.md) has a separate official-court PDF extraction check. The original CSV's Italy failure is historical and does not describe the current Italy source.

For a **corpus-only** pass, use `author_metadata_queue.csv` to find missing fields, open the original PDF alongside its `adjusted_sources/candidate_text/` copy, and record the result in `candidates.json` or send observations for entry. The queue's question-use priority has no bearing on source validity. Check (1) judgment decision versus publication date, or constitution revision coverage; (2) whether applicant allegations are distinguished from Court findings; (3) each judgment's court-attributed article, issue, outcome, and remedy with PDF page and exact quote, or a constitution's article text and revision scope. Note unresolved source conflicts without editing the originals. Questions and their answers are reviewed later.

`date_review_queue.csv` separates 46 cover-date mentions from operative decision-date leads. Forty-five operative leads were found automatically. KI121/24 has no date in its operative clause; its printed 10 July 2025 judgment date was checked against the PDF cover and the Official Gazette's separate 14 July publication date. No other cover date is promoted solely by matching the first page. `prepare_date_review_queue.py --check` reproduces the queue.

Four judgments (KI105/24, KI11/24, KI108/22, KI121/22) have exact SHA-256 matches to PDFs fetched from the [Constitutional Court site](https://gjk-ks.org/). Their URLs, first-page identifiers, and explicit unofficial-translation notices are recorded in `official_pdf_matches.json` and in the corresponding candidate fields. This establishes document identity, not a final inclusion decision or verified legal findings.

Four pilot judgments (KI02/23, KI04/24, KI108/22, KI11/24) now have decision dates checked against the operative clause and separate publication dates checked against Official Gazette act records. `publication_checks.json` records the evidence. The Gazette record does not establish that an English local PDF is byte-identical to the court download; KI02/23 and KI04/24 still need that source check.

## Commands from the repository root

```powershell
derived/.venv/Scripts/python.exe derived/review_workflow.py status
derived/.venv/Scripts/python.exe derived/verify_official_sources.py --download --apply
derived/.venv/Scripts/python.exe derived/verify_publications.py --download --apply
derived/.venv/Scripts/python.exe derived/make_review_packets.py
derived/.venv/Scripts/python.exe derived/verify_review_workflow.py
derived/.venv/Scripts/python.exe derived/review_workflow.py freeze
```

`init` created `candidates.json` once and refuses to overwrite it. `status` reports the first blockers. `freeze` writes `final_corpus_manifest.json` only after the gate passes. It refuses to overwrite a different frozen manifest. The current freeze is expected to fail on unreviewed metadata and findings. The full candidate vector index is built separately and can be used now.

`verify_official_sources.py` reads the curated URLs in `official_pdf_urls.json`, downloads court PDFs into ignored `derived/artifacts/source_checks/`, verifies exact bytes and first-page case IDs, then records a durable match report. If the PDFs are already cached, omit `--download`. `--apply` updates only source identity, case-ID, and translation-notice fields; all selection, dates, quality, and legal-content fields still require review. Extend the URL list only after locating the actual official English PDF for another candidate.

`verify_publications.py` checks the curated Official Gazette URLs, act numbers, publication dates, and local operative decision dates. It also uses the ignored cache. `--apply` records the checked dates and Gazette URL without changing selection or legal findings. Extend its curated list only after the Gazette act has been matched to the correct case and document title.

`audit_candidate_spans.py` generates `numbering_audit.json` and `numbering_queue.csv` from the current candidate index. The queue lists every nonconsecutive numbered-line transition with original page and text excerpts; run `--check` to confirm it still matches the source and index hashes. The visual sample in [numbering_example.md](numbering_example.md) shows why candidate `numbered_N` labels are structural leads, not Court attribution. Review these leads against the original pages before recording scoped findings or promoting spans to gold evidence.

`audit_graph_leads.py` generates `section_leads.csv`, `case_mention_leads.csv`, and `graph_leads_summary.json` from source-hash-checked candidate texts and SQLite offsets. The section names are location hints only. Case mentions are limited to judgments included in this corpus, with original page, character offset, and supporting chunk; they are **not** reviewed citation edges. Run `audit_graph_leads.py --check` after any candidate rebuild. The KI106/25 cover identifies only KI106/25; an unrelated KI55/21 mention in first-two-page screening was removed from both the durable review and candidate metadata. The final freeze gate now rejects extra case IDs. See [Italy_2020_snapshot_check.md](Italy_2020_snapshot_check.md) for the partial Italy version check.

`case_mention_review.json` records a **provisional assistant visual check** of all 28 in-corpus mentions on 19 original PDF pages. Twenty-five occurrences in Court reasoning form 13 directed citation pairs; three applicant-attributed mentions are recorded but excluded from that relation. `build_candidate_citations.py` requires a one-to-one match with the current lead queue, verifies original and adjusted source hashes, PDF page, exact mention offset, target case identity, supporting chunk, and SHACL shape, then writes RDF, GraphML, CSV, and a fingerprinted index under ignored `artifacts/candidate/provisional_citations/`. The verifier rejects a tampered review. Candidate system D remains disabled: the thesis author must confirm citations and source versions before final graph admission. One citation quality flag remains: KI185/21 p.54 names KI113/21's applicant differently from the target PDF cover; the case-number link is provisional pending reconciliation.

`candidate_semantic_seed.json` relocates the eight already source-checked **pilot** assessments to unique support chunks in the full candidate index. `transfer_pilot_semantics.py --check` rechecks both source hashes, the frozen pilot hashes, original PDF page anchors, and candidate offsets. This is a development seed, not semantic coverage of the 46-judgment cohort.

`build_candidate_graph.py` combines that seed, 55 additional assistant-checked development assessments, and the provisional citation layer in an isolated development graph. Its generated `artifacts/candidate/development_graph/semantic_coverage.csv` lists each of the 46 judgments, semantic assessment count, citation occurrence counts, and explicit review status. All 46 judgments have at least one scoped provisional finding. The combined RDF and GraphML are fingerprinted and SHACL checked, but remain outside candidate system D and the final graph. Coverage does not imply exhaustive issue annotation or thesis-author approval.

[graph_connection_examples.md](graph_connection_examples.md) lists 20 concrete connections with the finding IDs and citation references needed to trace each one back to the provisional review records.

`prepare_semantic_review.py` creates a source-hash-checked packet for every judgment under ignored `artifacts/candidate/semantic_review_packets/`; none remains without a development finding. The tracked `candidate_semantic_annotations.json` contains 55 provisional assistant visual checks from 40 cases. Add or revise findings only after following [semantic_review_method.md](semantic_review_method.md); see the numbered round notes through [semantic_round10_review.md](semantic_round10_review.md). `validate_candidate_semantics.py` checks the source and quote location before `build_candidate_graph.py` admits a new development assertion; automated validation cannot certify legal interpretation. [author_review_handoff.md](author_review_handoff.md) and generated `author_metadata_queue.csv` specify the pending author pass.

## Completing one candidate

The inclusion decisions are recorded under the user's coverage-first policy. The sole current exclusion is the byte-identical KI185/23 copy. The old defective Italy PDF was replaced by the author. To complete an included candidate's final review:

- Confirm or correct the recorded provenance method. The author's collection-download and filename attestation is sufficient for the original PDFs; exact file URLs and byte matches can strengthen that evidence but are not mandatory. The Italy replacement has its own direct PDF URL and visible title match.
- Record the judgment's operative decision date separately from its publication date. An unavailable publication or constitution effective date needs a documented search/unknown reason. The first-page date mention in `screening` may refer to a challenged decision.
- Verify translation status, source-page samples, and judgment attribution boundaries. For each judgment finding, record a scoped `article`, `issue`, `outcome`, `attribution` (`court_finding`), `page`, and exact `quote`. The validator checks that the quote occurs on that PDF page after whitespace normalization and that the page was quality sampled. Do not turn an applicant allegation into a court finding.
- Describe legal-content overlap and findings without using pilot retrieval performance to remove a source. Preserve both `KI184/23` and `KI185/23` identifiers on the retained joined judgment.

The validator checks structure, hashes, coverage, duplicate handling, and evidence fields. A checked flag records a source-review assertion; software cannot prove that the legal interpretation is correct. Reviewers should inspect the cited original pages and official records before marking it checked.
