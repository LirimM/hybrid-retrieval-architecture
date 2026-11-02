# Evaluation supplement v1 — 3 November 2026

Status: implementation specification adopted before the common final experiment.
This supplement clarifies the frozen protocol without rewriting it or any gold
record. Source/evidence approval remains complete for all 120 questions. The
versioned final-test atomic scoring sidecar and experiment configuration lock
must be completed before final measurement. No final-test model outputs were
used to implement or validate these measures.

## Evaluation hierarchy and populations

The confirmatory endpoint remains the paired D minus C percentage-point
difference in AllEvidence@3000 on exactly 52 answerable Kosovo final-test
questions. Strict answer success, macro Fact F1, and unsupported-claim rates are
prespecified secondary outcomes. Context sufficiency, ranking, evidence-stage
diagnostics, citations, abstention, latency, and controls explain the findings.
Do not combine these into a weighted overall score or select endpoints after
seeing system differences.

Score 20 pilot, 20 development, and 80 held-out final-test questions separately.
The main run contains 480 responses; 320 belong to the held-out test. Repeated
generation uses separate run bundles and does not increase the number of
independent questions. Answerable and negative populations have separate
denominators. Retrieval, context grounding, and citations are N/A for A.
Unreviewed semantic labels are null, never zero or automatic acceptance.
Every reported mean carries its scored count and population count.

## Exact evidence coverage and budget

For each approved evidence set, union supplied [start,end) intervals within each
document. Adjacent intervals may combine; a gap of even one character cannot.
A required span is covered only if its entire interval is included in that union.
AllEvidence@3000 is one if every span in at least one approved complete set is
covered, otherwise zero. Sets are OR alternatives; their members are AND.
Alternative sets cannot be patched into the primary gold after seeing outputs.

At most eight supplied passages and 3,000 estimated evidence tokens are allowed.
The pinned estimate is the count of regex matches `\w+|[^\w\s]`, including
punctuation. It is not the generator tokenizer's token count and excludes prompt
instructions and evidence headers. Count actual supplied passage text, including
any overlapping text supplied twice. Exceeding a budget or a source mismatch
invalidates a run; it does not silently earn a zero or get truncated by evaluation.

Evidence-span Recall@5/10/20 is the maximum, across approved alternative sets,
of the fraction of that set's spans wholly covered by the first k reranked
candidates. Final span recall uses the final packed context. These are
complete-span recall measures, not character-overlap recall or document recall.
They give partial credit when some required passages are present. Negatives
have no complete answer-evidence set and do not enter these denominators.

## Secondary semantic context sufficiency

Assess context independently before viewing the generated answer. Hide the
system identity, rankings, and exact-coverage score. The packet contains the
question, approved fact units, qualifications, reference sources, and the actual
supplied passages with E labels. For each fact, record supported or unsupported
with supporting E labels and a rationale. For each qualification, record
supported, unsupported, or not_required; the last requires an explanation, for
example a constraint against adding an unsupported event rather than a positive
fact requiring its own passage.

Context sufficiency is one only if all facts and applicable qualifications are
supported. It is zero if any is unsupported. Pending judgments remain null.
Relevant alternative passages may satisfy this measure even when exact gold
span coverage fails. Report the exact/semantic disagreement count and cases
symmetrically for B-D. Do not inspect only D failures or revise the primary score
from these judgments. A and negatives are N/A. This source-based annotation is
not described as independent legal-expert review unless such review occurs.

## Evidence-stage observations

The API records ordered stage IDs and a passage dictionary containing exact
text, document ID, offsets, page, and text hash. The stages include dense/BM25/
article candidates; fused shortlist; reranked candidates; graph expansion and
bundle support where applicable; packing input; and final supplied context.
The retrieval pool is the union of branch candidates and available graph support,
including support a graph packer may use outside the reranked shortlist.
Trace recording does not change candidate ordering or packing policy.

If the final context lacks a complete annotated set:

