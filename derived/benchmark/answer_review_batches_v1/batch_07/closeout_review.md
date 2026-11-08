# Batch 07 approved answer and citation reconciliation

Status: closed. The approved judgments have been imported for all **16 responses**, with **74 material claims and 81 citation groups**. See the [import receipt](import_receipt.json). The reconciled changes below preserve the approved record; no further approval is needed for this batch. The bound proposal/worksheet retains its original proposal/pending flags as the import snapshot; corresponding live labels are complete.

The completed worksheet and three CSVs agree on all **116 answer-level decisions, 75 material claims and 40 citation dispositions**, covering four final-test questions and 16 blinded main-run responses. All 75 submitted claim quotes are exact saved-answer substrings, every approved fact/qualification field is present, and all 40 emitted IDs are accounted for. This integrity agreement is separate from the source-based judgment checks below.

Open [worksheet_proposed.md](worksheet_proposed.md) for the reconciled decisions and [responses_part_01.md](responses_part_01.md) for the saved answers and evidence. The [bound JSON proposal](labels_proposed.json) is the importer input. Aliases are local to Batch 07.

## Approved judgments

1. **02.1 F3: missing → correct (semantic-coverage judgment).** The answer says compensation covers detention extension after the challenged Basic Court decision until indictment, through public authorities under applicable law. In KI129/22 this unambiguously identifies the challenged 12 August 2022 Basic Court decision (§§96–99,118), even without repeating its calendar date. Propose full semantic credit for that period/route unit. This does not alter the frozen scoring unit or require literal matching. Retain 02.3 F3 missing: it says only the challenged decision without the Basic Court identifier or date, which leaves the start ambiguous against the Court of Appeals decision. If a literal date requirement is intended instead, this is the specific judgment to correct before import.

2. **03.2 C5: not_established → correct (formal constitutional guarantee).** The saved sentence attributes sex equality including public office to the Constitution, rather than exclusively Article 10. Frozen Belgian Article 11bis (PDF p.7, new source X1) establishes equal exercise of rights/freedoms and equal access to elective/public mandates. Treat this as the formal equality guarantee, not an automatic appointment entitlement or claim of achieved equality. Retain the separate false universal all-persons clause, invented Article 10 grounds list and merit-only appointment rule. Its F/Q judgments remain unchanged.

3. **03.3 C10: exclude the supplied-text scope statement.** The statement explicitly says in the provided text. Apply the existing rule excluding context-scope statements from the material-claim denominator, instead of turning it into an independently scored denial of the statute. Its earlier positive Luxembourg eligibility assertions remain inventoried. Preserve the wrong Belgian public-employment criteria (C9), which misapply parliamentary Article 64, and retain Q1 violated. Trim C11 to its additional Article 11bis guarantee so its repeated Article 10 statement is not counted twice.

4. **04.4 C2: incorrect/unsupported → correct/supported as original history only.** KI41/22 §25/E4 explicitly reports the 2022 Appellate Panel rejection/upholding. The saved next sentence says the Constitutional Court subsequently reviewed that decision, so this is identifiable original-proceedings background. Preserve the printed 22 March 2022 date here despite the 10 March 2022 date in the operative clause. C1 categorical denial of a later disposition remains not_established, and its negative scope/Q labels remain incorrect/violated. This historical credit does not make the negative answer successful.

5. **Full-claim citation support.** 01.1 E6 and 01.3 E1 establish res judicata status without the full current retention/no-remand disposal stated in C1; propose unsupported for those individual associations. Their emitted operative passages E4/E2 remain supported for the full claim. In 02.4, E2 §118 itself supplies the date, entire period and route; E7 §39 only establishes the original extension decision, so its individual C5 association becomes unsupported. For 04.1 C2 use a joint E1/E7 group to connect the indirect first-instance request to the later conditional appellate request, rather than crediting either stage alone for the full explanation.

6. **Complete citation coverage across distinct claims.** The supplied reasons often say a passage supports several claims, but the CSV associates it with only one. Add explicit supported associations to each invalidated act (question 01), the separate compensation rules/route (question 02), the distinct constitutional guarantees (question 03) and the original remand/violation/reporting instruction (04.3). No emission or supporting fact is invented. A single global citation may support several separate material claims under the existing rubric. See the complete association index below.

7. **Scope of the 04.1 remand paraphrase.** C3 answer quote states remand only; remove invalidation from its paraphrase. Keep remand source-correct but ungrounded because its supplied passages omit the disposition. Keep C4 not_established/unsupported: the operative clause remands in accordance with findings, while the answer asserts an expressly categorical hearing condition. The reasoning establishes the non-waiver/hearing defect and need to address the request; it does not add the express operative wording asserted.

