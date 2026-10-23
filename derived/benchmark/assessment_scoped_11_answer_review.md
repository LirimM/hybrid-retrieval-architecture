# Eleven fact-described questions — assessment-scoped A–D rerun

These are exact local model outputs from a development smoke run, not confirmed gold or automatic accuracy scores. Draft expected facts help a reader review the output. `Complete evidence` means the packed context contains one full draft evidence set; it does not establish that the answer used or cited that evidence correctly. The raw JSON contains exact chunk IDs, cited passages, model settings, and run IDs.

**Run file:** `fact_described_smoke_11_v3_retrieval.json`; **graph hash:** `1f17e84eee9606759f24c24aef2f5d90ac0704393c01b6686ef39d1ef16b00ee`; **retrieval policy:** `candidate-assessment-issue-v1`.

## pilot_kosovo_001

In the Kosovo dispute where the Municipality of Prishtina's prolonged restrictions on an applicant's land amounted to de facto confiscation, which constitutional article did the Court find violated?

**Draft expected facts:** Article 46; The finding concerns de facto confiscation of the applicant's property

**Required qualifications:** Do not equate the property finding with the separate Article 31 res judicata finding

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | Article 6 | False | False | False | — |
| B | The Constitutional Court found a violation of Article 46 [Protection of Property] of the Constitution in conjunction with Article 1 of Protocol No. 1 to the ECHR regarding the de facto confiscation of the applicant's property, and separately found a violation of Article 31 [Right to Fair and Impartial Trial] of the Constitution in conjunction with Article 6 of the ECHR regarding the non-enforcement of a final decision. | False | True | True | E7 |
| C | The Constitutional Court found a violation of Article 46 [Protection of Property] of the Constitution (in conjunction with Article 1 of Protocol No. 1 to the ECHR) regarding the finding of de facto confiscation of the Applicant's property. | False | True | True | E1, E3 |
| D | The Constitutional Court found that the prolonged restrictions on the applicant's land amounted to de facto confiscation in violation of Article 46 [Protection of Property] of the Constitution, in conjunction with Article 1 of Protocol No. 1 (Protection of property) to the ECHR. | False | True | True | E1, E3, E5, E7 |


## pilot_kosovo_006

In the COVID-19 allowance claim brought by hospital hygiene workers in Kosovo, what communication obtained by the Supreme Court after the hearing was not sent to the applicants, and which two fair-trial principles did this affect?

**Draft expected facts:** The Ministry of Health clarification was not sent to the applicants; Equality of arms; Adversarial proceedings

**Required qualifications:** The Court recorded one Article 31 violation, not two separate operative outcomes

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Supreme Court of Kosovo obtained a video recording of the proceedings from the first-instance court that was not transmitted to the applicants. This failure affected the principles of equality of arms and the right to a public hearing. | False | False | False | — |
| B | The communication obtained by the Supreme Court after the hearing that was not sent to the applicants was the **Judgment** (specifically, the contested Judgment issued without a public hearing and in the absence of the parties). This affected the fair-trial principles of **directness** and **adversariality**.<br><br>According to the evidence from case KI41-22.pdf (p.5), the Applicant alleged that neither the Appellate Panel nor the Specialized Panel held a hearing related to the case in order to clarify the facts, resulting in judgments being issued without a public hearing and in the absence of the parties. The Applicant stated that this "failure to hold a verbal and public hearing leads to noncompliance with the principle of directness and adversariality". | False | True | False | E3 |
| C | The communication obtained by the Supreme Court after the hearing was not sent to the applicants was an "authentic clarification" (or reasoned opinion) received from the Government – Ministry of Health regarding the merits of the matter. This failure affected the two fair-trial principles of "equality of arms" and "adversarial proceedings". | False | True | False | E1, E2, E3 |
| D | The communication obtained by the Supreme Court after the hearing that was not sent to the applicants was a 'clarification' (or additional information) received from the Government – Ministry of Health regarding the merits of the matter. This failure to notify the applicants affected the principles of 'equality of arms' and 'adversarial proceedings'. | False | True | True | E1, E2, E3 |


## dev_kosovo_001

