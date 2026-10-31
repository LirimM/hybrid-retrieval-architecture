# Eleven fact-described development questions — author-reviewed graph D answers

These are exact local model outputs from a development smoke run, not confirmed gold or automatic accuracy scores. Draft expected facts help a reader review the output. `Complete evidence` means the packed context contains one full draft evidence set; it does not establish that the answer used or cited that evidence correctly. The raw JSON contains exact chunk IDs, cited passages, model settings, and run IDs.

**Run file:** `fact_described_smoke_11_v7_reviewed_graph.json`; **graph hash:** `4cdef4eb7c32c9a86422288dd21cb2988d06578f0ee2fd197faeb9ea4b966f7e`; **retrieval policy:** `candidate-assessment-issue-v2`.

## pilot_kosovo_001

In the Kosovo dispute where the Municipality of Prishtina's prolonged restrictions on an applicant's land amounted to de facto confiscation, which constitutional article did the Court find violated?

**Draft expected facts:** Article 46; The finding concerns de facto confiscation of the applicant's property

**Required qualifications:** Do not equate the property finding with the separate Article 31 res judicata finding

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Court found that the prolonged restrictions on the applicant's land amounted to de facto confiscation in violation of Article 46 [Protection of Property] of the Constitution, in conjunction with Article 1 of Protocol No. 1 (Protection of property) to the ECHR. | False | True | True | E1, E2 |


## pilot_kosovo_006

In the COVID-19 allowance claim brought by hospital hygiene workers in Kosovo, what communication obtained by the Supreme Court after the hearing was not sent to the applicants, and which two fair-trial principles did this affect?

**Draft expected facts:** The Ministry of Health clarification was not sent to the applicants; Equality of arms; Adversarial proceedings

**Required qualifications:** The Court recorded one Article 31 violation, not two separate operative outcomes

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The communication obtained by the Supreme Court after the hearing that was not sent to the applicants was a 'clarification' or 'additional clarification' received from the Government of Kosovo – Ministry of Health regarding Decision No. 18/38 (dated 30 October 2020). This communication, which the Supreme Court sought on 15 October 2024 after the hearing held on 24 September 2024, was not notified to the applicants and was not sent to them. The two fair-trial principles affected were the principle of 'equality of arms' and the principle of 'adversarial proceedings'. | False | True | True | E1, E3, E4 |


## dev_kosovo_001

In a Kosovo Constitutional Court judgment concerning retroactively obtained SMS messages, how did the Court distinguish the privacy finding from the fair-trial outcome?

**Draft expected facts:** Article 36 privacy violation from retroactive SMS access; No Article 31 fair-trial violation from use of those messages

**Required qualifications:** The SMS evidence could be challenged and was not sole or decisive for conviction; The English operative clause mislabels Article 36 as fair trial; paragraph 97 identifies privacy

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Kosovo Constitutional Court distinguished the privacy finding from the fair-trial outcome by holding that while the retroactive reading of SMS messages violated the right to privacy (Article 36 and Article 8), it did not necessarily imply a violation of the right to a fair trial. The Court found no violation of the fair-trial rights based on two explicit conditions: (1) the Applicant had the opportunity, although unsuccessfully, to challenge the evidence during court proceedings; and (2) the retroactive SMS messages were not the sole or decisive evidence for finding the Applicant guilty, as the conviction was based on other material evidence such as witness statements and transcripts. Consequently, the Court concluded that the proceedings, viewed as a whole, were fair. | False | True | True | E1, E3, E5, E7 |


## dev_kosovo_003

In the Kosovo dispute over Skënderbeu brandy product signs linked to the applicant's registered trademark, what Article 46 outcome did the Constitutional Court reach?

**Draft expected facts:** No unconstitutional property interference; No Article 46 violation

**Required qualifications:** The finding concerns use of signs; the applicant’s trademark registration was not cancelled

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Constitutional Court held by majority that the Judgment of the Supreme Court was in compliance with Article 46 of the Constitution in conjunction with Article 1 of Protocol no. 1 of the ECHR. | False | True | True | E1, E2 |


## dev_kosovo_004

In the Kosovo case of a games-of-chance operating licence terminated before expiry, what remaining validity period did the Constitutional Court identify in its later Article 46 assessment?

**Draft expected facts:** 10 May 2019 through 9 August 2019

**Required qualifications:** The finding concerns the unexpired license period, not an unlimited right to operate; The same judgment earlier states expiry on 7 August 2019, but its later Article 46 discussion gives 9 August 2019; date discrepancy remains unresolved for gold review

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Constitutional Court identified a remaining validity period from May 10, 2019 (the day of revocation) until August 9, 2019 (the end of the valid license term). | False | True | True | E1, E3, E6 |


## dev_kosovo_005

In the Kosovo property-claims dispute brought by Afërdita Nura-Lama and co-applicants, which 2011 Property Claims Commission decision remained unenforced, and which constitutional right did the Court find infringed?

