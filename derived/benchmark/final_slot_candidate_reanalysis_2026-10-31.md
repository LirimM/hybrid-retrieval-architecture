# Final open-slot candidate reanalysis — 31 October 2026

These decisions concern candidate text, not frozen gold. They were made without inspecting final A–D outputs. The 66-source corpus, graph, and evaluation protocol remain unchanged. SHA-256 checks confirmed that the three original PDFs cited below match their entries in `derived/review/final_corpus_manifest.json`.

## XC-08 — retain with a narrower question and explicit dependence

**Proposed final-test stem:** “In KI124/24 and KI159/25, how did the applicable jurisdictional statutes affect the Constitutional Court’s separate court-established-by-law assessments?”

**Classification:** Kosovo answerable, cross-case, explicit case IDs. Both judgments are necessary. KI124/24 asks which court could *resolve the conflict between courts*; KI159/25 asks whether the Special Chamber had *jurisdiction over the underlying claim*.

**Required facts:**

1. In KI124/24, Article 13(7) of Law No. 08/L-015 on the Commercial Court, effective before the challenged Court of Appeals decision, assigned a conflict between that court and another court to the Supreme Court. The Court of Appeals decided the conflict itself; the Constitutional Court found a violation of Article 31’s court-established-by-law principle. Original PDF pp. 14–15, §§62–65.
2. In KI159/25, the Special Chamber’s Article 5 jurisdiction under Law No. 06/L-086, read with the PAK definitions and administrative-authority provisions in Law No. 04/L-034, did not cover the claim against Stone Castle Vineyards and Winery because the company was not under PAK administration. The Basic Court in Gjakova, Rahovec branch, and then the Court of Appeals had jurisdiction. The Constitutional Court found **no court-established-by-law violation on this allegation**. Original PDF p. 28, §§135–140.

**Qualification:** KI159/25 separately found an Article 31 violation for insufficient Supreme Court reasoning (original PDF p. 29, §§144–145). The answer must not call the entire judgment an Article 31 non-violation. Neither judgment resolves the underlying employment or ownership entitlement.

**Dependence:** FT-B2-01 already asks for KI124/24’s conflict-resolution institution, and development `dev_kosovo_007` asks for KI159/25’s two Article 31 outcomes. XC-08 adds the comparison of different statutory jurisdiction tests, but it reuses a required fact from FT-B2-01. Keep both questions in the same final-test dependency/family analysis and report the repeated fact. If the author judges that dependence too strong, use the protocol’s pre-freeze reallocation to a distinct Kosovo direct-factual item; do not fill the slot with XC-07, which repeats XC-01’s KI121/23 revision-power fact.

**Disposition:** Source-supported candidate for author adjudication; not accepted gold. Its proposed source pages were checked in the original PDFs and adjusted text. Full gold fact/qualification sets and exact adjusted-text offsets still need mechanical validation.

## NEG-C02 — replace the Austrian employment statistic

**Proposed final-test stem:** “Which Austrian statutes and provisions, by title and section number, regulate the details of Austrian Sign Language recognized in Article 8(3) of the indexed Austrian Constitution?”

**Classification:** Constitution, corpus-relative unanswerable, implementing-law detail. The indexed Austria 1920/reinstated 1945/revised 2013 PDF expressly recognizes Austrian Sign Language and says its details are regulated by laws (original PDF p. 5, Article 8(3)). It does **not** identify the laws or their section numbers. An all-66-text search found the exact expression “Austrian Sign Language” only in `constitution_austria.txt`; other constitutions’ sign-language provisions do not identify Austrian implementing statutes. No indexed source found supplies the requested Austrian title-and-section citations. This is an absence within the frozen corpus, not a claim that Austria lacks such legislation.

The submitted stem’s leading “Within the frozen 66-document corpus” is removed under evaluation-protocol Amendment 3. Corpus scope and answerability belong in evaluator metadata, with one common instruction for A–D. The question does not assert that a particular implementing statute exists; the gold response should explain that the indexed sources do not identify one.

**Disposition:** Prefer this source-near candidate over both the prior municipal disability-employment statistic and the tentative Finland appeal-deadline alternative. Provisional until the negative search/adjudication record and author decision are attached to the final register.

## Remaining freeze work

With XC-08 and the revised NEG-C02, the planning pool has text for **64 answerable and 16 negative final-test slots**, giving 80 candidate stems, plus the 40 existing pilot/development drafts. This is coverage of proposed question text, **not 120 approved questions**. Consolidate the external review sheets into one repository register, resolve all `revise`/`reject` decisions, have the author approve the final wording and answer facts, validate source hashes and complete evidence offsets, then hash and freeze gold before the common A–D run. Do not infer approval from this source check.
