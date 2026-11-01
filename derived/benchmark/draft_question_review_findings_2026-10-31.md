# Review of the 40 pilot and development drafts — 31 October 2026

**1 November update:** The initial supplied review recorded 30 accept and ten
revise decisions. The ten changes were applied to the draft JSON and confirmed
by a follow-up review; `question_review_decisions.csv` now records 40 accept,
zero revise. See [the focused revision sheet](pilot_development_applied_revisions.md).
The KI185/21 compensation-route question uses p.54 §§282–283 spans and no
scored expiry date; Finland Section 21 includes its residual category. The
eight negatives are accepted as corpus-relative questions under the recorded
66-document audit, never as proof of real-world nonexistence. The original
review, negative audit, and confirmation are under
`review_inputs/pilot_development_2026-11-01/`. No gold record is frozen.

This is a **technical and source-linked review**, not frozen gold. The [40-row audit](draft_question_technical_audit.csv) provides each question's source pages, evidence-span count, and next action. The [original review sheet](question_review_sheet.md) has full wording and expected facts. The earlier 31 October finding that all 40 ledger rows were pending has been superseded by the 1 November import noted above. Earlier feedback on eleven fact-described prompts was incorporated into the drafts.

The detailed findings below describe the 31 October baseline. For the current
wording and evidence, use the focused revision sheet and regenerated 40-question
review sheet.

## Checks completed

- Both split quotas are intact: 20 pilot and 20 development; each has 16 Kosovo, four comparative, and four proposed negatives. The 32 answerable questions have source-linked evidence. All 41 development evidence quotations pass original-PDF page, adjusted-text offset, source hash, and indexed-chunk checks; pilot PDF/quote and chunk checks pass. Query-style labels and the generated review sheet reproduce.
- The 11 fact-described Kosovo prompts have no KI number in the question. This is a mechanical cue check, **not** confirmation that their fact descriptions uniquely identify the intended case. Ten of those are source-valid but still need uniqueness and answer-completeness review; `dev_kosovo_004` has the conflict below.
- The eight comparative drafts' source quotations and indexed snapshot labels pass source checks. Human review should still check that their expected fact lists and qualifications fully answer the wording. These are secondary transfer questions; the Kosovo D–C primary endpoint excludes them.
- The 21 other answerable drafts have valid source spans, but their full legal answer, wording, and qualifications remain to be independently approved. Graph-derived pilot anchors and previous system answers are not independent gold review.

## One substantive revision before gold

`dev_kosovo_004` asks for the remaining validity period of the KI185/21 games-of-chance licence and expects **10 May to 9 August 2019**. The same PDF says it was valid until **7 August 2019** in its factual history and again in the earlier Court assessment, while the later Article 46 discussion says **9 August 2019** (see original KI185/21 PDF and adjusted text around paragraphs 20, 103, 218, and 281–283). The current wording identifies the *later* assessment, so its draft answer is traceable, but it would invite inconsistent gold scoring against the same source. **Recommended decision: revise or exclude this item before gold.** Proposed replacement: “After the Article 46 finding in the Kosovo games-of-chance licence case, what compensation route did the Court say remained available to the applicant?” Expected facts: the Constitutional Court did not set compensation itself; the applicant could seek fair compensation before regular courts for the remaining valid-licence period. Rebuild its evidence set from paragraphs 282–283 and avoid an exact expiry date. Do not silently choose one date.

## Eight proposed negatives

The [negative alias screen](draft_negative_alias_screen.json) scans all 66 adjusted texts for source-specific names or proceeding IDs in addition to the existing 6,473-chunk case-number reference screen. The table lists *other* documents with plausible references; a hit is an inspection lead, and a zero is not proof of absence.

| Draft | Other-document leads | Finding from inspected leads | Decision still needed |
|---|---|---|---|
| `pilot_kosovo_013` | None for `AC-I-19-0213` or KI108/22 | No later merits decision located by those identifiers | Check later proceedings and answerability |
| `pilot_kosovo_014` | KI106/25 and KI124/24 cite KI121/23/Jahir Gashi | Inspected passages discuss court-established-by-law principles; no retrial compensation amount appears there | Check later compensation outcome |
| `pilot_kosovo_015` | None for Isa Gashi or KI115/24 | No later unpaid-salary award located by those identifiers | Check later award |
| `pilot_kosovo_016` | None for `AC-I-23-0613-A0001` or KI04/24 | No post-order Special Chamber merits outcome located by those identifiers | Check later merits outcome |
| `dev_kosovo_013` | KI18/25, KI185/21, KI64/23 cite KI113/21/Bukurije or Beauty Haxhimurati | Inspected passages use the case as precedent; no ordinary-court compensation amount appears there | Check later award, including applicant-name variant |
| `dev_kosovo_014` | None for CO COLINA or KI185/21 | The judgment says compensation *may be sought*; it does not establish an amount paid | Check actual later payment |
| `dev_kosovo_015` | KI266/24 cites KI278/23/Afërdita Nura-Lama | Inspected passage cites a legal characterization principle, not an implementation date | Check later implementation |
| `dev_kosovo_016` | KI105/24 and KI12/26 contain “Skënderbeu” | Those hits name a school, not the KI159/20 trademark litigation | Check later trademark proceedings |

These questions ask about events **after** the indexed judgments. They may be useful corpus-relative abstention tests, but the current searches do not certify unanswerability. For each, inspect any plausible later case or party/proceeding alias in the frozen corpus, then record either an answer with evidence (convert/rewrite), a supported corpus-relative negative (accept), or unresolved ambiguity (revise/reject). Do not infer a real-world absence from this 66-document corpus.

## Efficient author review order

1. Resolve `dev_kosovo_004` first; it cannot become date-based gold as written.
2. Adjudicate the eight negative rows using the alias screen, case-reference screen, and original PDFs. They have no certified gold answers yet.
3. Check the ten other fact-described prompts for a unique intended case and complete qualifications, especially the two Afërdita Nura-Lama questions (`dev_kosovo_005`/`006`) and the two-case property comparison (`dev_kosovo_011`).
4. Check the remaining 21 answerable drafts against the cited source pages and enter decisions. For a question already checked in the earlier eleven-row feedback, confirm its **current revised wording**.

The [evaluation protocol](evaluation_protocol_v1.md) fixes the metrics and freeze rules before final-test authoring. Do not use the development A–D outputs to decide which final-test questions to include.