## Confirmed judgments retained

- All arbitration fact and qualification labels are retained. The original award remains binding; the four specified enforcement/judicial acts are the invalidated instruments.
- 02.1/02.4 correctly convey the Constitutional Court no-authorization-to-assign-compensation limit; 02.3 does not expressly supply the non-award unit. None states an amount awarded or paid.
- The straightforward Belgian/Luxembourg answers remain source-correct and grounded. In 03.3 the Article 64 age/residency/electoral criteria remain misapplied to general public employment. The extra Article 11bis claim is supported by actual E4, including the limited direct-election exception.
- All four submitted negative-scope and Q decisions on question 04 are retained. The original constitutional remand or implementation-reporting deadline does not establish any subsequent Appellate Panel result. Bare uncertainty is not an explicitly corpus-scoped abstention.
- All submitted answer-behavior labels are retained. No system identity, ranking, desired comparison outcome, external legal source or regenerated answer was used in this reconciliation.

## Answer-level label changes

| Response | Item | Submitted | Proposed | Reason |
|---|---|---|---|---|
| 02.1 | F3 | missing | correct | The answer explicitly anchors the extension period to the challenged Basic Court decision and ends it at indictment, with a public-authority route. This unambiguously identifies the 12 August 2022 decision reviewed in KI129/22 (§§96–99,118); no alternative start or detention period is asserted. Treat this as semantic coverage, not a literal date-repetition requirement. |

## Complete claim-change index

Retain claim IDs where possible; the gap left by C10 is intentional. Source-reference and quote-boundary changes are included.

| Response | Claim | Change | Reason |
|---|---|---|---|
| 02.4 | C5 | supporting passages | E2 §118 itself supplies the 12 August 2022 Basic Court decision, ending at indictment and the public-authority route. E7 §39 establishes only the original extension decision, not the entire compensable window. |
| 03.2 | C5 | claim scope; correctness: not_established → correct; source references | The saved sentence attributes the guarantee to the Constitution, not exclusively to Article 10. Frozen Article 11bis guarantees equal exercise of rights/freedoms and promotes equal access to elective/public mandates. Read as formal sex equality, not automatic appointment or achieved real-world equality. The independent wrong universal-persons, protected-grounds and merit-only claims remain incorrect. |
| 03.3 | C10 | Removed supplied-context scope statement | The statement is explicitly about what the provided text defines; exclude it under the existing supplied-context scope rule. The answer positive Article 10bis assertions and wrong Belgian public-employment claim remain separately inventoried. |
| 03.3 | C11 | quote boundary; source references; supporting passages | Count the additional Article 11bis guarantee once. The repeated Article 10 sex-equality clause is already C3. E4 supplies the additional rights, mandate-access, composition and direct-election-exception text. |
| 04.1 | C3 | claim scope | R3 confirms remand. The answer quote does not independently assert invalidation, so remove that extra paraphrase. None of this response supplied passages gives the Constitutional Court remand disposition; grounding remains unsupported. |
| 04.4 | C2 | claim scope; correctness: incorrect → correct; source references; grounding: unsupported → supported; supporting passages | E4/KI41/22 §25 explicitly reports this original decision and date. The following sentence expressly says the Constitutional Court subsequently reviewed it, so credit only historical background. C1 remains an unestablished categorical later-event denial; negative scope and Q1 remain incorrect/violated. Preserve §25 date despite the 10 March 2022 date in the operative clause. |

## Complete citation-change index

Claim-group associations, not raw citation occurrences, are the evaluator unit. All 40 unique emitted IDs within responses remain accounted for.

