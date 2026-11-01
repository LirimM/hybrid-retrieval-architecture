# Pilot/development gold proposals — author approval pending

**Historical preparation snapshot:** the later review records 38 accepts and
two requested revisions, now applied. Use the [current two-record follow-up](../pilot_development_reviewed_2026-11-01/README.md)
and [active gold-decision ledger](../../pilot_development_gold_author_decisions.csv).
Only the two amended records await confirmation. The pending fields below
describe this earlier preparation stage.

Start with [focused_author_review.md](focused_author_review.md), read the
[40-row review sheet](pilot_development_gold_review_40_repository_checked.csv),
and fill [the author sign-off CSV](pilot_development_author_signoff_40.csv).
The [reference JSON](pilot_development_gold_candidates_40_repository_checked.json)
contains proposed atomic facts, complete E1 sets, exact source quotes/offsets,
and negative premise evidence. Review [the scoring rubric](scoring_rubric.md)
once alongside the per-question decisions.

The [validation report](validation_report.md), [span checks](span_checks_40.csv),
and [negative searches](negative_corpus_search_40.json) describe mechanical
verification. Source matches and lexical absence do not establish legal
sufficiency or author approval. The 40 decisions remain pending.

Reproduce with:

`derived/.venv/Scripts/python.exe derived/prepare_pilot_development_gold.py --check`

The builder refuses to reset an edited sign-off ledger. After review, import
the returned decisions separately before freezing gold. The accepted question
wordings and the 80-record final-test gold snapshot are preserved.
