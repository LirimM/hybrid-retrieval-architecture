# Evaluation controls and operational measurements — supplement v1

Adopted before final-test outputs. The frozen protocol, primary D−C
AllEvidence@3000 endpoint, source corpus, graph, gold evidence and references
remain unchanged. This implements their remaining controls and cost measures.

## Controls

All retrieval controls use the same 66 documents and empty jurisdiction/version
filters. They preserve the eight-passage/3,000-regex-token budget. Graph variants
use the same baseline C, top-50 fusion, top-20 cross-encoder and D packer, including
the country-aware article shortcut. Their sole extra input is the reviewed graph,
never questions, answers, expected document IDs or gold evidence.

| Control | Definition |
|---|---|
| BM25 only | Existing BM25 branch, 50 candidates, ranked context packing; no dense, structure branch, graph or cross-encoder |
| Structure/citations | Same four seed cases as D, case/support membership and one outgoing `cites` hop; right, issue, article and outcome values are not consulted |
| Full without citations | D's active algorithm verbatim; citation edges are inactive in the current D, so this is an operational equivalence check, not a purported change in graph topology effect |
| Flat semantic metadata | Same 63 reviewed assessment rows/support associations, serialized case/right/issue/article/outcome strings and BM25 ranking; same seed-case scope, with positive lexical matches outside seeds only for comparisons. No shared-issue traversal or semantic edge joins |
| Gold context | First approved complete OR-set in frozen order fitting the common budget; exact canonical text. Same RAG prompt and generator options as B–D. No expected answer text in the prompt. Negatives are N/A, not oracle empty-context answers. If no complete set fits, report that status; never truncate the set |

Run the four non-oracle controls at retrieval level. Gold-context generation is
an oracle generation diagnostic, reported separately and manually scored using
the same fact/qualification/claim rules. A versus B comes from the fresh main
experiment. Retrieval controls do not require generating another answer each.
Oracle evidence and control outputs never enter an A–D main response bundle.
Final oracle execution is disabled in the default service; it requires an
explicit final research configuration and `ENABLE_FINAL_RESEARCH` equal to the
frozen inventory hash. Pilot/development is the implementation validation scope.
No topology-specific causal claim is made; no shuffled-topology result is implied.

The optional `evaluation_service:app` adds these routes to the existing API
process. Ollama, Chroma and API remain the three local services. Its request
middleware serializes service requests. The baseline `/answer` code and prompts
are unchanged; control schemas and locks are separate. Locks pin baseline code,
data, models, exact schedules, research code and this supplement. Invalid raw
responses are retained and stop collection. Resume accepts an ordered prefix
from the same lock; it never selects a better answer or imports old results.

## Performance design

Use one request at a time with no concurrent corpus build or other benchmark.
Performance is a separate sub-study; its outputs never replace main answers.
The final schedule uses the existing preselected 20-question stability subset
and the same Latin system rotation. For each question/system, collect:

1. **Model cold:** unload only the pinned generator and embedding models from
   Ollama, verify their absence in `/api/ps`, release the API's reranker weights
   and clear query/score caches. Then time a fresh answer.
2. **Warm:** immediately repeat that system/question, retaining model/framework
   state and clearing query/score caches again. On resume, save an excluded
   fresh warm-up rather than assuming residency survived the interruption.

This is model-cold versus operationally warm, **not** OS-page-cache cold or a
service restart. Framework libraries and allocator caches remain loaded.
Ollama may evict embeddings while loading generation; record model residency,
load duration and prompt-evaluation counts rather than claiming all weights or
prompt caches are always identical. Warm repeated prompts can reuse Ollama's
internal prompt cache. Disclose this in latency interpretation. The main runner
retains its separate generic-warm-up policy and does not inherit these answers.

Record client wall clock, API total, generator-call elapsed, their retrieval/
overhead difference, Ollama load/prefill/decode nanoseconds and token counts,
and decode tokens/second. Report p50/p95 by condition and system, with n;
linear interpolation follows the existing evaluator. Calibration has one item
per cell: its p50=p95 is a software check, not a latency-distribution estimate.

Sample API, Chroma, Ollama and their dynamically discovered child processes at
250 ms using Windows process counters. Record per-process working-set peaks,
private-commit peaks and simultaneous summed peaks. Shared pages may be counted
more than once in summed RSS; private commit is not private resident RAM. These
are sampled peaks, not exact maxima. GPU memory is not included in process RSS;
Ollama residency records provide model `size_vram` snapshots, not GPU peak usage.
No unsupported whole-machine or GPU memory claim is made.

## Construction and human cost

`profile_index_construction.py` creates a new isolated directory and Chroma
collection, reconstructs all 6,473 frozen vectors without re-embedding, validates
every vector, times BM25 tokenization/index/save, and materializes the approved
RDF/projection in that directory with SHACL/hash checks. Record input loading,
index creation, graph parsing/materialization and verification separately.
Before/after hashes verify frozen inputs are unchanged. This is reconstruction
cost from cached approved artifacts, not historical PDF extraction, embedding
generation, semantic extraction or author review time. Those unrecorded times
remain null. Future full pipeline timings must use a separate new build profile.

Manual effort uses a separate ledger with task, artifact scope/count, minutes,
measurement basis and source hash. No redundant reviewer identity/date fields.
Unrecorded time is null, never zero. A retrospective estimate must say so. Counts
of approved documents/assertions/questions are workload descriptors, not hours.

## Calibration mappings

`calibration_mappings_v1` completes 17 inventories using the accepted summary
decisions and source checks, alongside seven already complete reviews. It
retains every accepted required-fact label and qualification policy. Exported
annotations distinguish human judgments from repository-derived supplemental
claim/citation labels. Their exploratory scores do not claim a second human
annotation or silently enter the final human-only label path. The private schema
adapter validates identical metric arithmetic without overwriting original
review files. Known licence-date inconsistency earns `not_established` for an
unqualified precise date; corpus-negative scope is never turned into proof that
an event did not occur. Only genuinely unresolved new judgments go to the author.

Pooled relevance grades and newly generated oracle/main answer judgments remain
pending until their packets exist. Missing semantic labels stay null. Do not
generate new final questions or tune the held-out system from control results.
