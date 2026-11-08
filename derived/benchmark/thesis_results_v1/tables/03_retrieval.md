## Table 3. Retrieval and final-context quality on 64 answerable questions

| Metric | B | C | D |
|---|---|---|---|
| AllEvidence@3000 | 11/64 (17.2%) | 16/64 (25.0%) | 22/64 (34.4%) |
| Final-context annotated span recall | 30.0% [n=64] | 40.9% [n=64] | 49.9% [n=64] |
| Annotated span recall at 5 | 24.9% [n=64] | 39.0% [n=64] | 42.4% [n=64] |
| Annotated span recall at 10 | 32.2% [n=64] | 41.7% [n=64] | 49.8% [n=64] |
| Annotated span recall at 20 | 39.7% [n=64] | 42.8% [n=64] | 59.0% [n=64] |
| Pooled nDCG@10 | 0.539 [n=64] | 0.691 [n=64] | 0.764 [n=64] |
| Semantic context sufficient | 18/64 (28.1%) | 27/64 (42.2%) | 32/64 (50.0%) |

A has no retrieval score. AllEvidence@3000 requires a complete approved annotated evidence set in the final context under the locked estimated-token budget. Recall at k measures annotated span coverage in the first k reranked candidates; it is not document recall or fact recall. nDCG uses the judged B-D pool and exponential graded gains. Semantic sufficiency can recognize alternative evidence without changing primary gold.
