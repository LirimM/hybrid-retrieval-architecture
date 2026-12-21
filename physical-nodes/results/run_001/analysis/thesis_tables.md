# Physical-node performance tables

Model: `qwen3.5:4b`. Same 40 final-test questions in every configuration and mode; 320/320 measured requests saved.

## Performance by configuration

| System | Mode | Success/40 | Mean (s) | Median (s) | P95 (s) | Requests/min |
|---|---|---:|---:|---:|---:|---:|
| A | sequential | 40/40 | 6.01 | 2.34 | 18.50 | 9.99 |
| B | sequential | 40/40 | 29.57 | 28.58 | 47.45 | 2.03 |
| C | sequential | 40/40 | 118.35 | 124.98 | 165.05 | 0.51 |
| D | sequential | 40/40 | 134.50 | 142.29 | 174.03 | 0.45 |
| A | concurrent | 40/40 | 12.16 | 10.83 | 24.76 | 9.82 |
| B | concurrent | 40/40 | 57.02 | 54.08 | 85.48 | 2.09 |
| C | concurrent | 40/40 | 239.06 | 251.31 | 328.56 | 0.50 |
| D | concurrent | 40/40 | 263.78 | 287.24 | 329.30 | 0.45 |

## Mean processing times

| Mode | System | Retrieval total (s) | Embed (ms) | Vector (ms) | BM25 (ms) | Final rerank (ms) | Graph (ms) | Packing (s) | Generator HTTP (s) | HTTP minus Ollama (s) | API total (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sequential | A | — | — | — | — | — | — | — | 5.93 | 0.02 | 6.00 |
| sequential | B | 0.45 | 438.44 | 6.02 | — | — | — | 0.01 | 29.06 | 0.03 | 29.55 |
| sequential | C | 92.68 | 449.35 | 7.30 | 3.55 | 92217.05 | — | 0.01 | 25.60 | 0.02 | 118.33 |
| sequential | D | 110.72 | 451.84 | 7.26 | 3.67 | 17849.16 | 0.35 | 0.01 | 23.69 | 0.02 | 134.46 |
| concurrent | A | — | — | — | — | — | — | — | 6.02 | 0.01 | 6.10 |
| concurrent | B | 0.45 | 434.52 | 7.09 | — | — | — | 0.01 | 28.25 | 0.03 | 28.76 |
| concurrent | C | 93.81 | 442.68 | 7.23 | 3.86 | 93350.46 | — | 0.01 | 27.27 | 0.02 | 121.14 |
| concurrent | D | 110.37 | 442.23 | 7.31 | 3.88 | 17796.16 | 0.24 | 0.01 | 23.51 | 0.02 | 133.93 |

D performs a baseline hybrid rerank and a final rerank. The final-rerank column records only the second pass; retrieval total includes both.
HTTP minus Ollama includes queueing and HTTP handling and must not be labelled Ethernet latency.
Resource measurements and sample coverage are in `summary.json`.
Dell resource sampling does not cover the full run; do not report its resource statistics as full-run measurements.
