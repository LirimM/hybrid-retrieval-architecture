# Batch 01 pooled-relevance reconciliation

Status: approved and closed. **251 grades retained; all three changes accepted (2 to 1).** All 254 reconciled judgments are imported. See the [closeout](closeout.md) and [import receipt](import_receipt.json). The approved proposal and worksheet retain their original preapproval flags as bound snapshots.

The submitted worksheet and CSV agree on all 254 grades and reasons, and all question, passage, document, page and character-range identities match the bound manifest. This verifies transfer integrity; the substantive recommendations below come from checking passages against the question and approved reference facts under the unchanged 0/1/2 rubric.

The submitted notes describe the completed grades as proposals created from the blank template. They are preserved as review input, without treating their internal agreement as a second independent annotation.

## Approval sheet

| Passage | Question | Submitted | Proposed | Source and reason |
|---|---|---:|---:|---|
| 07.P04 | FT-B3-07 | 2 | 1 | KI121/24, PDF p.11, End of section 52, then 53-54. The preceding page expressly identifies KI38/23. The first sentence on p.11 finishes that precedent account. Section 53 then says the Court will assess the present claim, and section 54 records the challenged Supreme Court approach. Neither supplies the current constitutional conclusion. |
| 10.P02 | FT-B2-02 | 2 | 1 | KI121/24, PDF p.4, 23-25. Section 24 reports the Basic Court outcome and a general assertion of timeliness. It does not establish a full requested timing fact or the Constitutional Court's correction. Section 25 records the continuing opposing appeal. Retain this as useful history rather than direct support. |
| 10.P09 | FT-B2-02 | 2 | 1 | KI121/24, PDF p.11, End of section 52, then 53-54. This is exactly the same saved passage as 07.P04, paired with a different question. The preceding page identifies KI38/23, while sections 53-54 return to the current unresolved assessment. The same scope correction applies to this KI121/24 question. |

07.P04 and 10.P09 have the same source interval and text hash. They remain separate judgments because relevance is question-specific, but the same precedent-attribution defect affects both.

### Why 10.P06 stays at 2

Unlike 10.P02, section 26 expressly supplies the fifteen-day employer-response rule under Article 78(2) and the follow-up thirty-day filing period. That directly supports a requested statutory timing fact. A passage need not give every fact or the final constitutional holding to earn 2; the critical distinction is whether it establishes a requested fact for the correct actor and stage.

## Exact evidence for the three proposals

The source context on pp.10-11 is used only to identify which case section 52 describes. Missing context is not added to the graded P passage.

Scope check from KI121/24 section 52 to section 54:

>  52. Furthermore, the Court recalls that in his Referral the Applicant also refers to case KI38/23 as similar in legal and factual circumstances to his case, in which the Court found a violation of the right of access to court as an integral part of the right to a fair and impartial trial, guaranteed by paragraph 1 of Article 31 of the Constitution in conjunction with paragraph 1 of Article 6 of the ECHR. The Court notes that the circumstances of case KI38/23 pertained to an employment dispute. According to the clarifications provided in the Judgment: (i) the Applicant had concluded a fixed -term employment contract with the Kosovo Insurance Bureau (KIB), namely from 1 November 2015 to 31 October 2016; (ii) in February 2016, KIB adopted Decision [no. 331/16], by which the Applicant’s employment contract was terminated, a decision he was notified of on 10 March 2016; and (iii) the Applicant, on 22 March 2016, filed an appeal with the bodies of KIB, but received no reply, and as a result, on 5 May 2016, filed a statement of claim with the Basic Court in Prishtina. The latter approved his statement of claim and annulled in its entirety Decision [no. 331/16] of KIB, a decision which was upheld by the Court of Appeals following the appeal of KIB. However, the Supreme Court, acting upon KIB’s request for revision, by the challenged Decision, modified the Judgments of the lower instances, finding that the statement of claim of the Applicant had been filed outside the thirty (30) day deadline provided by Article 79 (Protection of an Employee by the Court ) of Law No. 03/L -212 on Labour. The Court noted that the Applicant submitted the statement of claim to the Basic Court on the thirtieth (30th) calendar day, namely on 5 May 2016, namely after the expiry of the fifteen (15) day deadline for receiving a response to the appeal submitted on 22 March 2016 to the bodies of KIB, which deadline would legally expire on 5 April 2016. From that date, in the view of the Court, the Applicant had a further thirty (30) day deadline at his disposal, namely until 5 May 2016, to submit the statement of claim to the Basic Court against the decision of the employer, which he did, in full compliance with the deadlines set out in the provisions of Articles 78 (Protection of Employees’ Rights ) and 79 (Protection of an 11 Employee by the Court) of Law No. 03/L -212 on Labour. The Court, after applying the relevant principles related to the right of access to court, found that by modifying the judgments of the lower instance courts which were in the Applicant’s favour, based on an incorrect calculation of deadlines set by the Law on Labour , the Supreme Court denied him the right of access to justice and an effective resolution of the dispute. 53. Consequently, based on the circumstances of the present case and the allegation raised by the Applicant, the Court will assess whether the interpretation of Articles 78 and 79 of the Law on Labour by the Supreme Court, which resulted in the rejection of t he statement of claim as out of time, (i) denied the Applicant the right of access to court and consequently (ii) prevented him from having his case reviewed on the merits. (ii) Application of abovementioned principles to the circumstances of the present case 54. The Court first notes that the decision of KIB on the termination of the employment relationship of the Applicant resulted in the initiation of a claim 

