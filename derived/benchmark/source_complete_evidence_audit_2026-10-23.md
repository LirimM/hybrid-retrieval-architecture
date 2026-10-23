# Source-complete development evidence audit — 23 October 2026

This is a correction to the provisional `dev_kosovo_011` evidence annotation, not a frozen benchmark result. The expected answer distinguishes the Gjakova planning restriction from the games-of-chance licence revocation, including the absence of compensation or a transitional period and the limit to the licence's unexpired term.

The former four-span draft set included KI185/21 pages 48 and 55. Those passages state the Article 46 outcome and the unexpired licence period, but do **not** state the no-compensation/no-transition reason. Rendered original [KI185/21 page 47](../../resources/constitutional_court_decisions/KI185-21.pdf) contains Court paragraph 249, which states that the immediate revocation provided neither compensation nor a transitional period. Its exact adjusted-text offset is `165283:165498` and indexed chunk is `50251e76828df2732c91a722`. The amended draft set and provisional graph assessment now include this fifth source-checked span; source-hash, original-PDF text, adjusted-text offset, chunk, graph SHACL, and retrieval checks pass. The original `resources/` PDF was not changed.

Under the corrected draft evidence definition, the preceding graph-v3 D packing run covered **10/11**, rather than its historical 11/11 claim. The old table is annotated as superseded. A focused run against graph hash `05cdd2ac1424e475b7d2702daa9a77337a42c97804fc878ce27ec918b608a017` and retrieval policy `candidate-assessment-issue-v2` included all five `_011` spans in eight passages. Its answer mentions no compensation or transition, but still omits that the Article 46 finding concerned the remaining valid-licence period. It also adds a true but unresponsive interim-measures detail. Thus complete context did not produce a complete answer.

The full eleven-question D rerun is in ignored `../artifacts/candidate/qa/fact_described_smoke_11_v5_source_complete.json`; [source_complete_11_d_answer_review.md](source_complete_11_d_answer_review.md) tracks exact answers, and [development_context_diagnostics.csv](development_context_diagnostics.csv) records mechanical A–D context checks. A/B/C outputs come from the earlier run with the unchanged 66-document corpus and generator; D uses the new graph hash and retrieval policy. The corrected draft-evidence coverage in the final context is A 0/11, B 2/11, C 2/11, D 11/11. The eleven D answer texts and evidence lists matched the prior packing run for nine questions. `_004` changed slightly and remains on hold; `_011` gained page 47 and changed materially. These are graph-overlapping development anchors, not independent retrieval scores or legal-accuracy rates.

| `_011` requested item | New D answer | Source support in packed context |
|---|---|---|
| Gjakova restriction and Article 46 finding | States the violation and municipal inaction | KI214/23 pp. 25, 27 (`E1`, `E2`) |
| Immediate licence revocation without compensation or transition | Stated | KI185/21 p. 47 (`E5`) and p. 48 (`E3`) |
| Finding limited to the remaining valid-licence period | **Omitted** | KI185/21 p. 48 (`E3`) |
| Interim-measures disposition | Added, though not requested | KI185/21 p. 55 (`E4`) |

This is a provisional source-linked answer review, not a completed claim-by-claim citation adjudication. The answer exposes only a global citation list (`E1`–`E7`), so it does not say which cited span supports each statement. The source itself has conflicting 7 and 9 August expiry dates, so `dev_kosovo_004` remains on hold. The new D logs separate generator time from API processing time; the median API processing time in this mixed development pass was 94.8 seconds, excluding client retries and therefore unsuitable as a final cold/warm latency estimate. No general D advantage follows from this selected development set or its graph-overlapping anchors.

Reproduce the graph and diagnostic checks from the repository root:

```powershell
.\derived\.venv\Scripts\python.exe derived\verify_development_questions.py
.\derived\.venv\Scripts\python.exe derived\verify_candidate_graph.py
.\derived\.venv\Scripts\python.exe derived\verify_candidate_graph_retrieval.py
.\derived\.venv\Scripts\python.exe derived\evaluate_development_runs.py --check
.\derived\.venv\Scripts\python.exe derived\prepare_smoke_answer_review.py --input derived\artifacts\candidate\qa\fact_described_smoke_11_v5_source_complete.json --output derived\benchmark\source_complete_11_d_answer_review.md --title 'Eleven fact-described questions — source-complete development D rerun' --systems D --check
```
