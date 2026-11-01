# Pilot/development review of corrected 40-question gold candidates

**Decision: 38 accept, 2 revise. Rubric: approve unchanged.** The 80 final-test records are unaffected. This review is not a gold freeze.

## Required substantive revisions

1. `dev_kosovo_003`: the two separate fact units “No unconstitutional property interference” and “No Article 46 violation” describe the same constitutional result. Merge them to avoid double-weighting a single outcome. Retain that trademark registration itself was not cancelled as an essential legal qualification. KI159/20 pp.33–34.
2. `dev_kosovo_005`: the question's singular “which constitutional right” and expected Article 31 fact omit the Article 46 property finding in KI278/23 operative clause III (p.42). Change **right** to **rights**, add Article 46 as required fact, and retain the final/enforceable KPCC decision and implementing agencies. Do not infer implementation occurred.

## Technical evidence-set adjustments performed in the reviewed working copy

- Literal indexed-text quotes were regenerated from precise Unicode offsets so their SHA-256 values are stable; the original supplied display quotations omitted boundary whitespace.
- Page-spanning paragraphs `dev_kosovo_001` §§98 and 143, `dev_kosovo_010` §106, and `dev_kosovo_012` §100 were split into exact, page-addressed members of the same AND evidence set. Unrelated headings/form-feed page labels were removed from other spans. Every adjusted E1 still fits at most eight members.
- For `pilot_kosovo_004`, the redundant bare “No” fact was merged into the full negative outcome, as the attached corrected review explicitly requires.
- Each adjusted source excerpt was rechecked for exact indexed-text hash and correct original PDF file/page; see the full span audit. Some 5-gram recall is below one because PDF extraction changes spaces/hyphenation; low recall is not proof of an unsupported legal fact.

## Accepted corpus-relative negative judgments

Eight of eight accepted: pilot_kosovo_013–016 and dev_kosovo_013–016. The 66-source lexical search claim comes from the supplied corrected audit. A targeted local crosscheck of 65 available indexed texts agreed on relevant case/party leads. A lexical zero never proves semantic absence. The gold response must abstain on the exact later fact without asserting no such event occurred in the world. Preserve the accepted “if so” phrasing but disclose its possible answerability cue in pilot/development reporting.

## Rubric decision

**Approve without rubric-text changes.** The rubric appropriately treats independent fact units, legal qualifications, forbidden unsupported claims, atomic recall, factual precision, strict success, abstention on negatives, separate B–D citation support, and AND/OR AllEvidence@3000. Positive qualifiers may require explanation; prohibitions are satisfied by avoiding the forbidden claim rather than repeating a disclaimer. Do not compute atomic recall on negative questions with zero mandatory facts. Test answerability using text as well as API abstention flag.

The two revised records require updated approved question/fact metadata before freezing. Do not use these exploratory 40 to estimate held-out KG improvement. No A–D outputs were consulted.

## Per-record decisions

