# Final corpus review workspace

`candidates.json` is the durable decision file. `audit/candidate_register.csv` and `triage.csv` are generated screening aids. Never promote their article lists, date mentions, or operative excerpts to verified facts without checking the full source and its publication record. Every file in `resources/` remains unchanged.

Current scope: 68 candidate records: 67 source PDFs plus a separately sourced Italy XML replacement. Two PDF records have supported exclusions (byte-identical KI185/23 copy and defective Italy PDF); 66 selections remain pending. The eight pilot sources are also pending **final** selection.

## Commands from the repository root

```powershell
derived/.venv/Scripts/python.exe derived/review_workflow.py status
derived/.venv/Scripts/python.exe derived/make_review_packets.py
derived/.venv/Scripts/python.exe derived/verify_review_workflow.py
derived/.venv/Scripts/python.exe derived/review_workflow.py freeze
```

`init` created `candidates.json` once and refuses to overwrite it. `status` reports the first blockers. `freeze` writes `final_corpus_manifest.json` only after the gate passes. It refuses to overwrite a different frozen manifest. The current freeze is expected to fail; do not bypass it to build a final index.

## Completing one candidate

Set `review.decision` to `include` or `exclude`, with a selection reason and a specific source for that decision in `decision_evidence`. Exclusions can cite a duplicate hash, source defect, or documented content/quality decision. For an inclusion:

- Verify the source URL and decision-record URL against the local document; set `source.checked` and `source.matched_identifiers` only after the case identifiers/title or constitution version match. Explain the comparison in `source.note`.
- Record the judgment's operative decision date separately from its publication date. An unavailable publication or constitution effective date needs a documented search/unknown reason. The first-page date mention in `screening` may refer to a challenged decision.
- Verify translation status, source-page samples, and judgment attribution boundaries. For each judgment finding, record a scoped `article`, `issue`, `outcome`, `attribution` (`court_finding`), `page`, and exact `quote`. The validator checks that the quote occurs on that PDF page after whitespace normalization and that the page was quality sampled. Do not turn an applicant allegation into a court finding.
- Record the distinct legal-content contribution and the inclusion reason without using pilot retrieval performance. Preserve both `KI184/23` and `KI185/23` identifiers on the retained joined judgment.

The validator checks structure, hashes, coverage, duplicate handling, and evidence fields. A checked flag records a source-review assertion; software cannot prove that the legal interpretation is correct. Reviewers should inspect the cited original pages and official records before marking it checked.
