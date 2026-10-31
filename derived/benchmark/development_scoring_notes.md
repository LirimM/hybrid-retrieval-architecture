# Development scoring notes for the eleven fact-described questions

These notes are a proposed scoring procedure, informed by the A–D smoke run. They do not turn the eleven development drafts into final-test gold. The exact generated answers and packed evidence are in `initial_11_answer_review.md` and the ignored raw run JSON. Resolve the source conflict in `dev_kosovo_004` before scoring its date as correct or incorrect.

## Score retrieval before reading answers

For each answerable question, define one or more *complete* acceptable evidence sets directly from the original source pages. A set must support the requested outcome, its issue scope, and required qualification. Score `AllEvidence@3000 = 1` only if all spans in at least one such set are in the final packed context under the common 3,000-token budget. Record target-document presence and individual-span coverage as diagnostics; neither substitutes for a complete set. Keep unreranked Recall@k and nDCG@10 separate from the reranked, packed-context result.

## Score each generated answer

1. Mark every predefined atomic fact as `correct`, `missing`, or `contradicted`. A fact gets `correct` only when the answer states the right issue and outcome for the right judgment. Record required qualifications the same way. Calculate fact recall from correctly stated required facts; calculate precision from supported correct facts versus all factual claims the answer makes; then report F1. Publish the per-question judgments so a numerical score can be audited.
2. Mark answer success only when all required facts and qualifications are correct, no material contradiction is present, and the answer's material claims are supported by its cited source spans. Keep this strict success rate separate from atomic-fact F1.
3. For every material claim, check whether each cited span actually supports that claim. Track valid citation IDs separately from claim-level citation support. Label unsupported claims, unrelated-case contamination, wrong issue/outcome attribution, and added but irrelevant findings. A valid evidence ID alone does not establish support.
4. Record `correct abstention`, `false abstention`, or `wrong non-abstention` using independently adjudicated answerability. Read the answer text as well as the boolean: in this smoke run, A and B sometimes set `abstained=true` while still making unsupported factual claims. Standalone A has no retrieved context, so interpret its abstentions and unsupported claims with that experimental constraint stated.
5. Record cold and warm *end-to-end* answer time separately from generator-only latency. The current API's `latency_seconds` covers generation and cannot be used as total C/D latency because CPU reranking happens first.

## Comparison and next question-writing gate

Use the same corpus, generator, prompt budget, and evaluator-only gold for B, C, and D. The primary paired comparison is D versus C on the frozen final test, with B and A as baselines. Report fact-described and explicit-case-ID questions separately, as well as direct, linked, cross-case, and attribution questions. Keep paraphrase variants in one family. Cluster confidence intervals by primary case family and inspect multi-case sensitivity. Do not select final questions from these eleven based on which system succeeded.

The development run suggests adding targeted questions for: a correct case with a wrong legal issue; a case whose answer needs separate issue and operative spans; a two-case comparison requiring both holdings; an operative clause with multiple articles; and a source conflict that must first be resolved or excluded. Author the 80 final-test questions only after corpus and graph freeze, then adjudicate their source evidence independently of graph anchors and resolve author review decisions before freeze (evaluation protocol Amendment 1).