**Draft expected facts:** Kosovo Property Claims Commission decision KPCC/D/R/123/2011 of 7 September 2011; Article 31 fair-trial right

**Required qualifications:** The decision was final and enforceable; implementation was directed to the municipality and verification agency

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Constitutional Court found that the Decision [KPCC/D/R/123/2011] of 7 September 2011 of the Kosovo Property Claims Commission remained unenforced and constituted a violation of the right to a fair and impartial trial guaranteed by Article 31 of the Constitution in conjunction with Article 6 of the ECHR. | False | True | True | E1, E2, E3, E5, E7 |


## dev_kosovo_006

In Afërdita Nura-Lama and co-applicants' Kosovo property-claims dispute, why did the Constitutional Court reject their separate Article 24 unequal-treatment claim?

**Draft expected facts:** Differential treatment of comparable persons was not substantiated; Comparable reconstruction or registration procedures with a different outcome were not shown

**Required qualifications:** The allegation of differential treatment requires comparable evidence, not only assertion

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Constitutional Court rejected the Applicants' separate Article 24 [Equality Before the Law] claim because they failed to substantiate their allegations with evidence proving that they were treated differently from other persons in similar situations during the proceedings, and they did not provide evidence showing that the reconstruction of other houses underwent the same or similar administrative or judicial procedures leading to different outcomes. | False | True | True | E3 |


## dev_kosovo_008

In the Kosovo complaint about a prosecutor's restriction on when the accused could consult defense counsel during pretrial questioning, which constitutional articles did the Court's operative clause find not violated?

**Draft expected facts:** Article 31; Article 32; Article 54

**Required qualifications:** The Article 32 and 54 allegations were linked to the rejected Article 31 claim

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Court's operative clause found that there was no violation of Articles 31 (Right to Fair and Impartial Trial), 32 (Right to Legal Remedies), and 54 (Judicial Protection of Rights) of the Constitution. | False | True | True | E1, E2 |


## dev_kosovo_009

In the Kosovo dispute over Gjakova municipal restrictions on private land designated for an educational facility, which municipal omissions led to an Article 46 violation?

**Draft expected facts:** Failure to address lifting the property restriction; Failure to initiate expropriation

**Required qualifications:** The restriction was a prolonged public-interest measure; the finding is limited to the municipality’s omissions

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Constitutional Court found that the omissions of the Municipality of Gjakova leading to an Article 46 violation were: (i) the failure to address the Applicant's requests for the lifting of the restriction on his property; and (ii) the failure to initiate the expropriation procedure. | False | True | True | E1, E2, E5, E8 |


## dev_kosovo_010

In a Kosovo judgment concerning the reopening of a final AmCham arbitration decision, why did the Court find an Article 31 violation?

**Draft expected facts:** The arbitration decision was binding and final; No substantial and compelling reason justified departing from it

**Required qualifications:** The arbitration decision remained in force; commercial merits were not decided anew

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Court found an Article 31 violation because the Commercial Court reopened a final, binding arbitration decision (Decision [No. R001/17] of 22 March 2018) by the Arbitration Tribunal of AmCham without finding 'substantial and compelling' circumstances justifying such departure from the principle of *res judicata*. The Court held that the arbitration award was final and binding, had the same effect as a court decision under Article 31 of the Law on Arbitration, and its reopening violated the right to legal certainty guaranteed by Article 31 of the Constitution in conjunction with Article 6 of the ECHR. | False | True | True | E1, E2, E3, E4, E5, E6, E7, E8 |


## dev_kosovo_011

How did the Article 46 findings differ between the Kosovo case of Gjakova municipal planning restrictions on private land set aside for an educational facility and the case of a games-of-chance operating licence terminated before expiry?

**Draft expected facts:** KI214/23: unresolved public-interest restriction without expropriation; KI185/21: early revocation of a still-valid license without compensation or transition

**Required qualifications:** KI185/21 was limited to the unexpired license period

| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |
|---|---|---:|---:|---:|---|
| D | The Article 46 findings differed in that the Constitutional Court found the Gjakova municipal planning restrictions (educational facility) violated the right to peaceful enjoyment of property because the Municipality failed to initiate expropriation or compensation procedures despite declaring the land a zone of general interest for an indefinite period, whereas the games-of-chance operating licence case was found not in compliance with Article 46 because the license was revoked immediately without any compensation or transitional period, and the Court explicitly rejected the request for interim measures in that case. | False | True | True | E1, E2, E3, E4, E5, E6, E7 |


## Mechanical summary

| System | Abstentions | All target documents in packed context | Complete draft evidence in packed context |
|---|---:|---:|---:|
| D | 0/11 | 11/11 | 11/11 |

The graph used here is author-reviewed and already includes all eleven draft evidence sets as provenance anchors. This document is for manual answer and citation review; no system-level quality winner follows from this selected development set.
