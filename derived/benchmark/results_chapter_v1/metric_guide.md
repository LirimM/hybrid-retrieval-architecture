# Reading the results

| Measure | What a larger value means | Scope/caveat |
|---|---|---|
| Macro fact F1 | More source-correct generated claims and more required facts conveyed, balanced per question | Partial credit; not the percentage of wholly correct answers |
| Micro fact F1 | Better pooled claim precision and required-fact recall | Questions with more facts/claims contribute more; differs from macro |
| Strict answer success | Every required fact/qualification conveyed and all material claims source-correct, with an answered response and valid JSON | Report successes / answerable questions |
| Complete annotated evidence @3000 | At least one approved complete evidence set supplied within the same context budget | Retrieval coverage, not generated-answer correctness |
| Sufficient context | Actual supplied passages support every required fact/applicable qualification | Secondary semantic judgment; can recognize alternatives to exact spans |
| Pooled nDCG@10 | Better ranking within the shared judged candidate pool | 0-1 scale; not exhaustive corpus relevance |
| Context grounding | More material claims supported by the supplied passages | Conditional denominator; A is N/A |
| Citation precision / coverage | More emitted claim-citation groups supported / more claims have a supported citation | Distinct from source correctness; N/A without applicable content |
| Source-incorrect / source-unestablished / context-unsupported rates | Larger is worse | Three different failure types; no newly combined hallucination score |
| Correct scoped abstention | Correctly declines a fact not established in the corpus without inventing additions | Negatives only; not proof an event never happened |

Percentage-point differences are absolute differences in rates. n identifies the scored population; conditional n can differ between systems. Main and subset populations overlap and must not be summed as independent observations. Repeats add no independent questions. Gold-context evidence is supplied, not retrieved, and is not a guaranteed upper bound.
