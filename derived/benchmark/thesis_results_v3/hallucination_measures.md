# Hallucination-related evaluation

These measurements are already scored from the approved answer/claim/citation labels. No additional generation, judge model or manual final-test review is needed to report them. They remain separate existing measures; no new composite hallucination endpoint is introduced.

| Existing measure | What it detects | What it does not establish |
|---|---|---|
| Source-incorrect claim rate | A material claim conflicts with the frozen source evidence | A universal definition of every kind of hallucination |
| Source-unestablished claim rate | The frozen sources do not establish a material claim | That the claim must be false outside this corpus |
| Context-unsupported claim rate | The supplied retrieved passages do not support a material claim | That a source-correct claim elsewhere in the corpus is false |
| Answers with source-unestablished claims | Response-level incidence of at least one unestablished claim | Incidence of all errors, or a pooled per-claim rate |

## Answerable final-test questions: conditional macro rates

| Measure (lower is better) | A | B | C | D |
|---|---:|---:|---:|---:|
| Source-incorrect claims | 51.9% [n=20] | 24.5% [n=59] | 20.4% [n=63] | 19.7% [n=62] |
| Source-unestablished claims | 22.1% [n=20] | 1.1% [n=59] | 2.1% [n=63] | 1.9% [n=62] |
| Context-unsupported claims | N/A | 33.8% [n=59] | 29.5% [n=63] | 25.5% [n=62] |

Macro rates average the per-response claim fractions among responses with material claims: A n=20, B n=59, C n=63 and D n=62, from 64 answerable questions per system. Abstentions without claims are N/A rather than zero error. A falsely abstains on 47/64 answerable questions, so its conditional rates do not describe all 64 responses or a matched set of answers. An abstaining response can still contain a material claim, so the claim-rate denominator need not equal the number of answered responses.

The observed source-incorrect rate is lower for B, C and D than A. D's difference from C is small (19.7% versus 20.4%), while D has less context-unsupported content (25.5% versus 29.5%). B has the lowest macro source-unestablished rate (1.1%, versus C 2.1% and D 1.9%). These all-domain contrasts are descriptive, have different defined populations and do not prove uniform hallucination reduction or a significant D-C difference.

## Fixed 64-question denominator: answer-level source-unestablished incidence

| System | Answers with at least one source-unestablished claim |
|---|---:|
| A | 9/64 (14.1%) |
| B | 5/64 (7.8%) |
| C | 6/64 (9.4%) |
| D | 4/64 (6.2%) |

This existing answer-level measure covers all 64 answerable responses. It measures source-unestablished additions, rather than the incidence of all source errors. It must be interpreted alongside fact recall, strict success and abstention, because not answering can avoid unsupported additions.

## Macro and micro remain separate

The frozen evaluator also pools claim counts for micro error rates. For example, D has 47 source-incorrect and 4 source-unestablished claims among 233 material claims; micro rates are 20.2% and 1.7%, respectively. These differ from the macro rates above because questions with more claims receive more weight. Use the named aggregation consistently and do not switch to whichever rate looks more favorable. Detailed micro counts remain in the certified evaluator output.

## Negative questions

The 16 corpus-relative negatives remain a separate population. Report correct scoped abstention as A 0/16, B 5/16, C 3/16 and D 3/16. A cautious opening followed by invented or incorrect events fails this measure. Do not pool negative-only claim rates into the 64-question table.

See [Table 7](tables/07_hallucination_grounding_citations.md), [negative results](tables/08_negative_questions.md), [per-response scores](../final_test_results_v1/per_response.csv) and [certified aggregate metrics](../final_test_results_v1/metrics.json).
