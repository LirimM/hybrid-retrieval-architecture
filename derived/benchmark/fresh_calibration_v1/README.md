# Fresh A–D calibration v1

**Before-fix baseline.** Use [calibration v2](../fresh_calibration_v2/README.md)
for the current corrected configuration. This batch remains intact as diagnostic
evidence. `search_api_before_fix.py.txt` matches its locked API source hash.

This batch uses six preselected pilot/development questions, four systems each.
All answers are newly generated. Historical runs contribute no answers, evidence
contexts or accuracy labels. No final-test answer is generated in this batch.

**Collection complete: 24/24 responses.** Exact complete-evidence counts on the
five answerable questions are B 1/5, C 1/5, D 2/5; A is N/A. Semantic scores are
pending. Read [findings and specific review judgments](findings.md) for the
Finland article-packing defect identified here and subsequently corrected for v2.

Calibration ran while implementation and software checks were in progress on
the same machine. Its recorded timings are operational diagnostics, not a
controlled performance comparison. Collect the thesis latency measurements on
an otherwise quiet machine under the documented cold/warm policies.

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

`derived/artifacts/candidate/experiments/fresh_calibration_v1_run2/reviews/`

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

- [Configuration lock](experiment_lock.json): model/code/data hashes and schedule.
- [Archive manifest](manifest.json): checksums, output counts and parse/limit flags.
- `responses.json.gz`: complete response bundle, including raw responses,
  prompt hashes, native stage traces, source passages, offsets and timings.
- `per_response.json` / `per_response.csv`: mechanical metrics and pending labels.
- `metrics.json`: denominators, split/system aggregates and review completeness.

The compressed JSON archive is tracked, so raw responses survive independently
of ignored local run folders. Read with Python's standard `gzip.open(path, 'rt',
encoding='utf-8')`. The uncompressed working bundle is `run/responses.json` in
the experiment directory above. There is no need to generate answers again to
review or score this batch.

The initial `fresh_calibration_v1` directory was an aborted startup attempt: a
request-serialization error occurred before any answer was received. The corrected
runner created a new lock in `fresh_calibration_v1_run2`; no output from that
initial attempt is included. This is unrelated to historical development runs.

## Next instruction

> Review the proposed final-test scoring boundaries, starting with the 15 focused
> judgments in final_test_atomic_units_v1.review.md. Accept them or identify exact
> question/fact IDs to revise, keeping approved reference substance unchanged.
> Then review the fresh calibration contexts before answers, using the sample
> IDs and keeping source correctness separate from context grounding. Resolve
> the six question-specific judgments above. Do not generate final-test answers
> or tune the system on final-test questions during this review.

Freeze accepted scoring units, correct jurisdiction-aware article packing and
collect a new calibration batch, complete the remaining control adapters and
performance measurements, then create a new main lock for 480 fresh responses
plus the separately scheduled stability repetitions.
