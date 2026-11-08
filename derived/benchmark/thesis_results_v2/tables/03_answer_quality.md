## Table 3. Answer quality on 64 answerable final-test questions

| Metric | A | B | C | D |
|---|---|---|---|---|
| Macro fact F1 | 5.3% [n=64] | 45.8% [n=64] | 56.2% [n=64] | 58.8% [n=64] |
| Macro fact recall | 5.7% [n=64] | 41.1% [n=64] | 52.4% [n=64] | 54.7% [n=64] |
| Macro source-correct claim precision | 8.1% [n=64] | 68.6% [n=64] | 76.2% [n=64] | 76.0% [n=64] |
| Strict answer success | 0/64 (0.0%) | 11/64 (17.2%) | 13/64 (20.3%) | 15/64 (23.4%) |
| Grounded answer success | N/A | 9/64 (14.1%) | 12/64 (18.8%) | 15/64 (23.4%) |
| False abstention (lower is better) | 47/64 (73.4%) | 13/64 (20.3%) | 6/64 (9.4%) | 8/64 (12.5%) |

Macro averages weight questions equally. Strict success requires all mandatory facts and qualifications, all material claims source-correct, an answered response and valid JSON. Grounded success also requires support in supplied evidence. A has no context-grounding score. F1 is partial-credit scoring, not answer accuracy.
