# Fresh A–D development probe — 24 October 2026

All 11 fact-described Kosovo draft questions were sent through A (standalone), B (dense Chroma), C (hybrid retrieval), and D (hybrid retrieval plus the provisional Kosovo graph). The [exact 44 answers](fresh_11_abcd_answer_review.md) and [44-row mechanical diagnostic](fresh_11_abcd_context_diagnostics.csv) come from one new raw run at ignored `../artifacts/candidate/qa/fact_described_smoke_11_v6_fresh_abcd.json`; the question drafts were kept outside the searchable corpus. The 66-document corpus hash, 6,450-chunk index, Qwen3.5 4B model digest, and generation options (`temperature=0`, `num_ctx=8192`, `num_predict=768`) were consistent across the 44 answers. D used graph hash `05cdd2ac1424e475b7d2702daa9a77337a42c97804fc878ce27ec918b608a017`. B/C/D used their defined retrieval and evidence-packing paths under the common eight-span/3,000-token limit; A used no retrieved context.

The answer text is **identical on all 11 questions per system** to the previously saved A/B/C v3 and D v5 outputs. This new run confirms that combining those earlier outputs did not change the observed answer text, although their earlier provenance was mixed. The run needed a transport-only resume after Windows loopback socket exhaustion: the first 42 answers were already saved, and C/D on `_011` completed after the API was restarted. The model, corpus, graph, question wording, and generator settings stayed fixed. The current raw `started_utc` was overwritten by the old runner on resume and marks its last attempt; the file was first saved at approximately 21:34 UTC and completed at 22:12 UTC on 23 October. The runner now preserves its start field on future resumes.

| System | Abstentions | Target judgments in final context | Complete **draft** evidence set in final context |
|---|---:|---:|---:|
| A | 4/11 | 0/11 | 0/11 |
| B | 1/11 | 11/11 | 2/11 |
| C | 0/11 | 11/11 | 2/11 |
| D | 0/11 | 11/11 | 11/11 |

For a **provisional core-fact reading**, `Full` means the answer states the requested draft facts without a material contradictory outcome. It does not certify all qualifications, extra claims, or citation support. `Partial` misses a requested fact. `No` means a wrong answer or abstention. The disputed licence-date question `_004` is on hold and excluded from the denominator.

| Question | A | B | C | D | Main remaining issue |
|---|---|---|---|---|---|
| `pilot_kosovo_001` | No | Full | Full | Full | B adds a separate Article 31 finding. |
| `pilot_kosovo_006` | No | No | Full | Full | A/B identify the wrong communication or principles. |
| `dev_kosovo_001` | No | Full | Full | Full | The English operative Article 36 label still needs source review. |
| `dev_kosovo_003` | No | No | Full | Full | A/B deny or miss the Court's Article 46 outcome. |
| `dev_kosovo_004` | Hold | Hold | Hold | Hold | The judgment gives conflicting 7/9 August expiry dates. |
| `dev_kosovo_005` | No | Full | Full | Full | A invents another case. |
| `dev_kosovo_006` | No | Full | Full | Full | A gives an unsupported comparator account. |
| `dev_kosovo_008` | No | No | Partial | Full | C omits Article 32; D names Articles 31, 32, 54. |
| `dev_kosovo_009` | No | Full | Full | Full | A abstains. |
| `dev_kosovo_010` | No | Partial | Partial | Full | B/C omit the substantial-and-compelling-reason test. |
| `dev_kosovo_011` | No | Partial | No | Partial | D omits the limit to the unexpired licence period despite complete context. |
| **Full core facts, excluding `_004`** | **0/10** | **5/10** | **7/10** | **9/10** | **Not a grounded-accuracy score.** |

This is a selected development set whose draft evidence anchors were used in the provisional graph. Its D evidence coverage and provisional core-fact lead are useful debugging signals, but they cannot establish generalization or a graph-specific causal benefit. Gold facts, alternative complete evidence sets, source authority, and graph assertions still require thesis-author review. No claim-by-claim citation support or strict grounded-accuracy score has been adjudicated. The 80 final-test questions must be written and frozen independently after the corpus and graph are reviewed.

Reproduce the saved checks from the repository root:

```powershell
derived/.venv/Scripts/python.exe derived/evaluate_development_runs.py --run derived/artifacts/candidate/qa/fact_described_smoke_11_v6_fresh_abcd.json --output derived/benchmark/fresh_11_abcd_context_diagnostics.csv --check
derived/.venv/Scripts/python.exe derived/prepare_smoke_answer_review.py --input derived/artifacts/candidate/qa/fact_described_smoke_11_v6_fresh_abcd.json --output derived/benchmark/fresh_11_abcd_answer_review.md --title 'Fresh same-run A–D answers for eleven development questions' --check
```
