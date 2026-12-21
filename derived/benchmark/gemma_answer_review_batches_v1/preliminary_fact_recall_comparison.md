# Preliminary paired answer-level comparison

**Superseded for thesis use:** the three pending fact labels and the
negative-scope policy were resolved in
[focused_model_sensitivity_v1.md](focused_model_sensitivity_v1.md). Use that
later report for current values. This file preserves the earlier screening
calculation.

This screen uses all 64 **answerable held-out final-test questions** in each
system. The Qwen values come from its completed accepted review in
`final_test_results_v1/per_response.json`. The Gemma values come from the
answer-level worksheets in batches 01–08, normalized by
`derived/summarize_gemma_answer_level.py`. Gemma batches 07–08 were assessed
by the assistant under the user's blanket approval, not individually
human-reviewed. The remaining Gemma claim, grounding and citation judgments
are incomplete. This table is **fact recall only**, not factual F1 or strict
answer success.

| System | Qwen macro fact recall | Gemma preliminary macro fact recall | Gemma − Qwen |
|---|---:|---:|---:|
| A | 5.7% | 0.5% | −5.2 points |
| B | 41.1% | 43.6–44.4% | +2.5 to +3.3 points |
| C | 52.4% | 49.3% | −3.2 points |
| D | 54.7% | 45.4–46.4% | −9.4 to −8.3 points |

Across the 16 held-out corpus-relative negative questions per system, the
answer-level proposals explicitly mark corpus-scoped abstention in 1 Gemma A,
5 B, 4 C and 4 D responses. The accepted Qwen review recorded 0, 5, 3 and 3,
respectively. Several Gemma answers merely say the model lacks information;
those remain pending in the worksheets and are excluded from these counts.
Treating them as incorrect under the rubric's explicit indexed-source-scope
requirement gives these provisional correct-abstention rates:

| System | Qwen | Gemma preliminary |
|---|---:|---:|
| A | 0/16 | 1/16 |
| B | 5/16 | 5/16 |
| C | 3/16 | 4/16 |
| D | 3/16 | 4/16 |

Three Gemma fact-unit labels remain explicitly pending (one in B and two in
D), so Gemma values are bounded by counting each pending unit first as absent
and then as correct. The comparison is paired by question and system. A
simple question-resampling bootstrap of the lower-bound difference gives a
95% interval of −17.4 to −1.0 points for D; this does not include judgment
uncertainty or case-family clustering and should not be presented as the
thesis's inferential estimate.

For screening a large effect, a prespecified stratified 60-question subset
could be reasonable. It would need the same 60 questions for both models and
all four systems, with answerable/negative and domain strata retained. Since
answer-level assessments already cover all 80 held-out questions, dropping
20 now would discard information. The full 80 remains the correct target for
the thesis's model comparison. All 120 questions are packeted and have
assistant or author-approved answer-level assessments, but 426 native Gemma
answer reviews still await complete claim/grounding/citation judgments.

As a sensitivity screen, a deterministic **post hoc** 60-question selection (12 answerable
and three negative from each B1–B4 block; IDs in
`stratified_60_screen_selection.json`) gives Qwen → Gemma lower-bound macro
fact recall of A 5.5% → 0.7%, B 36.2% → 42.4%, C 52.3% → 49.2%, and D
51.8% → 42.0% on its 48 answerable questions. The B difference shifts from
+2.5 points in the full held-out set to +6.2 in this subset. This illustrates
why the full 80-question comparison is preferable once assessments exist.
The subset was selected after the runs and answer-level assessments existed;
it must be described as exploratory, even though the hash rule is reproducible.
