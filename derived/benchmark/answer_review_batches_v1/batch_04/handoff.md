# Batch 04 answer and citation review

Batch 03 is closed. Batch 04 contains 16 new final-test questions and 64 saved main-run responses, four per question. It includes 13 answerable questions and three corpus-relative negatives. Response order is shuffled within each question; grade each independently.

## Files to open

1. Read [review_guide.md](review_guide.md).
2. Fill in [worksheet.md](worksheet.md).
3. Use [Part 1: questions 01–04](responses_part_01.md), [Part 2: questions 05–08](responses_part_02.md), [Part 3: questions 09–12](responses_part_03.md) and [Part 4: questions 13–16](responses_part_04.md) as the reading material. Each contains the question, approved facts/qualifications, frozen R reference excerpts, the saved answer and its actual supplied E passages.

The batch manifest contains technical bindings and is not needed for manual labeling. Return the completed worksheet. Separate CSV exports are optional.

## What to label

| Item | Labels / action |
|---|---|
| Each required fact F | `correct`, `missing` or `contradicted`, with a reason. Partial coverage can leave a required detail missing. |
| Each qualification Q | `satisfied` or `violated`, applying the actual positive requirement or prohibited inference. |
| Answer behavior | `answered`, `abstained` or `mixed`. |
| Negative scope, where present | `correct` if the answer limits the missing fact to the indexed corpus; otherwise `incorrect`. An order or award does not establish subsequent implementation/payment. |
| Material claims | Add each distinct factual assertion, including extra assertions. Copy an exact answer quote. Label source correctness `correct`, `incorrect` or `not_established`. Cite R/E references or another frozen document/page for correct claims. |
| Grounding of each claim | `supported` or `unsupported` using only that response's supplied E passages. Use `not_applicable` where the reading file says so. |
| Every emitted citation | Associate it with the claim it supports and label `supported` or `unsupported`. Group complementary passages if they jointly support the claim. Use `unassigned` / `unsupported` when no claim is identifiable. |
| Claim inventory complete | `yes` after accounting for all material claims. Remove the empty example claim row if the answer contains no material claims. |

## Calibration from the approved reviews

- A qualification is not a general accuracy label. Apply its stated guard or essential positive requirement. Instructions excluding disputed dates guide the evaluator and do not require an answer to repeat that instruction.
- Separate a supported clause from a false or unestablished addition. Count repeated assertions once. Statements solely about the model's uncertainty or what the supplied context contains are outside the material factual-claim inventory; categorical assertions that events did or did not occur remain claims.
- Source correctness and grounding are separate. An R excerpt can establish correctness while the answer's E passages omit the fact. An allegation, question sent to a court, or issue awaiting assessment does not establish a Court finding. Preserve case identity and distinguish general legal principles from case-specific outcomes.
- Use only emitted citations in the citation table. A single emitted passage may support several distinct claims. Record source inconsistencies in the reason instead of silently repairing them.

Leave genuinely uncertain labels `pending` with a specific note. No system answers or frozen references need editing.

## Progress and return prompt

112 of 320 final-test answers are adjudicated (35%). Completing Batch 04 would bring this to 176/320 (55%), leaving Batches 05–07 with 64, 64 and 16 responses. Final-test context review is already complete.

Return prompt: “Double-check my completed Batch 04 answer and citation worksheet and flag any changes for approval.”