### 07.P04: proposed 1

Source: case_ki121_24, PDF p.11, normalized range [32618,34753); text SHA-256 `47dffd61eb56f4b5eb6cecaaf79c3c6e3fe8fd602b9aeec3b6603174c9df492e`.

The preceding page expressly identifies KI38/23. The first sentence on p.11 finishes that precedent account. Section 53 then says the Court will assess the present claim, and section 54 records the challenged Supreme Court approach. Neither supplies the current constitutional conclusion.

>  11 Employee by the Court) of Law No. 03/L -212 on Labour. The Court, after applying the relevant principles related to the right of access to court, found that by modifying the judgments of the lower instance courts which were in the Applicant’s favour, based on an incorrect calculation of deadlines set by the Law on Labour , the Supreme Court denied him the right of access to justice and an effective resolution of the dispute. 53. Consequently, based on the circumstances of the present case and the allegation raised by the Applicant, the Court will assess whether the interpretation of Articles 78 and 79 of the Law on Labour by the Supreme Court, which resulted in the rejection of t he statement of claim as out of time, (i) denied the Applicant the right of access to court and consequently (ii) prevented him from having his case reviewed on the merits. (ii) Application of abovementioned principles to the circumstances of the present case 54. The Court first notes that the decision of KIB on the termination of the employment relationship of the Applicant resulted in the initiation of a claim before the Basic Court by him. Subsequently, the Court also recalls that the subject matter of his statement of claim was the request for annulment of the decision on the termination of the employment relationship and the compensation of salaries. In the context of the interpretation and application of formal rules, which in the circumstances of the present case relate to the calculation of the timeliness of the statement of claim by the Supreme Court, the Court recalls that the Supreme Court in the revision procedure, interpreting and applying Article 79 (Protection of an Employee by the Court) of the Labou r Law, held that his statement of claim was filed outside the time limit set by this provision. According to the interpretation of the Supreme Court, the Applicant should have submitted his statement of claim to the Basic Court within thirty (30) days from the date of receipt of KIB’s Decision on the termination of the employment relationship, namely from 10 March 2016. 

### 10.P02: proposed 1

Source: case_ki121_24, PDF p.4, normalized range [7238,9439); text SHA-256 `3ee46b9389b27068793790b89d85fd6b72d6b8497dc479f956830cf454e885b1`.

Section 24 reports the Basic Court outcome and a general assertion of timeliness. It does not establish a full requested timing fact or the Constitutional Court's correction. Section 25 records the continuing opposing appeal. Retain this as useful history rather than direct support.

>  23. On 31 January 2019, KIB submitted a response to the statement of claim of the Applicant to the Basic Court, whereby it contested the alleg ations presented in the statement of claim and proposed to the court to reject the statement of claim as ungrounded and, inter alia, also requested the dismissal of the statement of claim as out of time due to exceeding the thirty (30) day deadline to seek judicial protection before the court. 24. On 11 December 2019, the Basic Court by the Judgment [C. no. 996/2016] in item I of its enacting clause (i) approved the statement of claim of the Applicant in its entirety; and (ii) annulled as unlawful Decision [No . 332/16] of 11 February 2016 of KIB on the termination of the employment relationship. In item II of this Judgment, it obliged the latter to compensate to the Applicant: (i) the amount of 7,018.00 € (seven thousand and eighteen euros) in the name of compensation of personal income due to the termination of the employment relationship for the period from 1 March 2016 to 31 October [2016], (ii) the amount of 800€ (eight hundred euros) in the name of pension contribution, and (iii) the amount of 582.40 € (five hundred and eighty-two euros and forty cents) in the name of payroll tax, including the statutory interest of 8% starting from 18 March [2016]. The Basic Court held that the statement of claim of the Applicant had been submitted within the legal time lim its prescribed by Articles 78 (Protection of Employees’ Rights) and 79 (Protection of an Employee by the Court) of the Law on Labour , whereas it held as unlawful Decision [No. 332/16] of 11 February 2016. 25. On 16 December 2019, KIB filed an appeal with the Court of Appeals against the aforementioned Judgment of the Basic Court, on the grounds of violation of the provisions of the contested procedure, erroneous and incomplete determination of the factual situation, and erroneous application of the substantive law. Following this, KIB requested the Court of Appeals to dismiss the statement of claim of the Applicant as out of time due to the fact that it had not been filed within the thirty (30) day deadline prescribed by law. 

