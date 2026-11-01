# Final-test gold status

**80 author accepts; 80 final-test records frozen.** The snapshot contains 64 answerable questions, 16 corpus-relative negatives, 76 alternative complete evidence sets, 155 answerable spans, and 27 negative premise spans. Every approved question, reference fact, and qualification matches the submitted final decisions.

Gold hash: `b89b4b63be9f1bf0397fc8f12e0a4a556da35f3118b73b2efc65f3e96dd57ce2`

The source corpus, vector content, graph, protocol, exact source bytes, character offsets, quote hashes, and accepted-decision ledger are pinned in `final_test_gold.json` and `final_test_gold_freeze.json`. Negative search records reproduce 78 expressions across all 66 canonical texts. All evidence sets fit the project packing estimate (largest: 1619 tokens; at most 5 spans).

FT-B2-16 uses Italy Article 24 `[9151,9539)` on PDF p.10 and Germany Article 19(4) on PDF p.12 as one required two-document set. The Italy negative premise in FT-B1-20 is also anchored to canonical indexed text. Negatives assert only that the precise fact is not established by the frozen corpus.

The earlier preparation and reconciliation artifacts retain their historical pending/proposal status. The current accepted ledger is `final_test_gold_author_decisions.csv`. Rebuild checks refuse to replace a different freeze. Run `derived/.venv/Scripts/python.exe derived/freeze_final_test_gold.py check` to verify current files and sources.

Final-test source/evidence review is complete. Before the common 120-question A–D measurement, prepare and approve the 40 pilot/development gold records, implement the answer-scoring rubric and evaluator, then lock system settings and run the experiments. This snapshot preserves approved fact text without inventing new atomic scoring weights. No final-test system outputs have been generated as part of this freeze.
