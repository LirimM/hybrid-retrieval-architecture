# Final-test Batch 1 — gold-evidence author approval sheet

**Status:** prepared, **not gold**, 20 reviewed proposals (16 answerable + 4 corpus-relative negatives). Question text left unchanged.

Frozen corpus hash: `9fbd2bc2a9dea4c6bf486befd32d3d6d72d0fc8fd00ffd3590debfbbc5aa6733`. Proposed evidence offsets are Unicode character ranges `[start,end)` of the recovered adjusted text, with per-text SHA in JSON. They are **not** UTF-8 byte positions.

All candidate original PDF file SHA-256 hashes verified. Italy requires the 51-page PDF with SHA starting `ccff9bad`, *not* the other 9-page Italy PDF. Its adjusted text was not recovered, so it has a page-text offset only. The candidate PDF page-text hashes were not independently reproduced.

## Focused author approvals

1. **FT-B1-01 citation fix:** move the alleged KI196/21 operative citation to PDF **p.21**; §74 on **p.19** independently states the invalidation. Approve E1 or alternate E2.
2. **FT-B1-06 citation fix:** KI49/20 Article 24 non-examination is **§83 on p.18**. **§84 on p.19** is the Article 31 summary, not the Article 24 source.
3. **FT-B1-12 legal attribution:** approve the distinction Article 224(1) (KI106/25) vs 224(2) (KI121/23) as **the Constitutional Court’s reasoning**, not a Supreme Court concession on facts.
4. **FT-B1-13 Article 25 generalization:** approval should confirm case-specific custody/investigation circumstances, not a rule exempting deaths outside detention from investigation.
5. **FT-B1-09 / FT-B1-19 time and actor:** the Tax Administration sent a Serbian **draft audit** translation on 21 July 2023; it is not proof of a later Serbian Commercial Court judgment.
6. **FT-B1-17 through FT-B1-20 negative labels:** approve only *not established in frozen 66 documents*, not *did not occur*. The exact Italy implementing income ceiling is a deliberately out-of-corpus fact.
7. **Italy provenance limitation:** no `constitution_italy.txt` in recovered Library; confirm the repository source remains the verified 51-page Italy PDF; a text-offset span needs the repository adjusted file before freeze.

## Row-by-row preparation