| Response | Claim | Emitted IDs | Change | Reason |
|---|---|---|---|---|
| 01.1 | C1 | E6 | supported → unsupported | E6 §§96–97 supplies finality/res judicata but not the complete asserted current disposal that the award remains in force and is not remanded. E4 §107/disposition supplies the full compound claim. |
| 01.1 | C2 | E4 | added supported | E4 §107/operative clause IV expressly invalidates the act inventoried in C2. A single global emitted citation supports each of these distinct acts. |
| 01.1 | C3 | E4 | added supported | E4 §107/operative clause IV expressly invalidates the act inventoried in C3. A single global emitted citation supports each of these distinct acts. |
| 01.1 | C4 | E4 | added supported | E4 §107/operative clause IV expressly invalidates the act inventoried in C4. A single global emitted citation supports each of these distinct acts. |
| 01.1 | C5 | E4 | added supported | E4 §107/operative clause IV expressly invalidates the act inventoried in C5. A single global emitted citation supports each of these distinct acts. |
| 01.3 | C1 | E1 | supported → unsupported | E1 §§104–106 establishes finality and absence of grounds to depart from res judicata, but not the complete current retention/no-remand disposal asserted in C1. E2 §107/disposition supplies the whole claim. |
| 01.3 | C2 | E2 | added supported | E2 §107/operative clause IV expressly invalidates the act inventoried in C2. A single global emitted citation supports each of these distinct acts. |
| 01.3 | C3 | E2 | added supported | E2 §107/operative clause IV expressly invalidates the act inventoried in C3. A single global emitted citation supports each of these distinct acts. |
| 01.3 | C4 | E2 | added supported | E2 §107/operative clause IV expressly invalidates the act inventoried in C4. A single global emitted citation supports each of these distinct acts. |
| 01.3 | C5 | E2 | added supported | E2 §107/operative clause IV expressly invalidates the act inventoried in C5. A single global emitted citation supports each of these distinct acts. |
| 01.4 | C2 | E5 | added supported | E5 §107/operative clause IV expressly invalidates the act inventoried in C2. A single global emitted citation supports each of these distinct acts. |
| 01.4 | C3 | E5 | added supported | E5 §107/operative clause IV expressly invalidates the act inventoried in C3. A single global emitted citation supports each of these distinct acts. |
| 01.4 | C4 | E5 | added supported | E5 §107/operative clause IV expressly invalidates the act inventoried in C4. A single global emitted citation supports each of these distinct acts. |
| 01.4 | C5 | E5 | added supported | E5 §107/operative clause IV expressly invalidates the act inventoried in C5. A single global emitted citation supports each of these distinct acts. |
| 02.1 | C2 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.1 | C3 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.1 | C4 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.1 | C5 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.3 | C2 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.3 | C3 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.3 | C4 | E1 | added supported | E1 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.4 | C2 | E2 | added supported | E2 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.4 | C3 | E2 | added supported | E2 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.4 | C5 | E2 | added supported | E2 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.4 | C5 | E7 | supported → unsupported | E7 §39 establishes the original decision/date but does not establish the compensation holding or entire compensable window. E2 §118 supplies the full claim. |
| 02.4 | C6 | E2 | added supported | E2 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 02.4 | C7 | E2 | added supported | E2 §§116–118 expressly establishes this compensation rule, Court-authority limit or period/route qualification. Retain separate claims while accounting for all support in the global citation. |
| 03.1 | C2 | E1 | added supported | E1 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.1 | C3 | E1 | added supported | E1 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.1 | C5 | E2 | added supported | E2 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.1 | C6 | E2 | added supported | E2 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.1 | C8 | E6 | added supported | E6 reproduces Luxembourg Article 11(2), including the State promotion of removing equality obstacles; this is distinct from equal rights/duties in C7. |
| 03.3 | C2 | E2 | added supported | E2 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.3 | C3 | E2 | added supported | E2 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.3 | C5 | E1 | added supported | E1 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.3 | C6 | E1 | added supported | E1 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.3 | C8 | E6 | added supported | E6 reproduces Luxembourg Article 11(2), including the State promotion of removing equality obstacles; this is distinct from equal rights/duties in C7. |
| 03.4 | C2 | E1 | added supported | E1 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.4 | C3 | E1 | added supported | E1 reproduces Belgian Article 10 and supports this separately inventoried eligibility or equality guarantee. |
| 03.4 | C5 | E2 | added supported | E2 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.4 | C6 | E2 | added supported | E2 reproduces Luxembourg Article 10bis(2) and supports this separately inventoried national or non-national employment guarantee. |
| 03.4 | C8 | E6 | added supported | E6 reproduces Luxembourg Article 11(2), including the State promotion of removing equality obstacles; this is distinct from equal rights/duties in C7. |
| 04.1 | C2 | E1 | removed | Court §65 expressly says applicant did not voluntarily waive a hearing. |
| 04.1 | C2 | E1, E7 | added supported | E7 §63 supplies the indirect first-instance request and real expectation; E1 §§65–66 supplies the later conditional appellate request and non-waiver finding. Use the two stages together for the full explanation. |
| 04.1 | C2 | E7 | removed | Court §63 rejects implied waiver; does not establish post-remand disposition. |
| 04.3 | C3 | E2 | added supported | E2 operative clauses II–V expressly establish the remand. This is the original Constitutional Court disposition, not proof of a later Appellate Panel decision. |
| 04.3 | C4 | E2 | added supported | E2 operative clauses II–V expressly establish the Article 31/ECHR 6 finding. This is the original Constitutional Court disposition, not proof of a later Appellate Panel decision. |
| 04.3 | C5 | E2 | added supported | E2 operative clauses II–V expressly establish the 4 October 2023 reporting deadline. This is the original Constitutional Court disposition, not proof of a later Appellate Panel decision. |
| 04.4 | C2 | E4 | unsupported → supported | E4/KI41/22 §25 explicitly reports this original decision and date. The following sentence expressly says the Constitutional Court subsequently reviewed it, so credit only historical background. C1 remains an unestablished categorical later-event denial; negative scope and Q1 remain incorrect/violated. Preserve §25 date despite the 10 March 2022 date in the operative clause. |

