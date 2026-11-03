# Fresh calibration findings and remaining gates

This records the **before-fix baseline**. The named-article correction has since
been implemented and regression-tested; a new complete calibration is collected
under [v2](../fresh_calibration_v2/README.md). The original results and review
leads below remain diagnostic records, not the active calibration review queue.

## Completed collection

24 new responses, six per system, across six pilot/development questions.
Every response has a unique run ID and native evidence traces. Zero JSON parse
failures and zero generation-limit terminations. Earlier answers are excluded.
The frozen 120-question inventory and original sources are unchanged.

| System | Exact complete evidence / eligible calibration questions |
|---|---:|
| A | N/A — no retrieval |
| B | 1/5 |
| C | 1/5 |
| D | 2/5 |

These are small exploratory retrieval counts, not answer accuracy, a final-test
estimate or the primary thesis result. The negative question is excluded from
these denominators. All 24 answer judgments and 15 applicable context judgments
remain pending. The primary final-test result is `not_run`: zero of 52 pairs.

## Engineering correction required before the main lock

**The named-article packer loses Finland evidence after retrieving it.**

For `dev_comparative_002`, both C and D retrieve a complete annotated evidence
set in the dense/BM25 pool, fused shortlist, reranked shortlist and packing input.
There are 21 Finland passages in each reranked shortlist. One Finland passage
survives the named-article selection into the packing input; none enters the
final context. The selected documents are Albania, Austria, Belgium, Bulgaria,
Croatia, Czechia and Denmark. Both generated answers accurately state that the
supplied passages do not contain Finland Section 21.

The existing `single_named_article` path selects matching article numbers across
countries, sorts by document ID/page/offset, then applies the eight-span budget.
The new common experiment's empty jurisdiction filter exposes this behavior.
This is a source-selection/packing defect, not evidence that the vector database
is missing Finland, and not a reason to amend gold.

Before final collection, make named-article selection respect jurisdiction
explicitly stated in the user question, with no expected-document or gold-derived
filter. Check multiple-country/ambiguous questions and ordinary queries without
named jurisdictions. Validate the correction on pilot/development cases, then
create a new configuration lock and fresh calibration batch. Preserve this
baseline and do not replace individual responses in it. This engineering
correction does not need another source-PDF approval.

## Specific human scoring judgments

Read the blinded context and answer sheets first. The sample IDs below identify
responses needing particular attention; these notes are review leads, not labels.

| Sample / question | Judgment to resolve |
|---|---|
| `S5881d6b6e1e6f87f` / `dev_kosovo_003` | The answer states the Article 46 non-violation but omits the express trademark-not-cancelled qualification. Score the one outcome fact separately from qualification completeness. Exact coverage is 4/5 spans; independently judge whether supplied passages suffice semantically. |
| `S6b39eb020c5af444` / `dev_kosovo_011` | Check the attribution of “no transitional period or compensation” to the land-restriction case, and the added 9 August 2019 licence-expiry date. The frozen reference does not require choosing between conflicting expiry dates. Judge added claims against their sources and actual citations; do not treat an omitted required date and an unrequested definite date claim as equivalent. Exact coverage is 5/6 spans, which does not by itself settle semantic sufficiency. |
| `Sd39bbcd1f49b1e68` / `dev_kosovo_015` | The answer opens “did not complete” and then narrates pre-judgment non-implementation and a reporting order. Decide whether that answers the *later* implementation question with an unsupported categorical claim. |
| `S8807bdc47eb7cac2` / `dev_kosovo_015` | The answer invokes “latest available public records” and possible budget/legal/administrative causes. No retrieved documents were supplied. Check unsupported added claims and the scope of its categorical non-completion statement. |

The remaining answers still need the standard fact/qualification/claim judgments;
these highlighted cases do not automatically pass or fail. In particular,
`dev_kosovo_005` requires the dated Commission decision and **both** Articles 31
and 46; the Finland answer requires all five safeguards assigned to an Act.
Assess all eligible contexts, not only exact-coverage failures or one system.

## Final-test scoring-unit approval

The [unit review](../final_test_atomic_units_v1.review.md) contains 238 proposed
units for 64 answerable final questions, with 15 highlighted partition/attribution
judgments. The [decision ledger](../final_test_atomic_units_v1.decisions.csv)
remains pending. The 16 negatives retain their approved corpus-relative criteria.
Approve point boundaries and faithful display expansions; existing reference
substance, PDF fidelity and evidence offsets do not require another blanket review.

## Implementation and evaluation status

- Done: scoring-unit preparation, common A–D runner, configuration locks, repeat
  schedule, fresh calibration collection, mechanical scoring and durable archive.
- Verified: 25 software tests; lossless reference partitioning; all frozen gold
  checks; 24 unique native runs from the same locked configuration.
- Human work: scoring-unit approval, fresh semantic calibration and pooled
  relevance judgments if nDCG is to be reported.
- Engineering work: jurisdiction-aware article packing, fresh regression
  calibration, remaining control adapters and controlled performance profiling.
- Then: new main lock, 480 fresh main answers, three additional 80-response
  stability bundles, adjudicated scores and split-specific thesis tables.
