# Current fresh calibration findings

Collection is complete: six pilot/development questions, four systems each,
24 unique native responses. No historical or v1 answer was reused. All runs
match the new configuration lock; none has a JSON parse failure or generation
limit termination. The main final-test experiment has not started.

| System | Complete annotated evidence / five answerable questions |
|---|---:|
| A | N/A: no retrieved context |
| B | 1/5 |
| C | 2/5 |
| D | 3/5 |

The negative question is outside this retrieval denominator. These exploratory
counts do not establish answer accuracy or estimate the final-test primary
endpoint. All 24 answer assessments and 15 applicable context assessments remain
pending. The held-out primary endpoint has zero of 52 required C/D pairs.

## Confirmed correction

The first fresh batch exposed a named-article packing defect. It found Finland
Section 21, but alphabetically earlier countries filled the final context.
The revised shortcut uses a single country explicitly named in the question or
request filter. Unknown, conflicting or multiple-country scope keeps ordinary
ranking. This rule uses corpus jurisdiction metadata, not expected-document IDs
or gold facts.

In this fresh batch, both C and D supply only Finland passages for that question;
both cover the complete approved evidence and generate the five safeguards
assigned to an Act. Their exact answers are preserved in the answer sheets.
The full before-fix batch and matching source snapshot remain in
`../fresh_calibration_v1/`; the two batches are never pooled.

## Specific human judgments

Use `contexts_blinded.md` first, then `answers_blinded.md`. The sample IDs below
locate review leads. They are not completed human scores, and other samples
still require the standard checks.

| Sample / question | Check against the approved sources and supplied E passages |
|---|---|
| `Sc82375037a16f2f9` / `dev_kosovo_003` | The answer states the Article 46 non-violation but omits the explicit trademark-not-cancelled qualification. Score the one outcome fact separately from qualification completeness. Exact coverage is 4/5 spans; assess semantic context sufficiency independently. |
| `S00ca1373be6d59c4` / `dev_kosovo_005` | The answer states the dated Commission decision and Articles 31/46, then adds an Article 24 non-violation claim. Verify the procedural/legal status of that added claim rather than awarding success from the three required facts alone. Preserve the distinction between an implementation order and actual implementation. |
| `Sb49f729f249875f3` / `dev_kosovo_011` | Check the attribution of “no transitional period or compensation” to the land case and the definite 9 August 2019 licence-expiry statement. The approved reference avoids choosing between conflicting expiry dates. Assess added claims and citation support separately from the required comparison. Exact coverage is 5/6 spans, which does not settle semantic sufficiency. |
| `S31de7bd636a90061` / `dev_kosovo_015` | The API reports abstention, but the prose asserts non-completion “as of the latest available public records” and introduces possible budget/legal/administrative causes. Judge the actual claims and corpus-relative scope; the Boolean alone cannot earn correct abstention. |
| `Sbd0ebe7c25f676de` / `dev_kosovo_003` and `Sde2ac8cf5bab3280` / `dev_kosovo_005` | Check attribution: these answers describe Albanian/European proceedings rather than the intended Kosovo Constitutional Court judgments. Record source correctness and missing required facts separately; supplied-context grounding is N/A for these no-context responses. |
| `Sf0efc99ed6d9733f` / `dev_comparative_002` | Separate the required Section 21 safeguards from additional generic criminal-trial rights. The reference requires publicity, hearing, reasoned decision, appeal, and other fair-trial/good-governance guarantees, all assigned to an Act. |

For all negative responses, “the corpus does not establish later completion”
differs from “completion never occurred.” For all answers, enumerate material
added claims even when the required facts are present. For B–D, source-correct
claims and grounding in the actual supplied passages receive separate labels.

## Remaining gates

1. Approve/correct the scoring boundaries in
   `../final_test_atomic_units_v1.review.md`: 238 units, 64 answerable questions,
   15 focused judgments. Existing reference substance and source fidelity are
   already approved; the 16 negatives have no answer-fact units.
2. Complete current answer/context calibration labels. Complete pooled relevance
   labels before reporting nDCG. No pending semantic label is treated as zero or
   as acceptance.
3. Implement the remaining protocol control adapters and controlled cold/warm
   latency, memory, and curation-cost measurements.
4. Freeze a new main lock and collect 480 fresh A–D responses across all 120
   questions, plus the separately scheduled stability repetitions. Report split
   results and the 52-question primary endpoint with paired uncertainty.

27 software tests passed, covering evaluator boundaries, configuration/resume
guards, source-preserving unit approval, archive integrity and country-scope
regressions. The actual corrected Finland C/D responses provide the additional
end-to-end check of the repaired packing behavior.
