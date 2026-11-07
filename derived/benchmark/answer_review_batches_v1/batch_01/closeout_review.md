# Batch 01 answer and citation review

The completed worksheet and the three CSVs agree on all labels, claim text, exact quotes, evidence references and citation dispositions. The worksheet supplies 32 behavior and inventory reasons left blank in the labels CSV. All 52 submitted claim quotes match the locked response prose. The original citation rows account for all 48 emitted IDs within their respective responses.

Batch 01 is closed. The author approved the reconciled judgments. The evaluator validated and imported all 16 records from the [approved worksheet](worksheet_proposed.md) and its [bound label proposal](labels_proposed.json). The [import receipt](import_receipt.json) records 49 material claims and 49 citation groups.

## Approved judgments

| Response | Approved change | Evidence and reasoning |
|---|---|---|
| `01.1 F1` | `correct` → `missing` | The answer correctly names the Supreme Court. The approved fact also requires the Court of Appeals’ obligation to refer the matter. The answer ties the overreach to a mistaken claim that the law was still out of force. KI124/24 R1 §64 establishes the duty and R2 §62 establishes the sequence. The separate Supreme Court claim remains correct. |
| `01.3 C3–C4` | Remove from claim inventory | These clauses express the answer’s inability to verify the event and refer to the lack of supplied documents. Retain `mixed` and the incorrect Polish case attribution in `C1`. |
| `02.2 C3, C12` | Separate the decision to dispense with oral proceedings from the claimed express denial of a hearing request | KI115/24 E4 §52 supports the Article 69(1) decision to proceed without oral proceedings. The frozen judgment §§107–110 confirms requests and a decision to proceed without a hearing, with an express ruling on a particular request unestablished. The source and grounding labels for that added assertion are `not_established` and `unsupported`. |
| `02.2 C7, C13` | Separate the panel’s stated position on representation from the alleged grounds for denying a hearing | KI41/22 E7 §25 supports the distinct reported position on representation. `C7` remains incorrect because it confuses the grounds for rejecting the appeal with the handling of the hearing request. E7 also supports `C6`, so it has two claim associations. |
| `02.2 C8` | Grounding `supported` → `unsupported` | KI18/24 R2 §67 supplies the finding of profound and long-standing divergence. The supplied E6 describes the test and comparator decisions. It stops before the finding. Source correctness remains `correct`. |
| `02.2 C11` | Remove from claim inventory | The clause describes what the provided excerpt covers. The underlying factual assertion about the hearing-waiver analysis remains in `C10`. |
| `02.3 C5` and its E8 citation | Source correctness `correct` → `incorrect`. Grounding and citation support `supported` → `unsupported`. | The answer identifies a 2022 KI41/22 decision as the tobacco judgment. E3 invalidates that decision in KI41/22. E8 concerns a different, 2023 judgment in the actual tobacco case KI18/24. The answer’s remedy claim inherits the wrong judgment identity. |
| `04.3 C5–C6` | Merge the repeated rationale into `C2` and remove the evidence-scope statement | `C5` repeats the missing-final-judgment rationale in `C2`. `C6` describes what the text fails to establish. Keep `mixed`, `Negative scope: incorrect`, and the factual claims that assign KI115/24 proceedings to Fazli Ademi. |

## Reconciled totals

| Item | Submitted | Imported |
|---|---:|---:|
| Answer-level decisions | 72 | 72 |
| Material claims | 52 | 49 |
| Unique emitted citation IDs within responses | 48 | 48 |
| Citation dispositions and claim associations | 48 | 49 |

The same three Slovenia responses give the full required fact. All four negative responses retain their original behavior and scope labels. This small batch calibrates application of the rubric.

## Submitted file fingerprints

| File | SHA-256 |
|---|---|
| `batch_01_answer_review_citations.csv` | `a25a440ead59a61e2fae06d5f085538324e122cab3f102ac140ce4c1585dab44` |
| `batch_01_answer_review_claims.csv` | `e23c2e23e5a53faf9042bac0ed0c179eb060b2c3839f12413c63966ecb69074a` |
| `batch_01_answer_review_labels.csv` | `1e5fcc7f0a34e7c0c0beb38ed125745b170904840c31edbb1341c2653eecbea5` |
| `batch_01_answer_review_validation_summary.md` | `3ce91d9b4bc2489327c346c51459c4804c6dbc66b22b90ca5490485de45f1682` |
| `batch_01_answer_review_worksheet_completed.md` | `9761aab022871fdcc0f289ea68f4dbf5c6f597a8da82d7c044512dd5d165c63b` |