### 10.P09: proposed 1

Source: case_ki121_24, PDF p.11, normalized range [32618,34753); text SHA-256 `47dffd61eb56f4b5eb6cecaaf79c3c6e3fe8fd602b9aeec3b6603174c9df492e`.

This is exactly the same saved passage as 07.P04, paired with a different question. The preceding page identifies KI38/23, while sections 53-54 return to the current unresolved assessment. The same scope correction applies to this KI121/24 question.

>  11 Employee by the Court) of Law No. 03/L -212 on Labour. The Court, after applying the relevant principles related to the right of access to court, found that by modifying the judgments of the lower instance courts which were in the Applicant’s favour, based on an incorrect calculation of deadlines set by the Law on Labour , the Supreme Court denied him the right of access to justice and an effective resolution of the dispute. 53. Consequently, based on the circumstances of the present case and the allegation raised by the Applicant, the Court will assess whether the interpretation of Articles 78 and 79 of the Law on Labour by the Supreme Court, which resulted in the rejection of t he statement of claim as out of time, (i) denied the Applicant the right of access to court and consequently (ii) prevented him from having his case reviewed on the merits. (ii) Application of abovementioned principles to the circumstances of the present case 54. The Court first notes that the decision of KIB on the termination of the employment relationship of the Applicant resulted in the initiation of a claim before the Basic Court by him. Subsequently, the Court also recalls that the subject matter of his statement of claim was the request for annulment of the decision on the termination of the employment relationship and the compensation of salaries. In the context of the interpretation and application of formal rules, which in the circumstances of the present case relate to the calculation of the timeliness of the statement of claim by the Supreme Court, the Court recalls that the Supreme Court in the revision procedure, interpreting and applying Article 79 (Protection of an Employee by the Court) of the Labou r Law, held that his statement of claim was filed outside the time limit set by this provision. According to the interpretation of the Supreme Court, the Applicant should have submitted his statement of claim to the Basic Court within thirty (30) days from the date of receipt of KIB’s Decision on the termination of the employment relationship, namely from 10 March 2016. 

## Important supplied distinctions retained

| Passage(s) | Grade retained | Reason |
|---|---:|---|
| 01.P15; 02.P15 | 2 | Correct requested constitutional provisions. Unrequested surrounding text does not cancel direct support. |
| 03.P11 | 2 | Dutch Article 121 directly provides public trials and reasons. Truncation before public pronouncement does not remove those complete requested facts. |
| 03.P12 | 0 | Bulgaria's similar Article 121 cannot establish the Dutch or Danish provisions. |
| 05.P14; 07.P10; 08.P09; 09.P02 | 1 | Allegations or useful framing are not promoted to the target Court finding. |
| 07.P17; 10.P08 | 1 | The earlier page explicitly discusses KI38/23; both already have the appropriate background grade. |
| 11.P03; 11.P06 | 1 | KI18/24's own outcome and mechanism discussion are related-case context, rather than a KI190/22 case-specific finding. |
| 11.P05 | 2 | Although recorded in KI18/24, the passage expressly attributes the divergence finding to KI190/22. Another document can provide direct support when the target attribution is explicit. |
| 14.P12 | 2 | Sections 72-73 expressly reject the purely formal approach and identify the omitted Article 37(2) analysis. |
| 14.P14 | 1 | Quotes the Supreme Court's rationale without the Constitutional Court's assessment; useful background. |
| 15.P01; 15.P11 | 2 | The operative clause and procedural summary expressly establish the requested KI168/22 Article 31 violation. |
| 16.P09 | 1 | Provides Article 46 reasoning and the no-cancellation qualification, but neither requested Article 54 fact. |
| 16.P02 | 2 | Explicitly deals with Article 54 within Article 46 and finds no Article 54 infringement. |

## Proposed distribution

| Grade | Submitted | Proposed |
|---|---:|---:|
| 0 | 154 | 154 |
| 1 | 58 | 61 |
| 2 | 42 | 39 |
| Total | 254 | 254 |

## Files and next action

- [Proposed worksheet](worksheet_proposed.md): all 254 decisions, with only the three specified grade/reason changes.
- [Bound proposal](reconciliation_proposal.json): input identities, exact changes and every proposed decision.
- [Submission copies](review_inputs/): original worksheet, CSV, notes and summary preserved byte-for-byte.
- [Validation record](reconciliation_validation.json): source/binding checks and protected-file fingerprints.

Batch 01 is closed: 254/1,037 native final-test relevance grades are complete, with three packs (783 passages) remaining. The completed final-test answer and context reviews are unaffected. The validation record above preserves the preimport checks; the closeout records the approved import.

Next: review [Batch 02](../batch_02/handoff.md), then return its completed worksheet for source-based checking before approval and import.
