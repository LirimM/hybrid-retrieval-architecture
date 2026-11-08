# Batch 04 answer and citation review

Batch 04 is closed. The author approved the reconciled judgments, and the guarded importer applied all 64 records from the [approved worksheet](worksheet_proposed.md) and [bound label proposal](labels_proposed.json). The [import receipt](import_receipt.json) records 180 material claims and 221 citation groups. The approved worksheet and proposal retain their filenames and bytes to preserve receipt hashes. Context labels, frozen sources/gold, model settings, prompts and saved answers were unchanged.

The three CSVs agree with the completed worksheet on all 368 response-level decisions, 175 submitted claims and 177 citation dispositions. Of the 175 submitted quotes, 174 match exact saved-answer substrings. The remaining quote, 11.3 C6, starts with lowercase “in” where the saved answer has uppercase “In”; the proposal corrects that boundary. All 177 unique emitted citation IDs, counted within response, are accounted for.

Substantive judgments were checked independently against the saved responses, actual E passages and frozen adjusted-text references. A formatting match between files is not evidence that a legal judgment is correct. This pass did not introduce outside legal sources or regenerate answers.

The importer validated and applied the approved records against the frozen question, run and source bindings, exact quotes, source offsets, completed schema and citation accounting. This validation is structural, not an automated correctness judgment. Source-span provenance for correct claims includes the stated R references and their supporting frozen E passages.

## Approved judgments

1. **Required facts and qualifications (six changes).** 05.4 F3 becomes correct because the Article 31 violation is stated; the wrong paragraph and invalidated judgment stay separate false claims. 07.2 F2 becomes missing: the separately named KI136/24 sentence gives rejection but omits required unanimity. 09.4 F3 becomes missing because mixed law/fact is stated but absence of a hearing at both instances is not. 11.3 F3 becomes missing: a wrong remand assessment is described without stating the KI124/24 violation outcome. 10.2 Q1 becomes satisfied because its specific priority-category error does not assert a global property/tax rule. 11.3 Q1 becomes satisfied because no overall Article 31 non-violation or underlying entitlement is asserted; the separate-reasoning reminder guards that overclaim rather than penalizing every incomplete answer. The last two are approved rubric-scope judgments.
2. **Court findings versus allegations and comparator cases.** 05.4 E1 §67 reports the applicant allegations and quotes the Article 69(1) deadline; §§68–69 frame the assessment. It supports the deadline (C3), not the applied notification/lost-opportunity findings (C1/C2). 08.1 E3 §120 records the applicant two-postponement assertion, not an independently verified Court finding; the approved labels are not_established/unsupported for C3. 02.4 E4 concerns non-use in earlier comparator judgments, while actual KI190/22 non-use is in E3/E5. 15.1 E4 and 15.4 E3/E4 report allegations, not the Court competence finding. 15.4 E6 directly quotes the Supreme Court allocation and supports C4.
3. **Hearing stage matters.** 09.3 E4 §54 explicitly records no express first-instance request, alongside an indirect reference to hearings. Credit the answer explicitly linked report of that first-instance passage; do not read it as denying the later conditional appellate request or credit F2. 09.3 mixed fact/law classification is source-correct under KI41/22 §80 but ungrounded in E5, which is the preceding Agimi comparator discussion. In 09.4 retain the wrong broad no-request premise, but separate the true general non-waiver rule. 09.2 has a source-correct high-level mixed-fact/law hearing conclusion; its KI115/24 factual explanation remains incorrect and its supplied passages do not ground the two target judgments.
4. **Separate disposal from an invented explanation.** 07.2 gives a correct KI136/24 interim-rejection point, despite its wrong property-case narrative and an ungrounding KI185/21 citation. In 08.3 credit the bare refusal of a hearing and the Rules 44/45 basis under frozen KI237/24 §§122–125, while retaining the unestablished fourth-instance causal explanation and the wrong no-subject interim rationale. Its supplied passages omit the actual disposal, so the newly separated correct claims remain ungrounded.
5. **Statutory actor and source identity.** KI159/25 §138 really does give PAK exclusive administrative authority over the listed socially-owned enterprises/assets; credit 11.1 C3. Separately retain the answer erroneous attribution to Article 5 of Law 06/L-086: §§135–138 distinguishes that SCSC jurisdiction law from Article 5 of Law 04/L-034 on PAK. In 11.1, E1 supplies Stone Castle status/jurisdiction/no court-established-by-law violation, while E2/E3 supplies the separate inadequate-reasons finding and invalidation/remand. In 11.3, E2 expressly supports the general constitutional-referral rule independently of the unsupported claim that KI159/25 cited KI207/19. In 11.4, Article 224 appears in E3/E6, not E7.
6. **Keep original proceedings separate from post-remand facts.** The original mootness dismissal and lack of review in 14.1/14.3 remain source-correct as historical background only; neither establishes what happened after remand. All submitted negative scope/qualification decisions remain unchanged. In 14.3, source §46 records receipt on 28 May 2025 and detention expiry on 23 May, so the claimed receipt date is incorrect. Separate the true expiry-before-receipt point. In 14.4, E3 frames an issue for assessment; E1/E2 gives the actual initial judicial-review finding. The incorrect Supreme-versus-Constitutional-Court attribution remains.
7. **Do not certify external unknowns.** The later Supreme Court self-designation in 15.3 is not established by the corpus, rather than disproved by the earlier statutory allocation. The Dutch statute-title assertion in 16.4 is not established by the frozen constitutional text; this corpus-relative pass does not use an external statute to certify a contradiction. The unverified 14-day limit and exceptions remain not_established. No external event or legal rule is declared nonexistent.
8. **Complete distinct claims and citation associations.** Separate France Article 66 detention and judicial-authority guarantees consistently across answers. Split the 11.1 reasoning finding from its distinct remedy. Merge repeated 10.2 priority/category and active-tax-case assertions. Associate emitted passages with every distinct claim they actually support; use a joint group for complementary calculation/finding passages in 01.1. Grounding can use a supplied but un-emitted passage, but citation credit cannot invent an emission (for example Germany E3 in 13.1/13.3).

