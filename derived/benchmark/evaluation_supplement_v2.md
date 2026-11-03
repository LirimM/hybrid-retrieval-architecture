# Evaluation supplement v2 — review reconciliation

This supplements v1 before any held-out answer generation. It leaves the frozen
question/reference/evidence snapshots, primary 52-question AllEvidence@3000
endpoint, system outputs and aggregation definitions intact.

## Final-test fact units

The supplied review accepts 237 of 238 proposed facts and requests one split.
The request is supported by the approved reference and the separate remedy and
non-annulment units in FT-B2-03. The reconciled **v2 approved sidecar contains 239
mandatory units across 64 answerable questions**. The 16 negatives have none.
Together with 78 approved pilot/development units, the benchmark has 317 required
facts, without changing its 120 questions.

For FT-B3-08, F7 remains the Article 31 violation. F8a records that other
incriminating evidence supported declaratory relief; F8b records that the
conviction was not invalidated. The original reference's no-erasure qualification
is retained. Exact reference ranges still reconstruct the entire approved text.
External `FT-B3-08-F08` identifiers normalize to the existing local `F8` before
revision; no semantic matching or guessed ID join is used.

The original v1 ledger records the actual 63 accepts/one revision. The v2 ledger
records all 64 reconciled accepts, including the specifically supplied two-part
replacement adopted under the author's instruction to analyze and apply the
feedback. The v1 candidate remains a historical artifact. No repeated author
review or waiting period is introduced.

## Composite qualification in dev_kosovo_005

The frozen Q1 combines finality and implementing institutions. Apply the same
positive-qualification rule with this explicit interpretation:

- Final/binding/enforceable status is the essential positive legal qualification.
  Faithful paraphrases count; the reviewed phrase “this final decision” conveys it.
- The names of the two implementing institutions are contextual detail, because
  the question asks for the decision and constitutional rights. Omitting the names
  alone does not fail strict success. Incorrect claims about their duties still
  fail source correctness.
- Q2 prohibits inferring later implementation from an order. It does not require
  an answer to repeat a disclaimer when it makes no such inference.

This retains the substantive qualifier rather than reducing the answer to three
fact points or adding agency-name points. The interpretation and source-question
hash are embedded in the approved v2 sidecar, so its units hash pins the rule.
It is a prospective final-run clarification informed by pilot/development only.

## Supplied annotations and missing granularity

The supplied 52 individual fact labels support atomic recall on all 20 answerable
calibration responses. Compute macro recall as the mean of question recalls and
micro recall from pooled correct/required fact counts. Keep five answerable
questions and one negative per system in separate populations.

The 15 whole-context judgments are reconciled to source E labels and the native
fact/qualification schema. All 15 are scored; 11 are sufficient. This secondary
metric does not edit exact evidence coverage. One rationale is corrected: the
Gjakova introduction in Sc2fb143cb61578ed already contains an Article 46 holding;
the precise mechanisms needed for the full comparison remain insufficient.

The 24 answer summaries do not enumerate all material claims or their source and
citation links. They are retained as reviewed summaries. They cannot silently
provide factual precision, Fact F1, faithfulness or numerical citation rates.
Seven sufficiently explicit reviews are formalized and validated through the
native evaluator: the three Finland and three short land answers, plus the
KI278/23 answer whose added Article 24 claim is explicitly adjudicated. This
selected subset validates the schema; it is not a system accuracy estimate.
Remaining answers retain their supplied fact labels and summary decisions, with
incomplete claim fields pending.

KI278/23 §192 confirms the added Article 24 non-violation. Actual E4 contains it,
but the emitted citation list omits E4 and the other emitted passages do not
establish that finding. For this native example, fact recall, claim precision and
context faithfulness are 1; citation coverage is 3/4, and strict answer success
is 0 because finality was not conveyed. These labels measure different properties.

No unreviewed draft claim is marked human-approved. No-context grounding remains
N/A. An API abstention flag cannot override unsupported assertions in the prose.
Pooled relevance remains ungraded, so nDCG remains unscored.

## Reproduction

Run `derived/.venv/Scripts/python.exe derived/reconcile_benchmark_review.py check`.
It uses the locally preserved normalized input tables and hashes, so Downloads
and the other conversation are not needed. Current readable results are in
`scoring_review_reconciliation_v1/README.md`. Use
`final_test_atomic_units_v2.approved.json` for the future main lock.