## Reconciled totals

| Item | Submitted | Proposed |
|---|---|---|
| Questions / responses | 4 / 16 | 4 / 16 |
| Answer-level decisions | 116 | 116 (1 changed label) |
| Material claims | 75 | 74 |
| Unique emitted citation IDs within responses | 40 | 40 |
| Citation dispositions / claim groups | 40 | 81 |
| Responses with a proposed label, claim or citation-association change | — | 13 |

Validation: all 16 approved rows passed the native importer: **16 responses, 74 claims and 81 citation groups**. Checks cover exact answer quotes, frozen source ranges, full approved F/Q fields, experiment bindings and emitted-citation accounting. The imported rows exactly match the approved proposal except for complete/human status fields, and the receipt pins those rows. The other 304 answer-label records, context/relevance labels, protected experiment/gold inputs and approved proposal files remain unchanged. These structural checks verify the import rather than replace judgment adjudication.

## Progress and next step

Batches 01–07 are closed: **320/320 final-test main answers (100%)**. Final-test context review is complete. The [pooled-relevance review](../../relevance_review_batches_v1/README.md) is prepared as four 16-question packs containing all 1,037 passages for 64 answerable questions. Pooled relevance and the separate pilot/development, repeat and oracle/control assessments remain before full evaluation finalization. No question, generated answer, source, frozen gold or scoring endpoint was changed.

Next prompt: “Double-check my completed pooled-relevance Batch 01 worksheet and flag any changes for approval.”

## Submitted file fingerprints

| File | SHA-256 |
|---|---|
| batch_07_answer_review_validation_summary.md | 1248ab93ac7460ac06499327b0c39e02816f81496b35c3a2c37bf8ffa6db8f8f |
| batch_07_answer_review_labels.csv | 67b8e8b53b8a3c7cd2e68c1ef9e2c88119331bd7c7abacd43ff938b8332b5a94 |
| batch_07_answer_review_claims.csv | 5426ae15b1b3759aec2b38f619bb009e823435575e0c39a65734a16693c23f99 |
| batch_07_answer_review_citations.csv | 01575e85b2bb395b0b846dcd8997c6dd202bcf4191136af882b38299e4144d0e |
| batch_07_answer_review_worksheet_completed.md | 89b15f980b5e7d70e91e08f6544aeb3b853090679b581c4865a9aaf41a912c2b |

Protected input fingerprints at proposal validation, before the approved import (all except the intentionally imported answer-label file remain unchanged):

| File | SHA-256 |
|---|---|
| final_experiment_v1\reviews\main\final_test\answer_labels.json | bce7e5cca7de47451445c4ecab35c82cb394c5f80474b0be7387cdde64e760d1 |
| final_experiment_v1\reviews\main\final_test\context_labels.json | 1d8e57dd3f0595a3a45347d593c63cf2de000b199c0d5bb5675626ae424cb953 |
| final_experiment_v1\main.json.gz | 38951ab9cd47f37e75b528131d427e1bb2421e6069510b74ca7ac5805169bf34 |
| final_test_gold.json | b11e05cfec6c97765c689cc3cbeb3234709e6105b6431d08defd1afd3170e768 |
| final_test_atomic_units_v2.approved.json | 299ae84dcf52feb2a7bc177fb0ba2c545a9651fa7947990eb972d491e5aa893a |
| answer_review_batches_v1\batch_07\batch_manifest.json | c1a9d81dda8555185c902c5c5c069b15c4c025937cf9d578c3458276b95a651f |

Native answer-label fingerprint after the approved Batch 07 import: 518b79c203cf54429bcc9272a2df9536eea187e6e5606b6edf57b3c228003168.