## Confirmed judgments retained

- The three substantive Italian/German answers keep their original qualification failure: they omit the Article 10(2) reservation required for the German recourse statement. Their Article 24 defence/indigence facts remain source-correct and grounded.
- In 06.3/06.4, the link between Article 29/33 violations and Article 31 is the applicant allegation in §83; it is not an additional Court finding. The declaratory Article 31 finding and continued force of the Supreme Court judgment are confirmed by §81 and operative clause III.
- The 55-day figure in 01.3 is credited as the Supreme Court reported calculation (§29), not an independently recomputed calendar interval. Its supplied source is E7, not E2. The full answer supplies nonresponse/5 April context for its imprecisely named fifteen-day appeal period; do not erase that context when grading the sequence.
- A source-correct claim may remain ungrounded, and a fully covered fact set can still have a separate false or unestablished extra claim. No question-level coverage table is treated as full semantic success.

## Answer-level label changes

| Response | Item | Submitted | Imported | Reason |
|---|---|---|---|---|
| 05.4 | F3 | contradicted | correct | The answer expressly links the lost procedural opportunity to an Article 31 violation. The approved fact does not require a paragraph number. Its wrong paragraph and wrong invalidated judgment remain separately incorrect C4/C5. |
| 07.2 | F2 | contradicted | missing | The answer gives rejection of the interim request, consistent with R2, but omits unanimity required by this composite fact. Its preceding property-case account remains incorrect under F1 and C1–C3. |
| 09.4 | F3 | correct | missing | The answer says the Appellate Panel considered mixed fact/law, but does not state that neither instance held a hearing. The approved composite fact requires both components. |
| 10.2 | Q1 | violated | satisfied | The answer gives an incorrect priority-category explanation for KI64/23, scored in F5 and C2. It does not assert a general rule that property cases are slow or all tax cases timely, or decide underlying tax/property merits. |
| 11.3 | F3 | contradicted | missing | The answer describes an assessment of a wrong remand question but gives no Article 31 court-established-by-law violation finding in KI124/24. It does not expressly give the opposite outcome for this particular fact. |
| 11.3 | Q1 | violated | satisfied | The answer does not call KI159/25 an overall Article 31 non-violation or decide the underlying entitlement. The separate-reasoning reminder prevents that overclaim; no overall non-violation is asserted here. Its wrong jurisdiction account remains in F4–F6 omissions and C10. |

## Complete claim-change index

Claim IDs are retained where possible; gaps after merged claims are intentional. All quotes in the approved worksheet are exact saved-answer substrings. The following lists every changed claim boundary, scope, source reference, correctness or grounding association.

