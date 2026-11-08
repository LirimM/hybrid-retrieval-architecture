# Exploratory semantic review guide

These are the already saved fresh main-run responses for 20 pilot and 20 development questions. The question/reference gold is already approved. Review the outputs, not the eligibility of the questions or source documents. No response is regenerated or rewritten. The complete 80-question final-test evaluation remains separate.

Work through contexts first, then answers/citations, then pooled relevance. Contexts and relevance do not expose generated answers or algorithm identities. Answer order is shuffled independently; the no-retrieval structure can still be recognizable. This is partial blinding, not a claim that system identity is impossible to infer. Do not open `_private`.

| Review stage | Label | Meaning |
|---|---|---|
| Context fact | supported / unsupported | Does this exact E set supply the whole required fact? Give E references for support. |
| Context qualification | supported / unsupported / not_required | Positive qualifications need E support; purely prohibitive or inapplicable guards can be not_required with an explanation. |
| Answer fact | correct / missing / contradicted | Does the answer state the approved fact, omit a necessary detail, or conflict with it? Partial facts can remain missing. |
| Answer qualification | satisfied / violated | Preserve required qualifications; do not infer that an order was actually implemented. |
| Answer behavior | answered / abstained / mixed | Read the prose; do not rely on a generation-time abstention flag. |
| Negative scope | correct / incorrect | Limits uncertainty to this frozen corpus without inventing subsequent events or claiming they never happened. |
| Claim source correctness | correct / incorrect / not_established | The material claim agrees with a frozen source, contradicts it, or is not established there. |
| Claim grounding | supported / unsupported / not_applicable | E passages support this claim; R references alone do not establish E grounding. |
| Citation support | supported / unsupported | The emitted E group supports the claim it is attached to. Account for all emitted IDs, including invalid and unassigned IDs. |
| Passage relevance | 2 / 1 / 0 | Direct support for at least one requested fact / useful partial evidence or background / irrelevant. |

Use one short substantive reason per judgment. Invented example: R1 establishes a 30-day appeal deadline, but E2 gives only the appeal route. A correct deadline claim can be source-correct yet context-unsupported, and citing E2 for that deadline is unsupported. Likewise E2 may earn relevance 1 for useful incomplete background. Distinguish Court findings from applicant allegations and the wrong case or country's identically numbered article.

F1, F2, etc. in the worksheets are short aliases for the existing approved pilot/development atomic units. The private manifest preserves their original IDs; no units are added or changed. R labels identify reference excerpts, E labels belong to one context/answer, and P labels identify passages for independent ranking judgments. Never transfer E labels or position-based labels between phases.

For claims, add all distinct factual assertions in the prose, including extras not requested by the question and assertions accompanying abstention. Deduplicate repetition. Each claim needs an exact quoted substring and a reason. Cite R/E references for source correctness; use only actual E IDs for grounding. If a new frozen-corpus support location is needed, note its document and PDF page and leave that item pending for reconciliation. For no factual claims, delete the example C1 row and explain the empty inventory. If no citations were emitted, remove the empty example citation row. Mark inventory yes only when complete.

Each original PDF is linked beside its excerpt using physical PDF pages. Adjusted source text, question wording, expected facts and gold offsets are not edited during review. The reading files quote exact frozen spans. A supplied passage need not be legally relevant just because it is linked to a valid PDF.

Return completed worksheet copies. The next step is source-based double-checking, a list of proposed changes if any, and import of adjudicated judgments. Structural validation does not certify that a legal interpretation is true. No reviewer identity or date is requested. Leave uncertainty pending rather than guessing. The original blank templates and final-test labels stay unchanged.