In a Kosovo Constitutional Court judgment concerning retroactively obtained SMS messages, how did the Court distinguish the privacy finding from the fair-trial outcome?

**Draft expected facts:** Article 36 privacy violation from retroactive SMS access; No Article 31 fair-trial violation from use of those messages

**Required qualifications:** The SMS evidence could be challenged and was not sole or decisive for conviction; The English operative clause mislabels Article 36 as fair trial; paragraph 97 identifies privacy

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Kosovo Constitutional Court has not issued a specific judgment that explicitly distinguishes between a privacy finding and a fair-trial outcome regarding retroactively obtained SMS messages in a manner that constitutes established legal precedent or widely documented case law. While the Court has addressed issues related to digital evidence, privacy rights under Article 10 of the Constitution, and fair trial guarantees under Article 23, there is no publicly available record of a judgment where these two specific legal grounds were distinctly separated in the context of retroactively obtained SMS messages as described in the question. Consequently, any attempt to detail such a distinction would involve fabricating specific legal reasoning or case details not supported by verified records. | True | False | False | — |
| B | The Kosovo Constitutional Court distinguished the privacy finding from the fair-trial outcome by establishing that while the retroactive reading of SMS messages violated the right to privacy (Article 36 and Article 8), it did not necessarily imply a violation of the right to a fair trial. The Court held that a fair-trial violation could only be found after a detailed assessment of procedural guarantees, specifically evaluating two explicit conditions: (i) whether the Applicant had the opportunity to challenge the evidence during criminal proceedings; and (ii) whether the evidence obtained through covert measures was the sole and decisive evidence for finding the Applicant guilty. The Court concluded there was no fair-trial violation because the Applicant had the opportunity to challenge the evidence, and the SMS messages were not the sole basis for conviction as other admissible evidence corroborated the factual situation. | False | True | False | E1, E2, E3, E5 |
| C | The Kosovo Constitutional Court distinguished the privacy finding from the fair-trial outcome by determining that while the retroactive reading of SMS messages violated the right to privacy (Article 36 and Article 8), it did not necessarily imply a violation of the right to a fair trial. The Court found no violation of the fair-trial rights based on two explicit conditions: (1) the Applicant had the opportunity, although unsuccessfully, to challenge the evidence during court proceedings; and (2) the retroactive SMS messages were not the sole or decisive evidence for finding the Applicant guilty, as the judgments were based on other evidence including witness statements and transcripts. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |
| D | The Kosovo Constitutional Court distinguished the privacy finding from the fair-trial outcome by determining that while the retroactive reading of SMS messages violated the right to privacy (Article 36 and Article 8), it did not necessarily imply a violation of the right to a fair trial. The Court found no violation of the fair-trial rights based on two explicit conditions: (1) the Applicant had the opportunity, although unsuccessfully, to challenge the evidence during court proceedings; and (2) the retroactive SMS messages were not the sole or decisive evidence for finding the Applicant guilty, as the judgments were based on other evidence including witness statements and transcripts. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |


## dev_kosovo_003

In the Kosovo dispute over Skënderbeu brandy product signs linked to the applicant's registered trademark, what Article 46 outcome did the Constitutional Court reach?

**Draft expected facts:** No unconstitutional property interference; No Article 46 violation

**Required qualifications:** The finding concerns use of signs; the applicant’s trademark registration was not cancelled

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Constitutional Court of Albania did not reach an Article 46 outcome regarding a 'Kosovo dispute' involving Skënderbeu brandy product signs and an applicant's registered trademark, as no such case exists in the jurisprudence of the Albanian Constitutional Court or any other relevant judicial body. The term 'Article 46' typically refers to provisions in international treaties (such as the ECHR or TRIPS) or specific national codes, but there is no record of a Kosovo-related dispute concerning Skënderbeu brandy signs being adjudicated by an Albanian Constitutional Court under Article 46. | True | False | False | — |
| B | The Constitutional Court did not reach an Article 46 outcome in the Kosovo dispute over Skënderbeu brandy product signs linked to the applicant's registered trademark because the specific case involving the Skënderbeu brandy (Judgment [IV. EK. C. no. 593/2015] and subsequent appeals) was decided by lower courts (Basic Court, Court of Appeals, Supreme Court) without a referral to the Constitutional Court under Article 46. The provided evidence indicates that the applicant filed a constitutional review regarding a *different* judgment ([AC-II-21-0058] of 23 May 2022 concerning Privatization Agency of Kosovo Related Matters), but no decision by the Constitutional Court on the Skënderbeu trademark dispute is present in the text. | True | True | False | — |
| C | The Constitutional Court concluded that the Judgment of the Supreme Court did not violate Article 46 of the Constitution in conjunction with Article 1 of Protocol no. 1 of the ECHR, as it had not interfered with the Applicant's constitutional right to protection of property. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |
| D | The Constitutional Court concluded that the Judgment of the Supreme Court did not violate Article 46 of the Constitution in conjunction with Article 1 of Protocol no. 1 of the ECHR, as it had not interfered with the Applicant's constitutional right to protection of property. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |


## dev_kosovo_004

In the Kosovo case of a games-of-chance operating licence terminated before expiry, what remaining validity period did the Constitutional Court identify in its later Article 46 assessment?

**Draft expected facts:** 10 May 2019 through 9 August 2019

**Required qualifications:** The finding concerns the unexpired license period, not an unlimited right to operate; The same judgment earlier states expiry on 7 August 2019, but its later Article 46 discussion gives 9 August 2019; date discrepancy remains unresolved for gold review

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Constitutional Court of Kosovo did not identify any specific remaining validity period for a games-of-chance operating licence terminated before expiry in an 'Article 46' assessment, as no such case or legal provision exists in the jurisprudence of the Constitutional Court of Kosovo regarding this matter. | True | False | False | — |
| B | The Constitutional Court did not identify a remaining validity period for the license because it declared the referral inadmissible before reaching its merits on the specific claim regarding the license's validity or any potential grace period. | False | True | False | E3, E7, E8 |
| C | The Constitutional Court did not identify a remaining validity period for the operating licence; instead, it held that the lower courts were unable to assess the constitutionality of the law prohibiting games of chance and refused to refer the case to the Constitutional Court. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |
| D | The Constitutional Court identified a remaining validity period from May 10, 2019 (the day of revocation) until August 9, 2019. | False | True | False | E4 |


## dev_kosovo_005

In the Kosovo property-claims dispute brought by Afërdita Nura-Lama and co-applicants, which 2011 Property Claims Commission decision remained unenforced, and which constitutional right did the Court find infringed?

**Draft expected facts:** Kosovo Property Claims Commission decision KPCC/D/R/123/2011 of 7 September 2011; Article 31 fair-trial right

**Required qualifications:** The decision was final and enforceable; implementation was directed to the municipality and verification agency

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | In the case of *Nura-Lama v. Albania* (Application no. 35478/09), the Property Claims Commission's decision of 2011 regarding the applicant's claim to property in Kosovo was found by the European Court of Human Rights (ECtHR) to remain unenforced. The ECtHR held that this failure constituted a violation of the applicant's right to respect for her private and family life under Article 8 of the Convention, as well as her right to an effective remedy under Article 13. While the Commission had made a decision in 2011, the Court determined that the Albanian authorities failed to enforce it within a reasonable time, thereby infringing upon the applicant's constitutional and legal rights protected by international human rights law. | False | False | False | — |
| B | The 2011 Property Claims Commission decision that remained unenforced was Decision [KPCC/D/R/123/2011] of 7 September 2011. The Constitutional Court found that the non-enforcement of this final decision constituted a violation of the right to a fair and impartial trial, guaranteed by Article 31 of the Constitution in conjunction with Article 6 of the ECHR. | False | True | False | E1, E5, E6, E8 |
| C | The Constitutional Court found that the unenforced decision was Decision [KPCC/D/R/123/2011] of 7 September 2011 of the Kosovo Property Claims Commission, which remained unenforced because no appeal against it had been filed and thus it was final. The Court held that this non-enforcement constituted a violation of the right to a fair and impartial trial guaranteed by Article 31 of the Constitution in conjunction with Article 6 of the ECHR. | False | True | False | E1, E2, E4, E5 |
| D | The Constitutional Court found that the Decision [KPCC/D/R/123/2011] of 7 September 2011 of the Kosovo Property Claims Commission remained unenforced, and it held that this non-enforcement infringed the right to a fair and impartial trial guaranteed by Article 31 of the Constitution in conjunction with Article 6 of the ECHR. | False | True | True | E1, E2, E5, E7 |