| Response | Claim | Approved change | Reason |
|---|---|---|---|
| 01.3 | C2 | source references; supporting E passages | E7 §29 expressly reports the Supreme Court use of the termination-notice date. E6 instead gives the later Court correction. |
| 01.3 | C3 | claim scope; source references; supporting E passages | E7 §29 quotes the Supreme Court 55-day figure. The answer reports that calculation; this does not independently certify the calendar difference. E2 does not contain the count. |
| 01.3 | C5 | supporting E passages | E3 §61 gives the 5 April response deadline. E6 gives sequencing but omits that exact date. |
| 01.3 | C6 | supporting E passages | E6 §§64–65 establishes the KI121/24 violation. E1 opens with the KI38/23 comparator finding and then states what remains to be assessed in KI121/24. |
| 02.3 | C3 | source references | KI190/22 §§92–93 confirms the lower-court divergence/legal-uncertainty consequence. The supplied E3 §66 states the analogous KI18/24 conclusion and does not establish this applied KI190/22 finding. |
| 02.4 | C2 | supporting E passages | E3 §§89–90 identifies the Joint Panel and finds its non-use in KI190/22; E5 §94 confirms non-use. E4 §83 discusses non-use in earlier KI87/18 and KI35/18, not this case. |
| 02.4 | C3 | source references; supporting E passages | E3 §89 gives competence/composition; E2 (KI18/24 §64) quotes the generally applicable statutory request mechanism. E4 does not give these Joint Panel powers. |
| 03.1 | C2 | supporting E passages | E2 starts with §98(ii), giving the requested translation rule. E7 stops at §98(i), before this rule. |
| 03.4 | C2 | supporting E passages | E1 §97 states the judicial official-language-choice duty. E7 concerns the central-institution rule and ends before the judicial duty. |
| 03.4 | C3 | supporting E passages | E2 §§98–100 expressly states the request condition for chosen-language proceedings/documents. |
| 05.4 | C1 | grounding supported → unsupported; supporting E passages | R1 §§86–89 confirms the failure. Supplied E1 §67 reports the applicant allegation and §68 frames the issue; it does not establish the Court final finding. |
| 05.4 | C2 | grounding supported → unsupported; supporting E passages | R1 §§86–88 establishes the lost opportunity. E1 introduces the applicant allegation and legal framework, without the Court applied finding. |
| 05.4 | C3 | source not_established → correct; source references; grounding unsupported → supported; supporting E passages | E1 §67 quotes Article 69(1): the application must be filed before closing written appellate procedures. This is expressly established, not an invented deadline. |
| 07.2 | C4 | source incorrect → correct | KI136/24 R1 §102 treats interim review as unnecessary after admissibility and the constitutional finding; R2 rejects the application. The final sentence separately names KI136/24 and preserves that disposal, despite the wrong property-case account preceding it. The supplied E4 belongs to KI185/21, so grounding remains unsupported. |
| 08.1 | C3 | source correct → not_established; grounding supported → unsupported; supporting E passages | E3 §120 records what the applicant states about two postponements. The frozen text repeats that assertion in §44, without independently certifying both decisions. The answer turns the reported assertion into an established Court-noted factual basis. |
| 08.3 | C3 | quote boundary; claim scope | KI237/24 §§121–122 gives subsidiarity/execution of the criminal sanction. The automatic no-subject rationale is supplied from KI196/21/KI185/21, not this case. |
| 08.3 | C5 | quote boundary; claim scope; source not_established → correct; source references | R1 §125/R2 clause IV confirms the hearing rejection. The extra fourth-instance causal explanation is separately retained in C6. No supplied passage establishes this Constitutional Court hearing disposal. |
| 08.3 | C6 | Added distinct claim | R1 §125 instead gives the sufficiency of the case file as the reason. The general fourth-instance rule in E4 does not establish this causal explanation. |
| 08.3 | C7 | Added distinct claim | R1 §122 expressly gives these Rules. The supplied KI237/24 excerpts stop before this disposal; the other interim excerpts concern different cases/Rules. |
| 09.2 | C1 | source incorrect → correct; source references | Both KI202/25 R1 §§70–72 and KI41/22 R3 §80 classify the issues as factual/legal and require a hearing. This separable high-level conclusion is correct; C2/C3 retain the incorrect KI115/24 factual explanation. Supplied passages all belong to KI115/24 and do not ground the two target findings. |
| 09.3 | C1 | quote boundary; claim scope; source incorrect → correct; source references; grounding unsupported → supported; supporting E passages | E4 §54 explicitly says this about the first-instance response. This does not assert a waiver or absence of the later conditional appellate request, and does not earn F2 credit. Preserve the answer explicit E4 pointer when interpreting this reported procedural fact. |
| 09.3 | C2 | source not_established → correct | KI41/22 R3 §80(iii) confirms the current case mixed fact/law classification. E5 is the preceding §52 Agimi-comparator discussion and §53 general test; it cannot establish that applied classification for KI41/22. Grounding and its E5 citation remain unsupported. |
| 09.4 | C3 | quote boundary; claim scope | R2 §§65–68 records the conditional appellate request, contrary to this broad premise. The separate non-waiver principle is preserved in C6. |
| 09.4 | C6 | Added distinct claim | E2 §52 states the general non-waiver rule and E4 §58 applies it to absence of an express first-instance request. This does not make the incorrect no-appellate-request premise true. Neither E2 nor E4 was emitted as a citation, so no citation is added. |
| 10.2 | C1 | supporting E passages | E1 contains the actual KI73/24 findings on activity, case importance and reasonable time. E5 is procedural history/general non-violation and E7 the general test, not the specific rationale or finding attributed here. |
| 10.2 | C3 | supporting E passages | E1 contains the actual KI73/24 findings on activity, case importance and reasonable time. E5 is procedural history/general non-violation and E7 the general test, not the specific rationale or finding attributed here. |
| 10.2 | C4 | supporting E passages | E1 contains the actual KI73/24 findings on activity, case importance and reasonable time. E5 is procedural history/general non-violation and E7 the general test, not the specific rationale or finding attributed here. |
| 10.2 | C5 | Removed / merged | Merged repeated assertion or excluded evidence/knowledge-scope statement; see the grouped notes. |
| 10.2 | C6 | Removed / merged | Merged repeated assertion or excluded evidence/knowledge-scope statement; see the grouped notes. |
| 11.1 | C3 | source not_established → correct; grounding unsupported → supported; supporting E passages | R2 §138/E1 expressly gives PAK exclusive administrative authority over the listed socially-owned enterprises/assets. The separate mistaken statutory attribution is retained in C8. |
| 11.1 | C4 | supporting E passages | E1 §§139–140 supplies the Stone Castle status, competent regular courts and issue-specific non-violation. E2 is the separate reasoning finding and E3 the operative Article 31 violation/remedy. |
| 11.1 | C5 | supporting E passages | E1 §§139–140 supplies the Stone Castle status, competent regular courts and issue-specific non-violation. E2 is the separate reasoning finding and E3 the operative Article 31 violation/remedy. |
| 11.1 | C6 | supporting E passages | E1 §§139–140 supplies the Stone Castle status, competent regular courts and issue-specific non-violation. E2 is the separate reasoning finding and E3 the operative Article 31 violation/remedy. |
| 11.1 | C7 | quote boundary; claim scope; source references; supporting E passages | E2 §145 expressly establishes the separate reasoning finding. The distinct invalidation/remand is retained in C9. |
| 11.1 | C8 | Added distinct claim | R2 §§135–138 distinguishes SCSC jurisdiction under Law 06/L-086 from PAK administrative authority under Article 5 of Law 04/L-034. The answer merges the two statutory criteria. |
| 11.1 | C9 | Added distinct claim | E2 §147 and E3 operative clauses III–IV directly establish this distinct remedy. |
| 11.3 | C6 | quote boundary | Capitalization corrected to the exact saved answer substring. This changes no source-correctness or grounding judgment. |
| 11.3 | C9 | quote boundary; claim scope; source references; grounding unsupported → supported; supporting E passages | E2 (KI185/21 §269, quoting KI207/19) expressly states this general rule, independently of the incorrect claim that KI159/25 cited that precedent. Expanding the quote inventories its already stated alternative interpretation/direct-application and doubt clauses as one complete rule. |
| 11.4 | C2 | source references; supporting E passages | E3 (KI121/23 §§80–81) and E6 (§96) discuss Article 224 and Supreme Court revision powers. E7 (KI171/24 §§64–66) discusses constitutional interpretation and Article 211 admissibility, not Article 224. |
| 12.2 | C2 | quote boundary; claim scope | R1/E2 states this prohibition. The separate judicial safeguard is inventoried in C3, consistently with 12.4. |
| 12.2 | C3 | Added distinct claim | R1/E2 gives this distinct judicial guarantee. |
| 14.1 | C2 | supporting E passages | Credit only the original mootness disposition recorded in E2 §46. E1 records failure to obtain review but does not state mootness. This historical background does not establish the post-remand answer in C1. |
| 14.3 | C2 | supporting E passages | E6 §46 records the original 28 May 2025 mootness dismissal. E1/E4 does not state this disposition, and it is not proof of a later post-remand event. |
| 14.3 | C3 | quote boundary; claim scope; source correct → incorrect; source references; grounding supported → unsupported; supporting E passages | E6 §46 says the Supreme Court received the request on 28 May 2025. Detention expired on 23 May; the answer conflates the dates. |
| 14.3 | C4 | supporting E passages | E1 §50 directly gives this conclusion about the original unreviewed decisions. E6 §47 frames the question to be assessed. Historical correctness does not establish a post-remand outcome. |
| 14.3 | C5 | Added distinct claim | E6 §§46–47 establishes expiry on 23 May and original receipt on 28 May. This does not establish any new post-remand action. |
| 14.4 | C3 | supporting E passages | E1 §52/E2 §§48–50 establishes the initial denial of review. E3 §47 states an issue for assessment, not the Court finding. The incorrect Supreme-versus-Constitutional-Court attribution in C2 is retained. |
| 15.1 | C2 | supporting E passages | E8 §65 gives the Court actual finding and statutory allocation. E4 is the earlier summary of the applicant allegation and the issue to be assessed. |
| 15.1 | C3 | supporting E passages | E8 §65 gives the Court actual finding and statutory allocation. E4 is the earlier summary of the applicant allegation and the issue to be assessed. |
| 15.1 | C4 | supporting E passages | E8 §65 gives the Court actual finding and statutory allocation. E4 is the earlier summary of the applicant allegation and the issue to be assessed. |
| 15.3 | C2 | source incorrect → not_established | This is an asserted later self-designation by the Supreme Court. The frozen corpus establishes a statutory competence and the earlier Court of Appeals error, not what the Supreme Court later did; absence of a recorded later act does not prove it false. |
| 15.4 | C2 | supporting E passages | E1 §65 and E6 §64 give the Court conclusion. E3/E4 are the applicant allegations and cannot establish the attributed holding. |
| 15.4 | C3 | source references; supporting E passages | E2 §58 explicitly records publication on 10 February and entry into force on 25 February 2022. E3 does not contain the entry date. |
| 15.4 | C4 | supporting E passages | E6 §62 directly quotes Article 13(7) assigning conflicts to the Supreme Court; E1 §65 applies it. E2/E3 earlier reports do not supply the final applied holding. |
| 16.4 | C1 | source incorrect → not_established | The frozen Dutch constitutional excerpt does not establish the English/Dutch title identity of the criminal-procedure statute. No external statute was introduced into this corpus-relative scoring pass, so classify the title assertion as not established rather than certify a contradiction from outside the frozen evidence. |

