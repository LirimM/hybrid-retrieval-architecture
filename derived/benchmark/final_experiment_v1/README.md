# Full fresh experiment

All 480 main A–D answers, 240 stability responses, 96 oracle generations and
160 controlled-performance responses were freshly collected under the prepared
locks. Retrieval controls contain 600 requests, including 24 negative oracle
requests with no generated answer. Excluded warmups remain in the working archive.

Read `main_answers.md` to compare each question's A–D prose. `main.json.gz` and
`repeat_1.json.gz` through `repeat_3.json.gz` preserve complete native records.
`research/` contains raw control/performance archives and operational summaries.
`source_snapshot.zip` preserves the exact locked source bytes.

Blinded annotation packets are separated under `reviews/main/pilot`,
`reviews/main/development`, and `reviews/main/final_test`; repeats have separate
packets. Review contexts before generated answers. Keep `mapping_private.json`
hidden during review. No identity or review-date fields are required.

Mechanical evidence/timing results are in matching `metrics/` directories.
Correctness, grounding, context sufficiency and nDCG remain null until new labels
are adjudicated. The primary retrieval comparison uses only the 52 answerable
Kosovo final-test questions; repeated responses do not add independent questions.
Do not pool pilot/development with held-out estimates.
