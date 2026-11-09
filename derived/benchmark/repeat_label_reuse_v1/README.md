# Repeated-run semantic review — verified reuse

All 240 repeat answers have exactly the same non-operational run inputs as their approved main counterparts, including prose, raw response, prompt/model/configuration, all evidence stages, E ordering and citations. Only run IDs, timings and timing/token telemetry differ. Complete source adjudications were rebound to the actual target-record hashes; original main labels and native repeat templates remain unchanged.

| Run | Answers | Applicable contexts | Relevance grade slots | Scores |
|---|---:|---:|---:|---|
| repeat_1 | 80 | 54 | 284 | [Report](repeat_1/scores/report.md) |
| repeat_2 | 80 | 54 | 284 | [Report](repeat_2/scores/report.md) |
| repeat_3 | 80 | 54 | 284 | [Report](repeat_3/scores/report.md) |

The [audit and provenance](validation.json) identify each source/target binding and source-label hash. All non-timing scores equal the corresponding main scores. These are 20 distinct stability questions repeated three times, not 240 new test questions. No accuracy inference or main denominator is enlarged.

No repeated-answer/context/relevance manual labeling remains. Oracle answer judgments are separate: see [the remaining oracle review](../oracle_review_v1/README.md).