| Question | Decision | Reason |
|---|---|---|
| `pilot_kosovo_001` | **accept** | Accept: KI02/23 p.27 §124 expressly identifies Article 46 de facto confiscation; Article 31 res judicata is a separate holding. E1 covers both required distinctions. |
| `pilot_kosovo_002` | **accept** | Accept: KI04/24 p.36 operative II–III separately holds unreasonable time and legal uncertainty under Article 31; both independent facts covered. |
| `pilot_kosovo_003` | **accept** | Accept: KI106/25 p.21 operative II says the Supreme Court decision complies with Article 31(2); do not invert to violation. |
| `pilot_kosovo_004` | **accept** | Accept with corrected atomic unit: merge bare No with not-contrary-to-Article-30(5) finding; KI11/24 p.16 operative II and separate interim denial III cover answer and qualifier. |
| `pilot_kosovo_005` | **accept** | Accept: KI111/25 p.31 §§151–155 limits investigative obligation to these circumstances (known fatal illness and no de facto custody); no procedural Article 25 violation. |
| `pilot_kosovo_006` | **accept** | Accept: KI113/25 p.11 §§54–57 identifies undisclosed Ministry of Health clarification, equality of arms, and adversarial proceedings; one Article 31 holding. |
| `pilot_kosovo_007` | **accept** | Accept: KI115/24 p.25 §120 expressly lists lack of reasons, denial of access to court, and absence of hearing under one Article 31 finding. |
| `pilot_kosovo_008` | **accept** | Accept: KI121/22 p.18 §§82–84 establishes failure to address the appeal/substantive claims and Article 31(1), rather than a separate operative Article 32 finding. |
| `pilot_kosovo_009` | **accept** | Accept: KI121/23 p.22 §§99–102 explains Supreme Court exceeded Article 224(2) powers; Article 31 violated without prejudging compensation merits. |
| `pilot_kosovo_010` | **accept** | Accept: KI02/23 p.27 §124 identifies the Article 31 res judicata issue separately from Article 46 property confiscation. |
| `pilot_kosovo_011` | **accept** | Accept: KI105/24 p.13 §§56–57 supports undisclosed municipality appeal response, adversarial Article 31 violation, declaratory remedy, and no annulment. |
| `pilot_kosovo_012` | **accept** | Accept: KI108/22 p.28 operative II–IV establishes Article 31 hearing violation, appellate invalidation and remand, without later merits determination. |
| `pilot_comparative_001` | **accept** | Accept: indexed Albania Article 18(1), p.9, states all are equal before law; snapshot qualification is evaluator scope, not required answer boilerplate. |
| `pilot_comparative_002` | **accept** | Accept: indexed Germany Article 5(2), p.8, separately supports general laws, youth protection and personal honour; version locked to 2014 snapshot. |
| `pilot_comparative_003` | **accept** | Accept: Albania p.9 Article 18 and Germany p.7 Article 3 together cover equality principles and German duty to promote actual women–men equality; AND both sources. |
| `pilot_comparative_004` | **accept** | Accept: Albania p.9 Article 22(3) prohibits prior censorship; Germany p.8 Article 5(1) says there shall be no censorship; source-specific formulations retained. |
| `pilot_kosovo_013` | **accept** | Accept corpus-relative negative: KI108/22 p.28 orders retrial and a report but supplies no later Special Chamber merits judgment; case/proceeding aliases yielded no later outcome in the reviewed frozen set. |
| `pilot_kosovo_014` | **accept** | Accept corpus-relative negative: KI121/23 p.22 §99 expressly leaves merits undecided; KI106/25 and KI124/24 are precedent citations, not later compensation awards. |
| `pilot_kosovo_015` | **accept** | Accept corpus-relative negative: KI115/24 p.25 §119 calls for further salary-entitlement assessment; no subsequent award amount appears in the reviewed corpus. |
| `pilot_kosovo_016` | **accept** | Accept corpus-relative negative: KI04/24 p.36 sets 1 June 2026 merits-decision deadline; it does not establish that a later Special Chamber merits decision actually issued. |
| `dev_kosovo_001` | **accept** | Accept: KI113/21 p.30 §§97–98, pp.40–41 §143, pp.42–43 operative II–III distinguish Article 36 privacy violation from Article 31 non-violation; English Article 36 caption error is not a new legal outcome. |
| `dev_kosovo_002` | **accept** | Accept: KI156/20 pp.55–56 §§224–226/operative II covers territorial jurisdiction, finality/legal certainty and expert-evidence/equality-of-arms objections; all are issue-specific Article 31 non-violations. |
| `dev_kosovo_003` | **revise** | Revise fact-unit metadata: “No unconstitutional property interference” and “No Article 46 violation” are one legal outcome and currently count it twice. Merge into one mandatory fact; retain trademark-not-cancelled qualifier. KI159/20 pp.33–34 supports the merged answer. |
| `dev_kosovo_004` | **accept** | Accept: KI185/21 p.54 §§282–283 supports no Constitutional Court compensation-setting power and possibility of fair compensation from regular courts; exclude disputed 7/9 August licence expiry and any assumption of payment. |
| `dev_kosovo_005` | **revise** | Revise question/answer coverage: question asks which constitutional right was infringed but KI278/23 p.42 operative III finds BOTH Articles 31 and 46, not Article 31 alone. Change “which constitutional right” to “which constitutional rights” and add Article 46 as mandatory; keep final/enforceable KPCC decision and implementing agencies. |
| `dev_kosovo_006` | **accept** | Accept: KI278/23 p.40 §§190–192 rejects Article 24 comparison for lack of evidenced similarly situated persons or disparate comparable reconstruction/registration outcomes. |
| `dev_kosovo_007` | **accept** | Accept: KI159/25 p.28 §140 found no Article 31 court-established-by-law violation, whereas p.29 §145 found an Article 31 reasoned-decision violation. Do not collapse distinct issues. |
| `dev_kosovo_008` | **accept** | Accept: KI237/24 pp.28/30 §119 and operative II state no violations of Articles 31, 32 or 54; latter claims derivative/ungrounded. |
| `dev_kosovo_009` | **accept** | Accept: KI214/23 pp.25/27 §§119–120 and operative II identifies failure to lift restrictions or initiate expropriation, causing Article 46 impairment; not property-merits judgment. |
| `dev_kosovo_010` | **accept** | Accept: KI266/24 pp.24–25 §§101,104–107 supports binding final AmCham award reopened absent compelling reason, Article 31 res judicata; no fresh commercial merits ruling. |
| `dev_kosovo_011` | **accept** | Accept: KI214/23 p.25 and KI185/21 pp.47–48 together establish distinct omissions (municipal planning/expropriation versus prematurely withdrawn valid licence). Do not grade conflicting exact expiry date. |
| `dev_kosovo_012` | **accept** | Accept: KI172/23 p.26–27 and KI184/23 p.18 discuss excessively formal ratione valoris threshold applications and Article 31 access to court; neither determines underlying merits. Both source families present. |
| `dev_comparative_001` | **accept** | Accept: Poland p.12 Article 45(2) contains five independently gradable closure grounds and the separate public-pronouncement safeguard. None may be omitted for strict success. |
| `dev_comparative_002` | **accept** | Accept: Finland p.10 Section 21 supports five separately gradable statutory guarantees, including residual fair-trial and good-governance protections; do not omit category five. |
| `dev_comparative_003` | **accept** | Accept: indexed Slovenia Article 23 p.9 says without undue delay; Croatia Article 29 p.10 says within a reasonable term. Both source wording variants covered. |
| `dev_comparative_004` | **accept** | Accept: Croatia p.10 Article 29 covers counsel, choice, free communication and conditional publicly funded representation; Spain p.9 Section 24 covers defense and lawyer assistance; do not conflate conditions. |
| `dev_kosovo_013` | **accept** | Accept corpus-relative negative: KI113/21 p.42 §§149–151 allows separate redress but neither original judgment nor corpus precedents establish an actual later ordinary-court SMS-privacy award or amount. |
| `dev_kosovo_014` | **accept** | Accept corpus-relative negative: KI185/21 p.54 §§282–283 permits seeking compensation, but no payment or amount to CO COLINA for the unexpired period is established in the frozen texts. |
| `dev_kosovo_015` | **accept** | Accept corpus-relative negative: KI278/23 p.42 directs implementation/report by 21 March 2026; KI266/24 cites the principle, not actual municipality compliance date. |
| `dev_kosovo_016` | **accept** | Accept corpus-relative negative: KI159/20 pp.33–34 resolves earlier signs dispute; unrelated Skënderbeu school citations in KI105/24 and KI12/26 do not establish a later trademark lawsuit outcome. |
