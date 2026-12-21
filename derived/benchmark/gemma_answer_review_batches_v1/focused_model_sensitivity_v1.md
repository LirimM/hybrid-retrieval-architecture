# Focused generator sensitivity: Qwen versus Gemma

This is a **descriptive answer-level comparison**, not the complete
claim/citation evaluation. Both models answered the same held-out questions
under systems A–D. Qwen used `qwen3.5:4b` and Gemma used
`gemma4:e2b-it-qat`. Qwen values use the accepted main-run final-test review
in `final_test_results_v1/per_response.json`. Gemma required-fact and
negative-scope judgments use the batch assessments and the focused
adjudication addendum in this directory. The user gave blanket approval for
the assistant to make the remaining judgments; those judgments were not
individually human-reviewed. No claim correctness, citation or grounding
values are inferred from these answer-level judgments.

## Full held-out set: 80 questions

The set has 64 answerable and 16 corpus-relative negative questions. Macro
required-fact recall averages the proportion of approved fact units present
in each answerable question, then averages questions equally.

| System | Qwen fact recall | Gemma fact recall | Gemma − Qwen | Qwen correct abstention | Gemma correct abstention |
|---|---:|---:|---:|---:|---:|
| A | 5.7% | 0.5% | −5.2 points | 0/16 | 1/16 |
| B | 41.1% | 43.6% | +2.5 points | 5/16 | 5/16 |
| C | 52.4% | 49.3% | −3.2 points | 3/16 | 4/16 |
| D | 54.7% | 45.9% | −8.8 points | 3/16 | 4/16 |

The [standalone vector figure](focused_fact_recall.svg) plots the fact-recall
columns for thesis use. Its caption states the differing review provenance.

The effect is **not uniformly large** across retrieval-assisted systems.
Gemma is slightly higher in B, slightly lower in C and more clearly lower in
D on fact recall. D exceeds A by 49.0 points with Qwen and 45.4 points with
Gemma, so the retrieval-assisted architecture still shows a large descriptive
gain over the no-retrieval baseline in both runs. Gemma C exceeds Gemma D by
3.4 points on this answer-level measure even though D has higher retrieval
evidence completeness; the extra evidence did not yield higher fact recall
for this generator in these questions.

## Post hoc 60-question sensitivity screen

The reproducible selection in `stratified_60_screen_selection.json` includes
12 answerable and three negative questions from each B1–B4 block: 48
answerable and 12 negative, each run through all four systems in both model
experiments. It was selected **after** the runs and initial assessments, so
it is exploratory. The full held-out set above is preferable for the thesis.

| System | Qwen fact recall | Gemma fact recall | Gemma − Qwen | Qwen correct abstention | Gemma correct abstention |
|---|---:|---:|---:|---:|---:|
| A | 5.5% | 0.7% | −4.9 points | 0/12 | 1/12 |
| B | 36.2% | 42.4% | +6.2 points | 3/12 | 5/12 |
| C | 52.3% | 49.2% | −3.2 points | 3/12 | 4/12 |
| D | 51.8% | 42.0% | −9.7 points | 3/12 | 4/12 |

The 60-question screen tells the same broad story but inflates B's observed
gain relative to the full held-out set. It therefore offers no advantage now
that all 80 answer-level assessments exist.

## What is available and what is missing

For this 60-question selection, Qwen has complete native answer reviews for
all 240 responses. Gemma has only 40/240 complete native reviews, selected
through earlier approval of limited claim details; that subset must not be
used to estimate Gemma system-wide answer quality. The other 200 still lack
complete material-claim, source, grounding and citation judgments. Across
all 120 questions, the native Gemma scorer has 54 complete and 426 pending.

Both runs have mechanical client latency, evidence completeness and retrieved
context/ranking measurements for these questions. The same retrieval inputs
make evidence completeness, context sufficiency and nDCG identical across
models; these describe the retrieval architecture, not the generator change.
Run latencies are descriptive and were not collected as a controlled model
speed comparison. Gemma factual precision/F1, strict answer success,
faithfulness, unsupported-claim rate and citation precision/coverage remain
unavailable for a full paired 60- or 80-question comparison. The separate
Qwen stability repeats, retrieval controls and reference-evidence control
have no Gemma counterpart in this run.

**Suggested thesis placement:** Use the full 80-question table above as an
exploratory generator-sensitivity subsection next to, but not merged into,
the human-reviewed Qwen answer-quality table. State that Gemma recall and
abstention were assistant-assessed under author blanket approval and that
full claim/citation metrics were not obtained. Do not present fact recall as
factual F1 or claim the two models are equivalent from these descriptive
results.
