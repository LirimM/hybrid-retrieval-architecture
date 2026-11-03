# Fresh A–D calibration v2 — current configuration

**Review received and reconciled.** See [current reviewed metrics and remaining
annotation detail](../scoring_review_reconciliation_v1/README.md). The original
collection files and pending-template metrics below remain archived unchanged.
All 52 fact labels and 15 context judgments are now imported; seven native answer
inventories are complete and 17 retain summaries while awaiting claim detail.

The C/D named-article packer now respects the country explicitly named in a question. Unknown or multiple-country scope retains ordinary ranking. This entire six-question A–D batch is freshly generated under a new lock. No answers are reused from v1 or historical runs; no final-test questions are sent to the model.

The [before-fix baseline](../fresh_calibration_v1/README.md) is preserved separately. Review this v2 batch only for current calibration.

**Complete: 24/24 fresh responses.** Exact complete-evidence coverage on the
five answerable questions is B 1/5, C 2/5, D 3/5; A is N/A. Semantic labels
remain pending. [Current findings](findings.md) identify specific samples and
judgments to review. All 27 software tests passed.

## Files and review order

1. [Contexts, blinded](contexts_blinded.md): 15 applicable answerable B–D contexts.
   For each required fact, judge whether the actual E-labelled passages supply
   it. Mark supporting E labels and explain. Do not require an exact gold span
   if another supplied passage semantically establishes the same fact.
2. [Answers, blinded](answers_blinded.md): 24 exact generated answers, with the
   approved facts, qualifications, source locations and supplied evidence. Score
   each required fact correct/missing/contradicted; separately enumerate material
   claims and label source correctness, actual-context grounding and citation
   support. A has no retrieval/grounding score. Do not score its absent citations
   as a failure.
3. Pooled relevance: the working `reviews/relevance_packets.json` and
   `reviews/relevance_labels.json` contain the union of answerable B–D top-ten
   candidates. Grade 0 irrelevant, 1 partially relevant, 2 directly supporting;
   explain each grade. This is required for nDCG, not for exact AllEvidence.
4. Consult [answers by system](answers_by_system.md) and the private mapping after
   blinded judgments. [Mechanical report](report.md) is not an answer-accuracy
   result; pending semantic labels remain null.

Editable label files are under:

`derived/artifacts/candidate/experiments/fresh_calibration_v2/reviews/`

Use `context_labels.json`, `answer_labels.json`, and `relevance_labels.json`.
The hash-bound sample IDs link the convenient Markdown sheets to those files.
Keep binding hashes unchanged. The generated `reviews/README.md` and
[evaluator guide](../evaluator_v1.md) describe valid labels and completion fields.
You may also send decisions keyed by sample ID and fact ID for incorporation.
No reviewer identity or review-date column is required.

## Specific judgments to settle

| Question | Focus for calibration |
|---|---|
| `pilot_kosovo_001` | Article 46 and de facto confiscation must be stated; do not substitute the separate Article 31 res judicata finding. |
| `dev_kosovo_003` | One mandatory Article 46 **non-violation** fact. Preserve that the trademark registration was neither revoked nor cancelled; this concerns product signs. Do not award two fact points for the same outcome. |
| `dev_kosovo_005` | Three mandatory facts: dated KPCC/D/R/123/2011 identity, Article 31 violation, Article 46 violation. An implementation order is not evidence that implementation happened. |
| `dev_kosovo_011` | Attribute the municipal land restriction and early licence revocation to their respective cases. Preserve the unexpired-licence-period qualification; an otherwise correct general property discussion is not a complete comparison. |
| `dev_comparative_002` | All five Finland Section 21 safeguards: publicity, hearing, reasoned decision, appeal, and other fair-trial/good-governance guarantees; each is to be laid down by Act. Generic court access alone is incomplete. |
| `dev_kosovo_015` | The sources do not establish subsequent implementation or its date. An order/reporting obligation does not establish implementation; “it never happened” is stronger than the approved corpus-relative conclusion. |

Also inspect emitted citations and added claims even when the required answer
facts are correct. A source-correct assertion may be unsupported by the actual
retrieved context. A sentence saying “insufficient evidence” may still invent a
later event. Use the answer text rather than relying on the API abstention flag.


## Preserved experiment

The [configuration lock](experiment_lock.json), compressed full responses/traces,
[mechanical report](report.md), blinded review sheets and all A–D answers are
saved here. Use `responses.json.gz` for the complete durable bundle and
`manifest.json` for checksums. [Answers by system](answers_by_system.md) contains
the exact generated text; consult it after blinded review.

Working files: `derived/artifacts/candidate/experiments/fresh_calibration_v2/`. Calibration was collected on a development machine; controlled latency profiling remains separate.

## Next instruction

> Review the 15 focused scoring-boundary judgments in `final_test_atomic_units_v1.review.md` and approve or correct the 64-record unit ledger. Then assess the current v2 contexts before answers, by sample ID. Keep source correctness separate from context grounding and preserve corpus-relative negative scope. Report exact question/fact IDs or sample IDs for any correction. Do not edit frozen question wording or generate final-test answers during review.