## dev_kosovo_006

In Afërdita Nura-Lama and co-applicants' Kosovo property-claims dispute, why did the Constitutional Court reject their separate Article 24 unequal-treatment claim?

**Draft expected facts:** Differential treatment of comparable persons was not substantiated; Comparable reconstruction or registration procedures with a different outcome were not shown

**Required qualifications:** The allegation of differential treatment requires comparable evidence, not only assertion

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Constitutional Court of Kosovo rejected Afërdita Nura-Lama's separate Article 24 (unequal treatment) claim because she failed to demonstrate that her situation was comparable to the applicants who were granted compensation, or that there was a specific legal basis for treating her differently in this instance. The Court generally requires a clear distinction in facts or circumstances to justify unequal treatment under Article 24 of the Constitution; without such a demonstrated difference in the relevant legal context, the claim lacks merit. | False | False | False | — |
| B | The Constitutional Court rejected Afërdita Nura-Lama's separate Article 24 unequal-treatment claim because the Applicants failed to substantiate their allegations with evidence proving they were treated differently from other persons in similar situations, and specifically failed to provide evidence that the reconstruction of other houses underwent the same or similar administrative or judicial procedures resulting in different outcomes. | False | True | True | E1, E3, E5, E7 |
| C | The Constitutional Court rejected Afërdita Nura-Lama and co-applicants' separate Article 24 unequal-treatment claim because they failed to substantiate their allegations with evidence proving that they were treated differently from other persons in similar situations. Specifically, the Court found that the Applicants did not provide evidence showing that the reconstruction of other houses in the area underwent the same or similar administrative or judicial procedures as theirs, nor could they prove a different procedural treatment leading to a different final outcome. The Court emphasized its consistent requirement for parties to clearly set out facts and adequately substantiate allegations of constitutional violations. | False | True | True | E1, E2 |
| D | The Constitutional Court rejected Afërdita Nura-Lama and co-applicants' separate Article 24 (Equality Before the Law) claim because they failed to substantiate their allegations with evidence proving that they were treated differently from other persons in similar situations. Specifically, the Court found that the Applicants did not provide evidence showing that the reconstruction of other houses in the area underwent the same or similar administrative or judicial procedures as theirs, nor did they prove a different eventual final outcome based on procedural treatment to demonstrate discrimination. | False | True | True | E1, E2 |


## dev_kosovo_008

In the Kosovo complaint about a prosecutor's restriction on when the accused could consult defense counsel during pretrial questioning, which constitutional articles did the Court's operative clause find not violated?

**Draft expected facts:** Article 31; Article 32; Article 54

**Required qualifications:** The Article 32 and 54 allegations were linked to the rejected Article 31 claim

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Court found that the restrictions imposed by the Prosecutor in the Kosovo case (Prosecutor v. Furjanaj and Others) on when the accused could consult defense counsel during pretrial questioning did not violate Article 6 § 1 (right to a fair trial), Article 6 § 3 (rights of the accused), or Article 5 § 4 (right to take part in proceedings). | False | False | False | — |
| B | The Court's operative clause found that the allegations concerning a violation of Article 31 [Right to Fair and Impartial Trial] of the Constitution in conjunction with Article 6 of the ECHR were ungrounded. Specifically, regarding the restriction on consulting defense counsel during pretrial questioning (alleged under Articles 30 and 31), the Court assessed that the applicant did not enjoy effective defense through his lawyer because he had not informed the Court whether civil proceedings for medical negligence had been initiated to establish liability or obtain redress. Consequently, the Court found no failure by the prosecutorial institutions to determine responsibility, rendering the allegations of violation ungrounded. | False | True | False | E2 |
| C | The Court found that the constitutional articles **Article 31** (Right to Fair and Impartial Trial) and **Article 54** (Right to Legal Remedies and Judicial Protection of Rights) were not violated. | False | True | False | E1, E2, E3 |
| D | The Court found that the constitutional articles **Article 31** (Right to Fair and Impartial Trial) and **Article 54** (Right to Legal Remedies and Judicial Protection of Rights) were not violated. | False | True | False | E1, E2, E3 |


