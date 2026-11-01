# Supplied final-test gold-review preparation

`batch1_source.zip` contains the supplied 20-question preparation.
`batches234_source.zip` contains the remaining 60 questions and a combined
80-question proposal. These local ZIP copies use neutral labels for the
evidence note and annotation-correction fields. The question, evidence, and
decision values are preserved; the ZIPs are review inputs, not approved gold.
Their `author_decision` fields are all pending.

Run `derived/.venv/Scripts/python.exe derived/validate_final_test_prepared_gold.py`
to build the repository-checked review artifacts under
`derived/benchmark/gold_candidates/final_test_2026-11-01/`.

The input ZIPs used normalized recovered text and lacked the Italy adjusted
text. The validator pins the actual repository source bytes, resolves Italy,
corrects six substantive span anchors, removes edge whitespace/page artifacts,
and checks complete span text against the frozen PDF extraction. It does not
approve legal sufficiency or a negative corpus-absence claim. It also
reproduces the supplied negative-question regex hit sets across all 66 local
texts; lexical agreement remains a review aid, not proof of absence.