| ID | Proposed decision | Complete E1 sources and anchors | Specific review note |
|---|---|---|---|
| FT-B1-01 | revise_citation | KI196-21.pdf §68,69 p.18 [`54393:56202`]; KI196-21.pdf §74 p.19 [`58668:59134`] | Correct operative-clause citation: it is KI196/21 PDF p.21, NOT p.19. E1 §§68-69 p.18 + §74 p.19 is otherwise complete; E2 adds operative II–IV p.21. |
| FT-B1-02 | accept | KI202-25.pdf §68,69,70,71,72 p.15 [`46925:49624`]; KI202-25.pdf II–before V operative p.16 [`50381:51021`] | §§68–72 p.15 establishes non-disputed employment, unresolved start/duration and hearing; operative II–IV p.16 invalidates/remands only appellate decision; do not score salary claimed as awarded. |
| FT-B1-03 | accept | KI241-23.pdf §83,84 p.16 [`52613:53783`]; KI241-23.pdf §87,88 p.17 [`54533:54973`]; KI241-23.pdf II–before VII operative p.18 [`55740:56693`] | §§83–84 p.16 (access-to-court only), §§87–88 p.17 (exceptional anonymity reasons lacking), operative II–VI p.18 (distinct opposite decisions). |
| FT-B1-04 | accept | KI322-25.pdf §75 p.16 [`53138:53753`]; KI322-25.pdf §78 p.17 [`54801:55614`]; KI322-25.pdf §80,81 p.17 [`56431:57531`] | §75 p.16 Article37(2) comparison; §§78,80–81 p.17 access to substantive judicial review. Constitutional Court did not decide guideline legality/damages. |
| FT-B1-05 | accept | KI41-22.pdf §65,66,67,68 p.18 [`57116:59432`]; KI41-22.pdf §70 p.19 [`59888:60726`]; KI41-22.pdf §80 p.21 [`70499:71982`] | §80 p.21 is independent complete alternative E2; E1 §§65–68 p.18, §70 p.19, §80 p.21. No across-the-board requirement to hold every appellate hearing. |
| FT-B1-06 | revise_citation | KI49-20.pdf §79,80,81,82,83 p.18 [`53883:56351`]; KI49-20.pdf §84 p.19 [`56365:56899`] | Article 24 NON-examination is in §83 on PDF p.18; §84 p.19 recaps Article 31 violation and is not the Article24 basis. Keep expected facts, correct citation wording and support attribution. |
| FT-B1-07 | accept | KI19-26.pdf §59,60,61,62,63 p.17,18 [`54925:58796`]; KI19-26.pdf §66,67 p.18 [`60496:61101`]; KI19-26.pdf II–before III operative p.20 [`67982:68197`] | §§59–63 p.17, §§66–67 p.18, operative II p.20 support inability to autopsy, evaluated expert evidence and no contrary-to-Article25 finding. No independent negligence decision. |
| FT-B1-08 | accept | KI64-23.pdf §92 p.19 [`56315:56687`]; KI64-23.pdf §95,96,97 p.19,20 [`57201:59169`]; KI64-23.pdf §103 p.20 [`60769:60940`]; KI73-24.pdf §123 p.28,29 [`97462:98544`]; KI73-24.pdf §126 p.29 [`99898:100472`] | Complete AND-set spans KI64/23 §§92,95–97,103 and KI73/24 §§123,126. KI73/24 eight judicial decisions (not mere docket inactivity); KI64/23 >14 years without first-instance merits. |
| FT-B1-09 | accept | KI136-24.pdf §24 p.4 [`9298:9584`]; KI136-24.pdf §96 p.23 [`75428:76925`]; KI136-24.pdf §99,100,101 p.24 [`78055:80968`] | Keep distinct 21 July 2023 translated DRAFT (KI136/24 §24 p.4) versus untranslated final audit, appeal decision and court process (§§96,99–101 pp.23–24); no postjudgment delivery. |
| FT-B1-10 | accept | KI180-25.pdf §49 p.12 [`35861:36774`]; KI180-25.pdf §52,53 p.12 [`38035:39014`] | §§49,52–53 p.12 and alternate operative II–IV p.13; retrospective review right despite expiry, Arts29(4),32; no finding on original detention legality. |
| FT-B1-11 | accept | KI272-23.pdf §35 p.8 [`20591:21219`]; KI272-23.pdf §37,38 p.8 [`22345:23717`]; KI272-23.pdf §41 p.9 [`24875:25303`] | §§35,37–38 p.8 and §41 p.9 support postal date 23 Oct within eight days, Article32 violation. Clerical-error hypothesis not proven; avoid scoring docket-number variant. |
| FT-B1-12 | accept_with_legal_guard | KI106-25.pdf §73,74,75,76 p.20 [`65383:67423`]; KI121-23.pdf §91 p.20,21 [`65872:66569`]; KI121-23.pdf §96 p.21 [`69367:69836`]; KI121-23.pdf §100,101,102 p.22 [`71858:73162`] | Cross-case AND set: KI106/25 §§73–76 p.20 (224(1) correct substantive-law application on fixed facts) vs KI121/23 §§91,96,100–102 pp.20–22 (224(2) remand/adequate reasons). Wording is the Constitutional Court’s characterization, NOT an express Supreme Court admission. |
| FT-B1-13 | accept_with_legal_guard | KI111-25.pdf §151,152,153,154,155 p.31 [`102756:104231`]; KI19-26.pdf §59,60,61,62,63 p.17,18 [`54925:58796`]; KI19-26.pdf §66,67 p.18 [`60496:61101`] | Cross-case AND set: KI111/25 §§151–155 p.31 and KI19/26 §§59–63 p.17, §§66–67 p.18. Death outside de facto custody + known disease is fact-specific; no categorical investigative exemption. |
| FT-B1-14 | accept | Austria.pdf Constitution Art 7 1. p.5 [`3495:3853`] | Austria 2013 indexed snapshot Art7(1) p.5 only; distinguish separate gender obligations in Art7(2). |
| FT-B1-15 | accept | Belgium.pdf Constitution Article 10 p.6 [`3239:3502`]; Luxembourg.pdf Constitution Article 10bis p.6 [`2175:2380`]; Luxembourg.pdf Constitution Article 11 1. p.6 [`2380:2648`] | Both indexed snapshots required: Belgium Art10 p.6 and Luxembourg Arts10bis,11(2) p.6; Belgium law-created civil/military exceptions, Luxembourg rule for non-Luxembourgers. |
| FT-B1-16 | accept | Hungary.pdf Constitution Article XXIV 1. p.15 [`35893:36135`] | Hungary ArtXXIV(1) p.15 administrative authorities only; XXIV(2) damages and ArtXXVIII criminal trial excluded. |
| FT-B1-17 | accept_corpus_relative | KI202-25.pdf §68,69,70,71 p.15 [`46925:49416`] | No judicially established Fazli Ademi employment commencement date in frozen sources; §68–71 p.15 requires determination in subsequent hearing. Do not answer categorically no later judgment exists. |
| FT-B1-18 | accept_corpus_relative | KI64-23.pdf II–before IV operative p.22 [`62946:63578`] | KI64/23 operative III p.22 orders report by 29 February 2024. A deadline is not actual report or compliance; no indexed report date. |
| FT-B1-19 | accept_corpus_relative | KI136-24.pdf §99,100,101 p.24 [`78055:80968`]; KI136-24.pdf II–before IV operative p.25 [`81698:82445`] | KI136/24 §101 p.24 & operative p.25 impose Serbian-language protections and report deadline; July 2023 draft translation by TAK is NOT subsequent Commercial Court decision. |
| FT-B1-20 | accept_corpus_relative_with_provenance_limit | Italy.pdf Art. 24 PDF extraction p.10 [PDF page only] | Correct canonical Italy PDF SHA = ccff9bad..., 51 pages, Art24 on PDF p.10; 9-page similarly-named Italy.pdf is WRONG snapshot. Italy adjusted-text file unavailable; PDF Art24 establishes no annual legal-aid income ceiling. Author should confirm dated implementing-law fact is intentionally out-of-corpus. |

## Evidence-set rules

- An E1 set is conjunctive (all of its spans must collectively cover the question); alternative E2 sets, where present, are disjunctive (E1 **or** E2). Multi-document questions require **both** source PDFs in a complete set.
- Original PDFs substantiate page locations; exact ranges were taken from indexed-source TXT (except Italy). Independent exact offset + quote hash verification against the actual repository `adjusted_text` artefacts remains a freeze prerequisite.
- Negative anchors establish the known prior order/legal baseline but are **not** positive gold evidence for the absent subsequent fact.
- No A–D model outputs were consulted, and batches 2–4 retain their previous pending status.
