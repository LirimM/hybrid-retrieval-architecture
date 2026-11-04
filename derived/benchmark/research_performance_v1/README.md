# Fresh performance calibration

Eight native A–D answers on one pilot question: model-cold and warm for each
system. This lock includes the bounded unload-readiness fix; all eight responses
use the same service code. Frozen corpus/graph/model and baseline answering code
are unchanged. No held-out answer was generated.

The [combined validation report](../research_calibration_v1/README.md) contains
timing/memory tables and the version comparison. [Exact answer prose](../research_calibration_v1/performance_answers.md)
is readable separately. `performance.json.gz` preserves every native response,
residency check and sampled process counter. The lock, summary and source archive
are adjacent. One response per cell validates collection; meaningful p50/p95
comparisons require the planned 20-question study.
