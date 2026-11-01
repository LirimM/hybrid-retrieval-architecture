# Pilot/development gold status

**40/40 author accepted and frozen. The combined benchmark now has 120/120 frozen reference/evidence records.** The pilot/development snapshot contains 32 answerable questions, eight corpus-relative negatives, 32 complete E1 sets, 87 answerable spans, eight negative premise spans, and 78 approved fact atoms.

Gold hash: `15343ec485cfacdd75e526c49d97a4a13bd36ff33f3b660ae1b8076d0e9df5d3`

The final author confirmation resolves dev_kosovo_003 to one Article 46 outcome, retaining that the registration was neither revoked nor cancelled. It accepts dev_kosovo_005's plural rights question, the dated KPCC decision, Articles 31 and 46, final/binding status, named implementing institutions, and the distinction between an order and actual compliance. All other 38 records preserve their accepted question/fact/qualification content.

Use `pilot_development_gold_final_author_decisions.csv`, `pilot_development_gold.json`, and `pilot_development_gold_freeze.json` for current status. The earlier 38-accept/two-revise ledger and confirmation template remain historical source-review snapshots. The approved 40-item rubric is in `pilot_development_scoring_rubric_v1.md`.

The 80 final-test gold records retain hash `b89b4b63be9f1bf0397fc8f12e0a4a556da35f3118b73b2efc65f3e96dd57ce2`. `benchmark_gold_120_manifest.json` pins both gold artifacts and the 20/20/80 split membership: 96 answerable questions and 24 corpus-relative negatives. All complete sets remain within the common packing budget (pilot/development max 8 spans and 1252 estimated tokens).

Verify with `derived/.venv/Scripts/python.exe derived/freeze_pilot_development_gold.py check`. A differing freeze is never overwritten. Reference/evidence gold is complete; evaluator implementation, final-test atomic scoring units/rubric, configuration lock, and common A–D runs remain. This freeze does not generate model answers or final accuracy results.
