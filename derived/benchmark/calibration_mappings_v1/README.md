# Completed calibration claim/source/citation mappings

All **24 responses** now have complete inventories: **86 material claims**.
All **52 accepted atomic fact labels** are unchanged (36 correct, eight missing,
eight contradicted). All 15 completed context judgments are retained. There are
**no new unresolved substantive judgments** requiring author review.

The existing seven completed human reviews remain unchanged. The other 17 retain
the accepted fact/scope judgments and add repository-checked proposition, source,
context and citation associations. Exported `origin` distinguishes these derived
annotations. They are exploratory supplemental annotations, not a claimed second
human or legal-expert review. The frozen human-only evaluator still rejects their
origin; the explicit private adapter validates arithmetic without changing that
gate. Do not import these as new human labels for the final experiment.

## Files

- `answer_mappings.json`: all claim inventories, exact answer quotations, source
  intervals, E support, emitted citation associations, exclusions and provenance.
- `claim_source_citation_review.md`: readable mapping sheet, including actual
  answer prose. This is a record of completion, not a request to re-review all 24.
- `per_response.json`: native metric arithmetic plus unchanged mechanical evidence
  scores; separate correctness, context grounding and citation support.
- `metrics.json`: macro/micro aggregates with explicit scored denominators;
  pilot/development and answerable/negative groups remain separate.
- `unresolved_judgments.json`: only newly unresolved judgments (currently empty).

The known KI185/21 date conflict is resolved by the already accepted policy:
an unqualified definite expiry date is `not_established` against the conflicting
full source. It can still be **context-supported** by E3, which prints 9 August.
The transferred Gjakova “transitional period” assertion is not established.
Corpus silence cannot establish present-day non-implementation. Dates and other
historical assertions alongside abstention are inventoried rather than ignored.

In this selected five-answerable-question calibration, strict successes remain
A 0/5, B 2/5, C 3/5 and D 2/5; required-fact coverage remains A 2/13, B 10/13,
C 11/13 and D 13/13. D's full recall is distinct from its qualification/added-claim
failures. Negatives remain A/B incorrect scope, C/D correct scoped abstention.
These are development diagnostics, not held-out estimates or a system ranking.
Pooled nDCG remains null without the separate human relevance grades.

Reproduce/verify without modifying prior snapshots:

```powershell
.\derived\.venv\Scripts\python.exe derived/complete_calibration_mappings.py
```
