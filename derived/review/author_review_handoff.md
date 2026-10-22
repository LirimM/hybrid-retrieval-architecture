# Thesis-author review handoff — 21 October 2026

The candidate Chroma index and provisional graph are available for development. **Do not freeze the corpus, gold questions, or graph yet.** Automated checks establish source identity and quote location; they cannot approve legal meaning, source authority, translation quality, or answer completeness.

## 1. Question review — ready now

Read `../benchmark/question_review_sheet.md` alongside the original PDF pages listed there. It covers 20 pilot and 20 development drafts. Enter `accept`, `revise`, or `reject`, a reviewer name, and an ISO date in `../benchmark/question_review_decisions.csv`; add corrections in its comment field or send them in chat. Leave a row `pending` until it has been checked. Run `derived/.venv/Scripts/python.exe derived/verify_question_review_decisions.py` to count the decisions.

The submitted eleven-row review is retained in `../benchmark/review_inputs/`. Its nine requested wording changes were incorporated into the draft questions; the two `accept` notes did not change wording. It has no reviewer/date fields, so the formal 40-row ledger remains pending. The KI185/21 7-versus-9 August licence-expiry discrepancy needs source reconciliation before its date question can be accepted as gold.

Check that each question is clear, answerable from the cited pages, and paired with complete facts and qualifications. For the eleven `fact_described` Kosovo prompts, check that the facts identify the intended judgment across the full corpus without giving away the answer; their original KI-number prompts remain in the draft JSON as paired diagnostics. Case-number prompts instead test known-case lookup. The eight proposed corpus-relative unanswerable drafts require a search of **all 6,450 chunks** and independent judgment of possible answers; the case-reference screens are only leads. A second annotation pass is due at least seven days after the first pass. None of these 40 drafts is frozen gold.

## 2. Document metadata — ready now, prioritized by question use

`author_metadata_queue.csv` lists all **66 included sources**, placing the **29 used by current question drafts** first. The durable record is `candidates.json`; the queue is a read-only status snapshot. For each source, confirm an authoritative URL and record identity, decision/publication dates or constitution version, translation status, representative page extraction, attribution boundaries, and scoped legal content. Provide evidence and corrections in chat or the durable record. Do not set a `checked` field solely because a question cites that source.

Current checked counts among 66 included sources: identifiers **6**, official source **4**, date/version **5**, translation **4**, text quality **0**, legal content **0**. The final manifest gate therefore remains closed. Known source-text issues to reconcile before approval include KI105/24's challenged-court label, KI113/21's Article 36 operative heading, KI168/22's Article 31 paragraph mismatch, KI177/22's impossible deadline, KI19/26's ECHR article cross-reference, and KI272/23's challenged-decision number. The KI185/21 citation's applicant name also differs from the KI113/21 target cover. These are flagged in `candidates.json` or the semantic/citation review notes; preserve the original wording while checking official and original-language records.

## 3. Graph findings and citations — ready now

Confirm the eight pilot semantic seed assessments and **55 manual development assessments** in `candidate_semantic_seed.json` and `candidate_semantic_annotations.json` against their cited original pages. Confirm all **28** case-mention attribution decisions in `case_mention_review.json`: **25** are provisionally attributed to Court reasoning and **three** to applicants. Review issue scope and omissions as well as the recorded outcome. Full-cohort graph coverage means at least one finding per judgment; it does not certify exhaustive annotation.

Once these reviews and the source/version checks are recorded, run the final corpus freeze gate, admit the confirmed graph, and enable full-corpus system D. The **80 final-test questions** should be authored only after those freezes; they must remain separate from the searchable index and graph-building inputs.
