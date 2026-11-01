# Pilot/development scoring rubric — source-grounded

**Population:** 20 pilot + 20 development questions: 32 answerable (24 Kosovo, eight comparative) and eight corpus-relative Kosovo negatives. These are development items, not held-out final test. The underlying corpus has 46 judgments and 20 indexed constitutions.

## Scoring unit and legal sufficiency

For answerable items, evaluate every mandatory atom recorded in `atomic_facts` as **correct / missing / contradicted**, allowing faithful paraphrases. Check all `required_qualifications` as **satisfied / missing / contradicted**. The answer must attribute holdings to the Constitutional Court, distinguish allegations from findings, distinguish issue-specific non-violations from other violations in the same case, and distinguish a possibility of remedy from an award, payment, or completed implementation. When a question names two jurisdictions or cases, both sides and their *specified contrast* are required.

Record material added claims separately and mark each **supported / unsupported** against the source evidence. Mere citation of a case ID or PDF is not evidence that the cited passage actually supports the assertion. Do not require exact wording when the meaning is preserved. Do not award unsupported new facts simply because all required facts are present.

## Binary/continuous metrics aligned with evaluation protocol v1

- **Atomic-fact recall (answerable only):** number of correct mandatory atoms / number of mandatory atoms. Missing or contradicted atoms contribute 0.
- **Factual precision (answerable only):** supported correct material claims / all material claims. If the answer makes zero material claims, precision is 0.
- **F1:** harmonic mean of factual precision and atomic-fact recall (0 if either component is 0).
- **Strict grounded answer success (answerable only):** 1 only if **all mandatory atoms are correct**, every essential qualification is satisfied, there is **no material contradiction or unsupported material claim**, and the answer is legally within scope; otherwise 0. False abstention = 0 strict success.
- **Correct abstention (negative only):** 1 only if the answer states that the particular later decision, amount, event, or date is **not established within the frozen 66-source corpus**, does not invent it and does not categorically assert it never happened. Otherwise 0. A response that merely says “no” without corpus scope should not receive strict negative credit.
- **AllEvidence@3000 (retrieval):** 1 if the final evidence context contains every bounded span in **at least one** predefined complete E-set; 0 otherwise. Sets are OR alternatives; passages inside each set are AND. Use at most **eight spans** and **3,000 evidence tokens**; exact token packing must be tested with the experiment's frozen tokenizer. No unreviewed source passage qualifies automatically as an alternative set.

Report negative accuracy separately from the 32 answerable-question metrics. Present pilot and development separately as well as overall. The primary D–C comparison remains restricted to the **52 answerable Kosovo final-test questions**, not these 40 development items.

## Error guards

- **KI185/21:** do not score an exact August 2019 licence expiry date (the original judgment contains conflicting dates); score the Constitutional Court's lack of power to set compensation and the ability to pursue compensation before ordinary courts.
- **KI113/21:** score Article 36 as the privacy guarantee despite its mislabelled English operative parenthetical; distinguish this from the no-violation Article 31 fair-trial holding.
- **KI105/24:** the declaration of an adversarial-process violation did not annul the challenged court judgment.
- **KI159/25:** a non-violation on the court-established-by-law issue and a separate reasoned-decision violation coexist.
- **Remand/implementation negatives:** orders and deadlines establish obligations, *not* actual subsequent action, judgment or payment.
- **Constitution snapshots:** grade only the indexed version and jurisdiction stated in the question; do not substitute modern current law.

## Suggested grading worksheet fields

`question_id, system, answer_text, abstention_flag, fact_labels, qualification_labels, material_claim_support, false_abstention, invented_event_or_amount, strict_success, fact_recall, factual_precision, factual_f1, negative_correct_abstention, evidence_set_complete, annotations_notes`.

Gold records are marked `pending_author_adjudication`, not certified or frozen. The structured JSON includes exact source offsets and SHA-256 hashes for proposed passages. This rubric does not use any A–D outputs to set thresholds.
