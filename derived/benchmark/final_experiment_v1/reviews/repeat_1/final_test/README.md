# Blinded response review

Read context_packets.json and fill context_labels.json first, before viewing
generated answers. Judge whether every approved fact is supported by the supplied
E passages; label facts supported/unsupported and qualifications
supported/not_required/unsupported, with evidence_labels and reasons. This is a
secondary judgment; it does not edit the frozen complete evidence sets.

Then read answer_packets.json and fill answer_labels.json. Facts use
correct/missing/contradicted; qualifications use satisfied/violated. Decompose
material claims from the actual answer prose (the model's separate claims array
is not the scoring target). For every claim record claim_id, text, answer_quote,
correctness (correct/incorrect/not_established against frozen sources), grounding
(supported/unsupported against supplied E passages, or not_applicable for A),
source_spans ([{doc_id,start,end}]), evidence_labels, citation_groups, and reason.
Each citation group is {labels:[E1,...],support:supported|unsupported,reason:...}.
Groups attach emitted citations to claims; global citations require an explicit
association judgment. Invalid emitted IDs count as unsupported citation groups.
Record any emitted label without a claim association in unassigned_citations as
{label:E1,reason:...}; it counts as an unsupported citation group. All emitted
labels must be accounted for before a response can be marked complete.
Do not infer attribution from an evidence ID alone. Deduplicate repeated claims
and score all material prose, including claims accompanying an abstention.

Set claim_inventory_complete=true only after accounting for every material claim.
Set answer_behavior to answered/abstained/mixed after reading the prose. For
negative questions set negative_scope to correct/incorrect. Scope statements of
uncertainty alone are not material factual claims. A negative can correctly
abstain with an empty claims list. Mark status complete only when all labels are
resolved. Add reasons for each fact/qualification and each claim. Leave uncertain
records pending. Never set origin=human for unadjudicated automated suggestions.

For relevance_packets.json, independently grade each pooled passage 0 irrelevant,
1 partially relevant, or 2 directly supporting, with a reason. Missing grades
leave nDCG unscored; the pool covers observed B-D top tens, not exhaustive corpus
relevance. Historical runs have no recoverable ranked pool.

mapping_private.json contains system identities and must be hidden during review.
No reviewer name or review date is requested. See evaluation_supplement_v1.md for
definitions and examples. The CLI rejects annotation bindings for changed runs.