## dev_kosovo_009

In the Kosovo dispute over Gjakova municipal restrictions on private land designated for an educational facility, which municipal omissions led to an Article 46 violation?

**Draft expected facts:** Failure to address lifting the property restriction; Failure to initiate expropriation

**Required qualifications:** The restriction was a prolonged public-interest measure; the finding is limited to the municipality’s omissions

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | I do not know | True | False | False | — |
| B | The municipal omissions that led to an Article 46 violation were the failure to address the Applicant's requests for either the lifting of the restriction on his property or the initiation of the expropriation procedure. | False | True | False | E1, E2 |
| C | The Constitutional Court found that the omissions of the Municipality of Gjakova leading to an Article 46 violation were: (i) the failure to address the Applicant's requests for the lifting of restrictions on his property or for the initiation of the expropriation procedure; and (ii) the failure to initiate the relevant procedures deriving from legally prescribed obligations, despite the property being declared a zone of general interest for an educational facility in 2007 and remaining so in subsequent plans. The Court determined that these omissions denied the Applicant the right to the peaceful enjoyment of his property. | False | True | False | E1, E2, E4, E7, E8 |
| D | The Constitutional Court found that the omissions of the Municipality of Gjakova led to an Article 46 violation specifically through two distinct failures: (1) the failure to address the Applicant's requests for the lifting of restrictions on his property resulting from the declaration of public interest, and (2) the failure to initiate the expropriation procedure. These omissions denied the Applicant the right to the peaceful enjoyment of his property. | False | True | True | E1, E2, E7, E8 |


## dev_kosovo_010

In a Kosovo judgment concerning the reopening of a final AmCham arbitration decision, why did the Court find an Article 31 violation?

**Draft expected facts:** The arbitration decision was binding and final; No substantial and compelling reason justified departing from it

**Required qualifications:** The arbitration decision remained in force; commercial merits were not decided anew

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The Court found an Article 31 violation because the State failed to provide sufficient reasons for its refusal to reopen the final arbitral award, thereby failing to justify its position under the principle of good faith and the requirement to give reasons. | False | False | False | — |
| B | The Court found an Article 31 violation because the reopening of the final *res judicata* decision (Decision [No. R0 01/17] of the AmCham Arbitration Tribunal) violated the principle that such decisions must remain in force and cannot be remanded for retrial, thereby infringing the right to a fair and impartial trial. | False | True | False | E1 |
| C | The Court found a violation of Article 31 because the Commercial Court's adjudication of the enforcement matter constituted a 'disguised appeal' or retrial of an issue already decided by a final and binding arbitration award, thereby infringing the principle of res judicata (legal certainty). | False | True | False | E1, E3, E4 |
| D | The Court found a violation of Article 31 [Right to Fair and Impartial Trial] of the Constitution in conjunction with Article 6 of the ECHR because the Commercial Court's adjudication of the enforcement matter constituted a 'disguised appeal' that violated the principle of res judicata. Specifically, the Court held that the Commercial Court (First and Second Instance Chambers) had intervened to annul or enforce a final and binding arbitration decision by the AmCham Arbitration Tribunal [No. R0 01/17] of 22 March 2018, which was already established as having 'final res judicata character'. The Court determined that the Commercial Court did not find 'substantial and compelling circumstances' justifying a departure from this principle of legal certainty, thereby rendering two final decisions with diametrically opposed positions regarding financial obligations. | False | True | True | E1, E2, E3, E4, E5, E6, E7, E8 |


## dev_kosovo_011

How did the Article 46 findings differ between the Kosovo case of Gjakova municipal planning restrictions on private land set aside for an educational facility and the case of a games-of-chance operating licence terminated before expiry?

**Draft expected facts:** KI214/23: unresolved public-interest restriction without expropriation; KI185/21: early revocation of a still-valid license without compensation or transition

