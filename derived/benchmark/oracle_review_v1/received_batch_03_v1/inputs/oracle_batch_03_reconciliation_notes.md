# Oracle Batch 03 — reconciliation notes before import

The 31 final-test oracle diagnostics in this batch are separate from the completed A–D main-run results. Only uploaded oracle worksheet cells originally marked pending were populated. Source truth was assessed from frozen R excerpts; grounding and citation support were assessed separately from each response's E passages.

## High-priority interpretations

- **FT-B3-01 (KI190/22):** The answer invents the expansion “Supreme Court of the Constitutional and Social Security Courts (SCSC)”. SCSC means the *Special Chamber of the Supreme Court on Privatization Agency of Kosovo Related Matters*. It also fails to explicitly report the Article 31 legal-certainty violation. Do not treat the wrong institutional name as an equivalent synonym.
- **FT-B3-03 (KI106/25):** The answer calls LCP the “Law on Civil Procedure”. Frozen source and approved rubric refer to the *Law on Contested Procedure*, specifically Article 224(1). The actual account of reliance on lower-court facts and misapplied substantive law is otherwise supported.
- **FT-B3-07 (KI121/24 versus KI272/23):** The record establishes proper postal submission on 23 October 2023 and improper out-of-time rejection, but not a specific internal registration error. The answer refers to a supposed discrepancy and generalizes about internal errors. Do not convert possible internal processing errors into confirmed facts.
- **FT-B3-10 (KI124/24 versus KI159/25):** The PAK statute does **not** limit administrative authority to assets “acquired after 22 March 1989”; it covers, among others, assets that were socially owned on or after that date. The answer also misses the Court of Appeals' role in KI159/25 and the express non-violation result on the *court-established-by-law allegation*, which must not be confused with other Article 31 grounds in the same case.
- **FT-B3-11 (KI168/22):** The answer reverses the central conclusion: the Constitutional Court found the appealed decision **not in compliance** with Article 31, so it did not separately examine the Article 46 allegation. The answer falsely says the Article 31 complaint was already found “in compliance”. This is not a property non-violation holding.
- **FT-B3-12 (KI129/22):** The response states there was no legal authorization or method to assign compensation, but the Court only said **it** lacked authority to award or determine compensation; Article 29(5) provides a compensation right through a procedure provided by law. The detention period remains correctly identified. The raw emitted “KI129-22” citation has no supplied passage-bound identifier; keep it flagged.
- **FT-B4-03 (KI04/24):** The judgment states the reasonable-time violation was *unanimous*; it does not report “5 for, 0 against”. This count is an unsupported inference from the separate legal-certainty result (5–2). Do not fabricate the unanimous vote tally.
- **FT-B4-06 (KI19/26):** The answer refers to offences *committed* by the treating doctor although the case discusses **alleged** wrongdoing, without a criminal conviction finding. Preserve the distinction between availability of a remedy and criminal liability.
- **FT-B4-16 (Kosovo/Poland):** The answer includes Kosovo Article 31(3) and Poland Article 45(2) exceptions despite the specified Article 31(2)/45(1) comparison. It additionally incorrectly says independence is not explicitly prescribed by Kosovo Article 31(2), which requires an independent and impartial tribunal.

## Other interpretation / coverage points

- **FT-B3-02:** T.R. remained authorized; the answer implies but does not explicitly confirm the applicant was never without counsel.
- **FT-B3-04:** Answer identifies courts' language duties but omits the separate Article 4(2) central-institution duty concerning communications, services and public documents in an official language.
- **FT-B3-08:** SMS case answer omits explicit opportunity to challenge the messages. It also imports the “minor” as a parenthetical contrast into the unrelated SMS case; do not conflate KI113/21 and KI18/25.
- **FT-B4-01:** Answer correctly rejects the reasonable-time allegation but omits three years and one month and the court activity supporting that case-specific conclusion.
- **FT-B4-05:** The award's binding status is correct, but the explicit 22 March 2018 award date is omitted.
- **FT-B4-07:** No explicit acknowledgment that employment existence was uncontested or that the hearing should invite both the applicant and the Liquidation Authority.
- **FT-B4-08:** The answer omits the KI145/18 source of the earlier Court of Appeals reasoning requirement. The Joint Panel was **identified by the Constitutional Court**, not necessarily acknowledged by the SCSC Appellate Panel itself.
- **FT-B4-11:** Oracle E1 establishes invalidation/remand, but does not describe the underlying COVID-19 allowance dispute. Do not grade full substantive-remand context from the question alone.
- **FT-B4-12:** The KI272/23 prose excerpt uses AKPA.II.No.163/23, while the operative clause uses AKAP.II.No.136/23. The answer follows the operative form. Preserve the conflict as an English-source rendering issue; do not invent harmonized numbering.
- **FT-B4-13:** Both applications were rejected, but the answer omits that the hearing request was rejected because the written case file sufficed.
- **FT-B4-14:** The judge must decide on custody in a reasoned order; bail nature/amount must be fixed **if bail is available**. The answer compresses these into “imprisonment or bail”.

## Citation binding

The emitted raw strings `KI129-22`, `oracle:case_ki49_20` and `oracle:case_ki18_24` are document identifiers without the passage ranges shown in other oracle citation IDs. They were marked unsupported for **passage-level citation binding**, even though their named documents are in the frozen source set. Reconcile against the evaluator's citation normalization rules before final import; this is a binding issue, not a new substantive source finding.

## Import boundary

These are proposed oracle diagnostic labels and do **not** alter the main 80-question A–D final-test evaluation. Review the approval flags CSV, resolve consequential conflicts, and then import only the accepted bound labels. Preserve all saved model prose and previously reused verdicts.