## Complete citation-change index

The same emitted ID may support more than one distinct claim. A citation disposition may move when a supplied passage supports a different inventoried claim; the original answer itself is unchanged.

| Response | Claim | Emitted IDs | Approved disposition | Reason |
|---|---|---|---|---|
| 01.1 | C2 | E2 | removed | E2 directly establishes the claim in this response-specific retrieved evidence. |
| 01.1 | C2 | E2, E3, E6 | added supported | The background calculation and final Court assessment jointly establish that using the termination-receipt date was erroneous. |
| 01.1 | C2 | E3 | removed | E3 directly establishes the claim in this response-specific retrieved evidence. |
| 01.1 | C2 | E6 | removed | E6 directly establishes the claim in this response-specific retrieved evidence. |
| 01.1 | C3 | E7 | unsupported → supported | E7 §26 explicitly records the employer 15-day response period under Article 78(2); this is the same period stated in C3. |
| 01.3 | C1 | E2 | added supported | E2 §26 expressly records KIB nonresponse within its statutory 15-day period. |
| 01.3 | C3 | E2 | removed | E2 directly establishes the claim in this response-specific retrieved evidence. |
| 01.3 | C3 | E7 | added supported | E7 §29 expressly quotes the Supreme Court 55-day calculation. |
| 01.3 | C4 | E6 | added supported | E6 §62 gives the correct 15-day employer-response / subsequent 30-day sequence. The full answer sentence supplies the nonresponse context, despite calling the period an appeal period. |
| 01.3 | C6 | E1 | supported → unsupported | The finding at the start of E1 belongs to the KI38/23 comparator. The following KI121/24 paragraphs state the issue and Supreme Court position, not the Constitutional Court final finding. |
| 01.3 | C6 | E6 | added supported | E6 §§64–65 gives the intended KI121/24 access-to-court finding. |
| 02.3 | C5 | E3 | added supported | E3 §64 quotes the Joint Panel general statutory powers/composition. This general rule is distinct from a case-specific finding of non-use. |
| 02.3 | C6 | E3 | added supported | E3 §64 quotes the Joint Panel general statutory powers/composition. This general rule is distinct from a case-specific finding of non-use. |
| 02.4 | C2 | E4 | supported → unsupported | E4 §83 attributes non-use to the earlier KI87/18 and KI35/18 comparators, not KI190/22. |
| 02.4 | C2 | E5 | added supported | E5 §94 explicitly finds that the existing mechanism was not used in KI190/22. |
| 03.3 | C2 | E2 | added supported | This emitted passage expressly supplies the distinct statutory language/interpretation rule stated in this claim. |
| 03.3 | C2 | E5 | added supported | This emitted passage expressly supplies the distinct statutory language/interpretation rule stated in this claim. |
| 03.3 | C4 | E7 | added supported | This emitted passage expressly supplies the distinct statutory language/interpretation rule stated in this claim. |
| 03.3 | C5 | E7 | added supported | This emitted passage expressly supplies the distinct statutory language/interpretation rule stated in this claim. |
| 03.3 | C6 | E7 | added supported | This emitted passage expressly supplies the distinct statutory language/interpretation rule stated in this claim. |
| 03.4 | C1 | E7 | added supported | E7 §77 gives the central-institution communication/service/document right under Article 4(2). |
| 03.4 | C2 | E1 | added supported | E1 §97 expressly gives the distinct judicial official-language-choice duty. |
| 03.4 | C2 | E7 | removed | E7 directly establishes the claim in this response-specific retrieved evidence. |
| 04.2 | C2 | E1 | added supported | E1 explicitly states that the challenged Supreme Court judgment did not violate Article 54. |
| 04.3 | C2 | E4 | added supported | E4 explicitly states that the challenged Supreme Court judgment did not violate Article 54. |
| 05.2 | C2 | E1 | added supported | E1 §86 expressly finds that non-notification prevented the applicant from requesting a hearing. |
| 05.4 | C1 | E1 | removed | E1 directly establishes the claim in this response-specific retrieved evidence. |
| 05.4 | C3 | E1 | added supported | E1 directly quotes the exact statutory filing deadline. Associate this globally emitted citation with that supported claim. |
| 06.3 | C3 | E1 | added supported | E1 operative clause III expressly keeps the Supreme Court judgment in force. |
| 06.4 | C4 | E1 | added supported | This passage expressly gives the declaratory nature of the Article 31 finding and/or the continued force of the judgment, as stated in this distinct claim. |
| 06.4 | C4 | E2 | added supported | This passage expressly gives the declaratory nature of the Article 31 finding and/or the continued force of the judgment, as stated in this distinct claim. |
| 06.4 | C5 | E2 | added supported | This passage expressly gives the declaratory nature of the Article 31 finding and/or the continued force of the judgment, as stated in this distinct claim. |
| 07.1 | C2 | E1 | added supported | E1 §§101–102 directly states this distinct language/constitutional/interim-measure point. |
| 07.1 | C3 | E1 | added supported | E1 §§101–102 directly states this distinct language/constitutional/interim-measure point. |
| 07.1 | C5 | E1 | added supported | E1 §§101–102 directly states this distinct language/constitutional/interim-measure point. |
| 07.3 | C2 | E1 | added supported | E1 §§101–102 expressly states the waiver condition and the reason why interim review was unnecessary. |
| 07.3 | C3 | E1 | added supported | E1 §§101–102 expressly states the waiver condition and the reason why interim review was unnecessary. |
| 08.1 | C2 | E4 | added supported | E4 expressly gives the subsidiarity/execution limit or Article 20 written-record basis, respectively. |
| 08.1 | C3 | E3 | supported → unsupported | E3 attributes the two-postponement assertion to the applicant; it does not establish it as a verified Court finding. |
| 08.1 | C4 | E4 | added supported | E4 expressly gives the subsidiarity/execution limit or Article 20 written-record basis, respectively. |
| 08.4 | C2 | E1 | added supported | E1 §§122–125 expressly gives the Rules 44/45 rejection, the KI146/22 citation and the Article 20(2) written-record basis. |
| 08.4 | C3 | E1 | added supported | E1 §§122–125 expressly gives the Rules 44/45 rejection, the KI146/22 citation and the Article 20(2) written-record basis. |
| 08.4 | C4 | E1 | added supported | E1 §§122–125 expressly gives the Rules 44/45 rejection, the KI146/22 citation and the Article 20(2) written-record basis. |
| 09.3 | C1 | E4 | unsupported → supported | E4 §54 expressly records no express first-instance hearing request; it also preserves the indirect request and is not an appellate-waiver finding. |
| 10.2 | C1 | E7 | supported → unsupported | E7 §96 gives the general reasonable-time criteria and complexity test, not the KI73/24 outcome. |
| 10.2 | C3 | E1 | added supported | E1 expressly supplies the KI73/24 specific priority-category or active-management finding. |
| 10.2 | C3 | E5 | supported → unsupported | E5 gives appointments, procedural history and overall Article 31 non-violation, not the specific special-care/TV-tax assessment. |
| 10.2 | C4 | E1 | added supported | E1 expressly supplies the KI73/24 specific priority-category or active-management finding. |
| 11.1 | C1 | E2 | removed | E2 directly establishes the claim in this response-specific retrieved evidence. |
| 11.1 | C3 | E1 | added supported | E1 §§138–140 directly supplies this distinct PAK/status/jurisdiction/issue-specific finding. |
| 11.1 | C4 | E1 | added supported | E1 §§138–140 directly supplies this distinct PAK/status/jurisdiction/issue-specific finding. |
| 11.1 | C4 | E3 | removed | E3 directly establishes the claim in this response-specific retrieved evidence. |
| 11.1 | C5 | E1 | added supported | E1 §§138–140 directly supplies this distinct PAK/status/jurisdiction/issue-specific finding. |
| 11.1 | C6 | E1 | added supported | E1 §§138–140 directly supplies this distinct PAK/status/jurisdiction/issue-specific finding. |
| 11.1 | C7 | E2 | added supported | E2 §145 expressly gives the Article 31 insufficient-reasons finding. |
| 11.1 | C9 | E2 | added supported | E2 §147 gives invalidation and remand. |
| 11.1 | C9 | E3 | added supported | E3 operative clauses III–IV give invalidation and remand. |
| 11.4 | C1 | E6 | removed | E6 does not establish the whole associated claim for the correct case, actor, or outcome (even if topically related). |
| 11.4 | C2 | E6 | added supported | E6 §96 applies Article 224(2) to Supreme Court powers in revision proceedings. |
| 11.4 | C2 | E7 | supported → unsupported | E7 contains Article 211 and constitutional interpretation, not the claimed Article 224 rule. |
| 12.2 | C3 | E2 | added supported | E2 supplies the separate judicial-authority safeguard as well as the detention prohibition. |
| 12.4 | C2 | E1 | added supported | E1 Article 66 expressly gives the distinct judicial safeguard. |
| 13.1 | C2 | E1 | added supported | E1 Italian Article 24 expressly states this separate defence/indigent-person guarantee. |
| 13.1 | C3 | E1 | added supported | E1 Italian Article 24 expressly states this separate defence/indigent-person guarantee. |
| 13.3 | C2 | E1 | added supported | E1 Italian Article 24 expressly states this separate defence/indigent-person guarantee. |
| 13.3 | C3 | E1 | added supported | E1 Italian Article 24 expressly states this separate defence/indigent-person guarantee. |
| 14.1 | C2 | E1 | supported → unsupported | E1 records the lack of review, not the particular mootness dismissal. The direct original-dismissal account is E2 §46. |
| 14.3 | C2 | E1 | removed | E1 directly establishes the claim in this response-specific retrieved evidence. |
| 14.3 | C2 | E4 | supported → unsupported | E4 describes general review rights and the original detention period, not the mootness disposal. |
| 14.3 | C2 | E6 | added supported | E6 §46 directly reports the original mootness dismissal. |
| 14.3 | C4 | E1 | added supported | E1 §50 expressly says possible flaws/violations remained unaddressed in the original proceedings. |
| 14.3 | C4 | E6 | removed | E6 directly establishes the claim in this response-specific retrieved evidence. |
| 14.3 | C5 | E6 | added supported | E6 §46 gives expiry before receipt of the original request. |
| 14.4 | C3 | E3 | supported → unsupported | E3 gives the initial dismissal and frames the issue. It stops before the finding that this infringed the judicial-review right. |
| 15.1 | C2 | E4 | supported → unsupported | E4 frames the applicant allegation; E8 §65 supplies the Court conclusion. |
| 15.1 | C3 | E8 | added supported | E8 §65 identifies Article 13(7), the required Supreme Court reference and the Court finding about competence. |
| 15.1 | C4 | E8 | added supported | E8 §65 identifies Article 13(7), the required Supreme Court reference and the Court finding about competence. |
| 15.4 | C2 | E3 | supported → unsupported | This passage presents applicant allegations/history, not the Court finding that the Court of Appeals exceeded its competence. |
| 15.4 | C2 | E4 | supported → unsupported | This passage presents applicant allegations/history, not the Court finding that the Court of Appeals exceeded its competence. |
| 15.4 | C4 | E1 | added supported | E1 §65 expressly identifies the required Supreme Court reference under Article 13(7). |
| 15.4 | C4 | E6 | unsupported → supported | E6 §62 directly quotes the Supreme Court jurisdiction rule and §64 applies it. |

