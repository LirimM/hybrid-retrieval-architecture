# Initial fact-described question smoke test — 22 October 2026

**Status:** development diagnostic, not confirmed gold or a thesis result. Exact A–D answers and mechanical context checks are in `initial_11_answer_review.md`; raw machine responses are in ignored `../artifacts/candidate/qa/fact_described_smoke_11.json` and the API's per-run logs. The submitted eleven-row review is retained in `review_inputs/`; two rows said `accept`, nine suggested revisions. Their revised wording was checked against indexed source text and incorporated. The formal 40-row decision ledger has no reviewer/date decisions yet.

## Setup

- Candidate corpus: 46 Kosovo judgments and 20 constitutions, 6,450 chunks; original PDFs unchanged.
- This smoke run used development graph v1, which included 20 isolated constitution document nodes. The later Kosovo-only graph v2 removed those nodes; these saved answers have not been rerun against v2.
- Generator: pinned local `qwen3.5:4b`; dense embeddings: pinned Nomic model.
- A: Ollama without retrieved evidence. B: dense Chroma RAG. C: BM25 plus dense hybrid and CPU reranker. D: the same baseline plus an **opt-in provisional development graph** and CPU reranker.
- The eleven retrieval screens used `/search` without reranking for B/C/D, top 20, Kosovo filter. Only the question text and common jurisdiction filter were sent to the API; source-case IDs and gold chunk IDs stayed in the evaluator.
- All eleven questions ran through full `/answer` A–D, including the normal C/D CPU reranker and eight-span, 3,000-token evidence packing. A judgment question mentioning Article 46 exposed a routing bug in the single-article evidence policy. The policy now detects judgment cues, and the affected C answer was rerun. The initial A prompt supplied no evidence and told the model to abstain whenever evidence was insufficient; all eleven A runs consequently returned empty abstentions. A now has a separate standalone prompt allowing answers from internal knowledge, and all eleven A answers were rerun. The pre-fix run is retained under ignored candidate QA artifacts. One transient Ollama HTTP 500 was retried successfully.

## Retrieval screen on the eleven questions

| Measure | B dense | C hybrid | D provisional graph |
|---|---:|---:|---:|
| All intended source judgments somewhere in top 8 | 11/11 | 11/11 | 11/11 |
| One complete draft evidence set in top 20 | 2/11 | 2/11 | 11/11 |
| One complete draft evidence set in top 8 | 2/11 | 1/11 | 7/11 |

All draft gold chunk IDs for these eleven questions are already provenance anchors on the provisional graph. Therefore D's 11/11 top-20 result is a technical wiring check, **not independent evidence of a graph advantage**. The development questions were drafted around those source annotations. The final test must be written after corpus and graph freeze, and the planned flattened-semantic-metadata control is needed to separate curated-information benefit from topology benefit.

## Full answer probes

| Question | A standalone | B dense RAG | C hybrid RAG | D provisional graph RAG |
|---|---|---|---|---|
| Prishtina de facto confiscation (`pilot_kosovo_001`) | Incorrectly answered ECHR Article 6 instead of Kosovo Constitution Article 46. | Answered Article 46; added the separate Article 31 finding beyond the asked issue. | Answered Article 46, focused on the asked issue. | Answered Article 46, but cited two unrelated KI278/23 passages as well as relevant KI02/23 passages. |
| Gjakova land restriction versus early licence revocation (`dev_kosovo_011`) | Invented ECtHR cases and treated Article 46 as the Convention's enforcement provision. | Found both cases but did not state the licence judgment's Article 46 violation. | Incorrectly said the licence revocation did not violate Article 46. | Described the two interferences but did not state the Court's remaining-licence-period finding; some citations were to applicant claims and background rather than the operative finding. |

For the Prishtina question, B/C/D each packed the one required evidence chunk. For the cross-case question, **none** packed its full four-chunk draft evidence set; D packed one of four. This explains why finding both case documents did not yield a reliable comparison.

### All eleven A–D outputs

All 44 exact answers are preserved in `initial_11_answer_review.md`. This short table judges **requested content provisionally** against draft facts; it does not certify citation support or turn draft evidence into gold. `hold` means the source itself needs reconciliation.

| Question | A standalone | B dense | C hybrid | D provisional graph |
|---|---|---|---|---|
| `pilot_kosovo_001` Prishtina confiscation | Wrong: ECHR Article 6 | Article 46; extra separate Article 31 finding | Article 46 | Article 46; includes unrelated citations |
| `pilot_kosovo_006` COVID allowance | Invented video recording; wrong second principle | Wrong hearing case and principles | Ministry clarification; both principles | Ministry clarification; both principles |
| `dev_kosovo_001` SMS privacy/fair trial | Abstained with false article claims | Both outcomes | Both outcomes | Both outcomes |
| `dev_kosovo_003` trademark signs | Abstained but denied the Kosovo case existed | Wrongly claims no Court outcome | No Article 46 violation | No Article 46 violation |
| `dev_kosovo_004` licence dates | Abstained but denied the case existed | Wrong | Wrong | Later-passage 10 May–9 August dates; **hold** |
| `dev_kosovo_005` unenforced property decision | Invented Albanian/ECtHR case and rights | Correct decision and Article 31 | Correct decision and Article 31 | Correct decision and Article 31 |
| `dev_kosovo_006` unequal treatment | Vague comparator answer; wrong compensation premise | Missing comparators correctly identified | Correct | Correct |
| `dev_kosovo_008` defense counsel | Invented case; wrong articles | Mixed in unrelated medical-negligence case | Omits Article 32 | Omits Article 32 |
| `dev_kosovo_009` Gjakova omissions | Abstained | Both omissions | Both omissions | Both omissions |
| `dev_kosovo_010` final arbitration award | Reversed the reopening issue | Omits substantial-and-compelling-reason test | Omits that test | Includes finality and that test |
| `dev_kosovo_011` two property cases | Invented ECtHR cases and Article 46 meaning | Missing licence holding | Incorrectly says no licence violation | Missing the limited licence holding |

A abstained on 4/11 under the corrected standalone prompt, but three abstention texts also made unsupported claims. Its seven non-abstentions did not fully answer any question. B marked its `dev_kosovo_003` response `abstained=true` while also emitting an unsupported narrative; the flag and the actual text both need review. By a provisional **content-only** reading, excluding the disputed-date item, A covers all required facts on 0/10, B on 5/10, C on 7/10, and D on 8/10. These are selected development prompts with unconfirmed gold, so they are diagnostic counts, not comparative accuracy estimates.

In the final packed contexts, all target judgments were present for B/C/D on every question, but a complete *draft* evidence set was present in only 2/11 B, 2/11 C, and 6/11 D. Several answers matched the draft facts without the specified set, so the alternative evidence sets need independent rechecking before the plan's `AllEvidence@3000` metric is valid. Generated citations were checked for valid evidence IDs by the API, but claim-level support was not formally adjudicated. D's Prishtina answer illustrates this gap with unrelated valid citations.

## Review holds and next gate

KI185/21 itself gives licence expiry as **7 August 2019** in earlier factual passages and **9 August 2019** in later Article 46/remedy passages. The date question (`dev_kosovo_004`) now asks specifically for the later assessment and records the conflict; do not accept its answer as gold until source reconciliation. The remaining 29 pilot/development drafts, eight proposed unanswerable questions, document metadata, and graph assertions still need the planned review. Corpus and graph freeze precede construction of the 80 final-test questions. `development_scoring_notes.md` defines the proposed development rubric prompted by these failures. Use development questions to improve evidence packing, attribution, and controls; freeze the test and configuration before the final comparison.