1. If the retrieval pool lacks one, record evidence absent from retrieval pool.
2. If the pool has one but the fused shortlist does not, record loss before
   reranking. Graph bundle packing can still recover such support.
3. Otherwise record loss in selection or packing, and retain each stage's
   individual coverage so reranking/article-selection/bundle behavior can be
   examined directly.

If judged-sufficient context accompanies a failed strict answer, flag an answer
generation failure. A missing annotated set alone cannot establish a semantic
retrieval failure because alternative sufficient evidence may exist. Unsupported
generation can coexist with any stage failure. These are observations, not
proofs about an LLM's internal reasoning. The planned gold-context control
provides a separate estimate of answer quality with approved evidence supplied.

## Answer units, correctness, and grounding

Score the actual answer prose. The generator's separate `claims` field can
omit claims or contain facts absent from that prose and is not the scoring
inventory. Human review enumerates all material claims, deduplicating repeated
assertions while preserving distinct facts. Each annotated claim includes an
exact answer quotation, a claim text, source references, labels, and rationale.
All required fact units keep identical boundaries across architectures.

- Required facts: correct / missing / contradicted. Only correct earns credit.
- Qualifications: satisfied / violated, interpreted according to their role.
  Essential positive qualifications must be conveyed; prohibitions are satisfied
  by avoiding the prohibited assertion; scope notes do not require boilerplate.
- Source correctness of material claims: correct / incorrect / not_established.
  A correct claim requires frozen source references. Incorrect means it conflicts
  with source truth; not_established means the frozen sources do not establish it.
- Context grounding: supported / unsupported against the actual E passages.
  This judgment is separate from source correctness. A correct fact can be
  unsupported by the supplied context. A is not_applicable.

Judgments are bound to hashes of the full run and gold inventory. Editing an
answer, trace, question, or gold invalidates its labels. An annotation with
origin=llm cannot enter the human-adjudicated score path. Automated suggestions
may be kept in a separate file and assessed on exploratory data; no external
judge is installed or silently treated as an authoritative label provider.

For answerable response q, let G be required fact count, T the correctly stated
required facts, M all material generated claims, and C correct generated claims:

- Fact recall R = T/G.
- Factual precision P = C/M, or zero when M=0.
- Fact F1 = 2PR/(P+R), or zero when P+R=0.
- Strict answer success = all required facts correct, all qualifications
  satisfied, at least one material claim, every material claim correct, no
  abstention/mixed answer, and no malformed generator JSON.
- Grounded answer success (B-D) additionally requires every material claim to
  be supported by supplied context. Citation support remains separately reported.

Macro averages each per-question score equally. Macro F1 is the average of
per-question F1, not the F1 of macro precision and recall. Micro precision pools
C/M; micro recall pools T/G; micro F1 is their harmonic mean. The two numerators
need not be identical because generated claims can include supported facts
beyond required units. Pool only reviewed responses and expose the counts.
No partial label is inferred from string similarity to reference answers.

Unsupported-claim rate uses not_established/M; incorrect-claim rate uses
incorrect/M. Context-unsupported rate uses claims unsupported by supplied
context/M. These have distinct meanings and must retain their labels in tables.
Report the proportion of reviewed responses with at least one not_established
claim as well. Claim-level rates are N/A for M=0; answer-level unsupported rate
is zero for a fully reviewed response with no factual claims. Faithfulness is
context-supported claims/M for B-D. Macro and pooled micro rates are both saved.

## Citations and abstention

Preserve emitted citations, including invalid IDs, before API filtering. Include
E-number labels appearing in answer prose as well as the emitted citation array. A
citation group associates one material claim with one or more emitted E labels
that jointly support it. Assess supported/unsupported and retain a rationale.
For global citation arrays, the association is itself a human judgment; do not
infer that every listed citation supports every claim. Invalid IDs cannot support
a claim. All emitted citation associations must be accounted for, including
unsupported ones; an empty citation list never earns perfect citation precision.
Unassigned emitted labels count as unsupported citation groups and require a
reason. Completed annotation must account for every emitted label.