## Reconciled totals

| Item | Submitted | Imported |
|---|---:|---:|
| Questions / responses | 16 / 64 | 16 / 64 |
| Answer-level decisions | 368 | 368 (6 changed labels) |
| Material claims | 175 | 180 |
| Unique emitted citation IDs within responses | 177 | 177 |
| Citation dispositions / claim associations | 177 | 221 |

37 responses have approved label, claim boundary/scope/reference, grounding or citation-association changes. Full list: 01.1, 01.3, 02.3, 02.4, 03.1, 03.3, 03.4, 04.2, 04.3, 05.2, 05.4, 06.3, 06.4, 07.1, 07.2, 07.3, 08.1, 08.3, 08.4, 09.2, 09.3, 09.4, 10.2, 11.1, 11.3, 11.4, 12.2, 12.4, 13.1, 13.3, 14.1, 14.3, 14.4, 15.1, 15.3, 15.4, 16.4. Other judgments are retained.

All 64 native records are complete after author approval; the archival proposal remains unchanged so its receipt binding stays valid. No system identities or partial system rankings were used in this reconciliation.

## Progress and next step

Batches 01–04 are closed: 176/320 final-test answers are adjudicated (55%). Batches 05–06 are prepared as [one combined review package](../batch_05_06/review_guide.md): 32 questions and 128 responses, with one worksheet. Approval and import would reach 304/320 (95%), leaving Batch 07 with four questions and 16 responses. Final-test context review is complete. Pooled relevance and remaining split-specific answer/repeat/control scoring are separate.

Next prompt: “Double-check my completed combined Batch 05–06 answer and citation worksheet and flag any changes for approval.”

## Submitted file fingerprints

| File | SHA-256 |
|---|---|
| `batch_04_answer_review_worksheet_completed.md` | `ac05de0618071d1e7604ee576c8c55970b6ff12fafb1215b7bd2f9f3fa4d9f25` |
| `batch_04_answer_review_claims.csv` | `8dea51d739d09a7c7e3f5ea6bb7034e6c6df446da3ae339065f3e133ba7b0979` |
| `batch_04_answer_review_labels.csv` | `58e42017b33cc1770ad54f24b67fb898df4d3d09e01fdeb020280e07f033349c` |
| `batch_04_answer_review_citations.csv` | `03ae9a43e37eea07737edf370a07479295ab6806c97d242b090dab30f50232f5` |
| `batch_04_answer_review_validation_summary.md` | `1d04801103455597d75b745ebdd9d13a03341f98c9510cbd812a5c8497295611` |

Interpretation follows the existing [evaluation supplement](../../evaluation_supplement_v1.md), [batch guide](review_guide.md) and [approved calibration handoff](handoff.md). No protocol or frozen reference was amended.
