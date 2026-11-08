# Pooled-relevance review instructions

Grade each saved passage against its question, independently of the other passages.
This implements the existing 0/1/2 pooled nDCG@10 rubric in
[evaluation supplement v1](../evaluation_supplement_v1.md). It adds no new metric,
changes no frozen gold, and does not replace the completed answer/context reviews.

| Grade | Meaning | Decision rule |
|---|---|---|
| 2 | Direct support | The passage directly establishes at least one concrete fact requested by the question, for the correct case/country, actor, procedural stage and outcome. It can faithfully quote the applicable provision. |
| 1 | Partial support | The passage provides useful but incomplete evidence or relevant background/general principles; it does not directly establish a complete requested fact on its own. Explain the missing link. |
| 0 | Irrelevant | The passage does not help answer this question. A shared article number, legal term or case citation alone is insufficient. |

Grade 2 does not require an entire multi-fact answer or both sides of a comparison.
A passage can directly support one requested fact while other passages are needed
for the rest. This differs from complete-context sufficiency and AllEvidence@3000.
Judge the passage itself: do not combine two passages to promote either one's grade.
Irrelevant text alongside genuine direct support does not by itself cancel grade 2.

Use the question's approved facts, qualifications and R references to understand
the target. Grade the exact P passage shown, not the R reference or the full PDF.
The R excerpts are not an exhaustive list of relevant evidence: an alternative
passage may also deserve 2. Mere overlap with an R excerpt does not automatically
earn 2. An applicant allegation or an issue for assessment is not a Court finding;
an actually quoted statutory rule can support a question about that rule. Distinguish
a general legal principle from its application to the target case. A correct legal
rule in another case can be useful background without establishing the target outcome.

Only the 64 answerable final-test questions have native ranking pools. The 16
negative questions and no-retrieval system have no nDCG review here. Pilot,
development, repeats and controls remain separate. Pools are the deduplicated
union of the three retrieval systems' reranked top ten for each question, not
their final packed contexts and not exhaustive corpus relevance. Rank, system,
retrieval score and generated answers are hidden; displayed passage order is
deterministically shuffled. Identical text under different saved passage IDs
remains separate if the native pool retains it. Grade the same passage again
when paired with a different question; relevance is question-specific.

Fill only Grade and Reason in the batch worksheet. Enter exactly 0, 1 or 2 with
a short substantive reason for each row. Use pending plus a note if uncertain;
do not guess. For 2, name the fact supported; for 1, identify what is useful and
what is missing; for 0, identify the wrong topic/case/country or absent connection.
Do not enter reviewer names or dates. Preserve every passage alias and question
heading. The original template and reading files remain intact; return a completed
copy for reconciliation and approval before import.

An unjudged pool remains unscored; pending is not grade 0. An all-zero complete
pool has no ideal gain and nDCG is N/A. The evaluator uses gain 2^grade - 1 and
discount log2(rank + 1), with the same pool's ideal ranking for all three retrieval
systems. These grades affect ranking quality, not generated-answer correctness.