Citation precision = supported claim-citation groups / assessed groups; N/A when
there are none. Citation coverage = material claims with at least one supporting
citation group / all material claims; zero for a factual answer without supporting
citations, N/A for no material claims. These are claim-group definitions inspired
by citation evaluation research, not a claim of reproducing ALCE's automatic
metric implementation exactly. A is N/A for both.

Read abstention from prose, using answered/abstained/mixed labels; the API boolean
is retained but is not an adjudication. Correct negative abstention requires
explicit uncertainty about the requested fact with correct corpus-relative scope,
satisfied qualifications, and no incorrect or unestablished material assertion.
A scope statement alone is not a factual claim. Bare categorical nonexistence
does not pass. On answerable items, abstained or mixed counts as false abstention.
Negatives are excluded from fact recall/F1 and answerable strict-success means.

## Ranking judgments, uncertainty, and operations

nDCG@10 uses a shared union of B-D reranked top-ten passages for each question.
Blindly grade every pooled passage 0/1/2 (irrelevant/partial/direct support).
Gain is 2^grade-1 and discount is log2(rank+1). The ideal ranking sorts this common
pool. If any pool passage is unjudged, every associated nDCG stays null; all-zero
ideal gain is N/A. This is pooled nDCG, not exhaustive corpus relevance. No LLM
relevance labels are substituted for completed human pool judgments.

For the primary contrast, preserve 5,000 paired bootstrap resamples and seed
20261031. Cluster by the declared primary-case family (normalize KI separators;
cross-case family labels stay composite). Report C/D rates, D-C percentage points,
wins/losses/ties, cluster count, and percentile 95% interval. Also report a
sensitivity interval clustering questions into connected components sharing any
source case. One cluster does not support a cluster bootstrap interval. These
intervals describe this benchmark and do not establish broad legal generalization.
Missing C/D pairs cannot shrink the locked 52-item denominator silently.

Report API processing time, generator-call time, and client elapsed time
separately; missing timings stay null. p50/p95 use linear interpolation over
observed responses. Historical timings are not a fresh latency comparison.
Cold/warm scheduling, repeated-generation subset, memory, curation effort, and
the planned ablations belong to the subsequent experiment runner/configuration
lock. Do not infer these costs from existing answer logs.

## Validation and remaining experiment gates

Implementation validation uses frozen pilot/development source spans, synthetic
label fixtures, mocked A-D API integration, and compatible saved development
responses. Source-context oracle tests are software checks, not model results.
Historical imports reject corpus changes and exclude questions whose wording
changed; they reconstruct only final evidence, leaving earlier stages unknown.
The old A-C corpus must not be mixed with the newer reviewed-graph D corpus.

Before final scoring, supply approved final-test atom units in a separately
versioned sidecar, keeping reference/evidence gold unchanged. Lock evaluator
file hashes, this supplement, model/settings/runtime fingerprints, and the gold
inventory before final generation. Then run common A-D, planned controls and
repeats, and adjudicate generated outputs. A second annotator or repeat review
is optional, with no waiting-period gate. Disclose the single-author design;
human-model agreement is not inter-annotator reliability.

## Research basis

- [RAGChecker, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/27245589131d17368cccdfa990cbf16e-Abstract-Datasets_and_Benchmarks_Track.html): separate retrieval and generation diagnostics.
- [ALCE, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/): correctness and citation support assessed separately.
- [CanLegalRAGBench, NLLP 2026](https://aclanthology.org/2026.nllp-1.28/): alternative relevant evidence can be penalized by incomplete gold annotations.
- [Legal RAG Bench, March 2026 preprint](https://arxiv.org/abs/2603.01710): controlled retrieval/generation analysis and error decomposition.
- [RAGVue, EACL 2026](https://aclanthology.org/2026.eacl-demo.35/): diagnostic claim grounding and judge calibration.

These motivate the design; this implementation uses project-specific source
intervals and adjudicated labels and does not claim numerical equivalence to
any framework's off-the-shelf metrics.
