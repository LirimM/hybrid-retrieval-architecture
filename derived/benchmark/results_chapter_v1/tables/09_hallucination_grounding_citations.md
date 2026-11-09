## Table 9. Hallucination-related errors, context grounding and citations

| Metric | A | B | C | D |
|---|---|---|---|---|
| Context grounding | N/A | 66.2% [n=59] | 70.5% [n=63] | 74.5% [n=62] |
| Citation precision | N/A | 57.1% [n=64] | 61.4% [n=62] | 58.0% [n=63] |
| Citation coverage | N/A | 61.9% [n=59] | 62.7% [n=63] | 69.6% [n=62] |
| Source-unestablished claims (lower) | 22.1% [n=20] | 1.1% [n=59] | 2.1% [n=63] | 1.9% [n=62] |
| Source-incorrect claims (lower) | 51.9% [n=20] | 24.5% [n=59] | 20.4% [n=63] | 19.7% [n=62] |
| Context-unsupported claims (lower) | N/A | 33.8% [n=59] | 29.5% [n=63] | 25.5% [n=62] |
| Answers with source-unestablished claims (lower) | 9/64 (14.1%) | 5/64 (7.8%) | 6/64 (9.4%) | 4/64 (6.2%) |

Macro means cover the indicated defined responses out of 64, not identical conditional populations. An answer without material claims has no claim-rate score; a response without assessed citation groups has no citation-precision score. A has no retrieval grounding or citation assessment. A claim can be source-correct while unsupported by the supplied context; these labels are distinct. These are existing distinct error measures, not a newly combined hallucination endpoint. Source-unestablished does not mean proven false. Context-unsupported does not necessarily mean source-incorrect. Answer-level source-unestablished-claim incidence uses all 64 answerable responses, including abstentions.
