## Table 14. Controlled latency and sampled deployment memory

| Condition | System | n | Client p50 (s) | Client p95 (s) | Peak summed RSS (GiB) |
|---|---|---|---|---|---|
| model_cold | A | 20 | 9.8 | 22.9 | 5.01 |
| model_cold | B | 20 | 34.9 | 51.9 | 5.07 |
| model_cold | C | 20 | 109.7 | 130.6 | 6.35 |
| model_cold | D | 20 | 119.8 | 147.1 | 6.23 |
| warm | A | 20 | 1.9 | 16.0 | 5.11 |
| warm | B | 20 | 22.4 | 39.0 | 5.65 |
| warm | C | 20 | 98.7 | 119.9 | 7.21 |
| warm | D | 20 | 111.9 | 136.4 | 7.37 |

Twenty prespecified questions per system and condition; these are separate operational measurements, not an 80-question accuracy population. Model-cold verifies model unload; OS and service caches remain. Warm can reuse prompt cache. RSS is the maximum sampled process sum across the cell, includes shared idle services and can double-count shared pages; it is not GPU usage or minimum RAM. p50 and p95 are distribution percentiles, not confidence limits.