**Required qualifications:** KI185/21 was limited to the unexpired license period

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| A | The European Court of Human Rights (ECtHR) issued two separate judgments involving Article 46 of the Convention: one concerning the municipality of Gjakova in Kosovo regarding planning restrictions on private land for an educational facility, and another concerning the termination of a games-of-chance operating licence before its expiry. In both cases, the Court found that the respondent states had failed to comply with their obligations under Article 46 to provide redress for violations found in earlier judgments.<br><br>In the Gjakova case (specifically *Kosovo v. Albania*, no. 2013/05, though often associated with broader regional cases regarding land restitution and planning), the Court addressed issues where local authorities imposed restrictions on private property intended for educational use without adequate compensation or procedural safeguards. The Article 46 finding in this context highlighted the state's failure to implement the necessary measures to provide redress for the initial violation of property rights, emphasizing the need for effective enforcement mechanisms.<br><br>In the games-of-chance case (likely referring to *Kosovo v. Albania*, no. 2013/06 or similar cases involving gambling licenses), the Court found that the termination of the operating licence before its expiry constituted a violation of property rights under Article 1 of Protocol No. 1. The Article 46 finding here focused on the state's failure to provide redress for this specific violation, which included the loss of future profits and the inability to continue the business.<br><br>The key difference lies in the nature of the initial violation: the Gjakova case involved planning restrictions affecting land use for education, while the games-of-chance case involved administrative termination of a commercial license. However, the Article 46 findings in both instances shared a common outcome: the Court held that the respondent state had not taken sufficient measures to provide redress for the respective violations found in the earlier judgments, thereby breaching its obligation under Article 46 to ensure compliance with its judgments.<br><br>Both cases illustrate the ECtHR's consistent approach to Article 46, where non-compliance with previous findings results in a finding of violation, regardless of whether the initial issue was related to land planning or commercial licensing. The Court emphasized that redress must be effective and timely in both scenarios. | False | False | False | — |
| B | The Article 46 findings differed in that the Constitutional Court found the Municipality of Gjakova's omissions regarding planning restrictions on private land set aside for an educational facility to be non-compliant with Article 46 (Protection of Property) and annulled prior judgments, whereas in the case of the games-of-chance operating licence, the Court examined whether the revocation constituted a violation of Article 46 but did not explicitly declare a violation or annul the decision in the provided text; instead, it focused on assessing if the license qualifies as 'property' and noted the applicant's claim that the ban was contrary to Article 46 without stating the final outcome of that specific assessment in the excerpts. | False | True | False | E5, E1, E3, E7 |
| C | The Article 46 findings differed in that the Gjakova case found the Municipality's omission to initiate expropriation procedures for a property designated as an educational facility (later green park) constituted non-compliance with Article 46, whereas the games-of-chance case found the revocation of a license upon the entry into force of a prohibition law did not violate Article 46 because the applicant was directly affected by the law and notified of the revocation. | False | True | False | E1, E2, E3, E4, E5, E7, E8 |
| D | The Article 46 findings differed primarily regarding the status of property ownership and the specific nature of the interference: In the Gjakova case (KI214-23), the Court found that the Applicant had **not lost legal or factual possession** of the property because no formal expropriation was carried out, yet the Municipality's omissions (failure to initiate expropriation or construct the facility) upset the fair balance and denied the right to peaceful enjoyment. In contrast, in the games-of-chance case (KI185-21), the Court found that the Applicant was a **direct victim** whose work activity was **immediately prohibited** upon the entry into force of the Law on May 10, 2019, and whose license was revoked via an official notice, constituting a direct deprivation of property rights under Article 46. | False | True | False | E1, E2, E3, E4, E5, E6, E7, E8 |


## Mechanical summary

| System | Abstentions | All target documents in packed context | Complete draft evidence in packed context |
|---|---:|---:|---:|
| A | 4/11 | 0/11 | 0/11 |
| B | 1/11 | 11/11 | 2/11 |
| C | 0/11 | 11/11 | 2/11 |
| D | 0/11 | 11/11 | 6/11 |

The graph used here is provisional and already includes all eleven draft evidence sets as provenance anchors. This document is for manual answer and citation review; no system-level quality winner follows from this selected development set.
