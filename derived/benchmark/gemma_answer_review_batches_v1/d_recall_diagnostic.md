# Why System D fact recall differed between Qwen and Gemma

Both local main runs used the same frozen questions and candidate corpus.
For every one of the **80 held-out System D question pairs**, the saved final
evidence and final-context trace are identical between Qwen and Gemma. The
generation prompt hash and options were also equal in all 80 pairs
(`num_ctx=8192`, `num_predict=768`, `temperature=0`, JSON format and
`think=false`). The different generator model is the relevant change in this
paired comparison; retrieval did not select different evidence.

On the 64 answerable held-out questions, Qwen's accepted macro required-fact
recall was 54.7%; Gemma's assistant-assessed recall was 45.9%, a difference
of −8.8 percentage points. Pairwise, Gemma recalled fewer required facts on
21 questions, more on eight, and the same fraction on 35. Four questions
account for 3.5 of the 5.65 total question-level recall points lost; the
drop is concentrated rather than universal.
Twelve of the 21 losing questions had D context judged semantically sufficient
for the requested answer; nine did not.

| Question | Qwen fact recall | Gemma fact recall | What changed in the answer |
|---|---:|---:|---|
| FT-B2-04 · KI171/24 revision | 2/2 | 0/2 | Qwen identified the Article 211(4)(c) admissibility objection and Article 31 consequence. Gemma spoke generally about revision admissibility and imported unrelated Article 182 material, without those required findings. |
| FT-B3-11 · Article 46 disposition | 1/1 | 0/1 | Qwen stated that the Article 46 complaint was not separately examined. Gemma described the preliminary security-measure proceedings instead of the disposition. |
| FT-B1-07 · unavailable autopsy | 4/4 | 1/4 | Qwen described the unavailable autopsy, alternative and challengeable expert evidence, and Article 25 outcome. Gemma gave the Article 25 outcome but omitted the evidence assessment and added unrelated Article 32/54 discussion. |
| FT-B3-12 · detention compensation | 4/4 | 1/4 | Qwen gave Article 29(5), compensation by law, the relevant detention-extension period and the Court's non-award. Gemma gave only the possible compensation request for that period. |
| FT-B2-07 · salary revision | 2/2 | 1/2 | Both identified unanswered salary allegations; Gemma omitted the Article 31 reasoned-decision consequence. |

The accepted semantic-context review marked D's evidence sufficient for
FT-B2-04, FT-B1-07, FT-B3-12 and FT-B2-07, but insufficient for FT-B3-11.
For that latter case, Qwen's better answer cannot be attributed confidently
to the attached evidence; prior model knowledge or inference may have mattered.

Gemma's answerable D responses were shorter in this run (median 566 versus
703 characters for Qwen), but length by itself does not establish why facts
were omitted. The records support a narrower conclusion: **identical D
evidence did not guarantee identical factual content in the final answer**.
The model's selection, synthesis or expression of that evidence differed.

This is a descriptive diagnostic based on Qwen accepted labels and Gemma
assistant answer-level assessments under the user's blanket approval. It is
not a completed comparison of factual precision, grounded claims or citation
quality. Do not interpret it as a controlled parameter-count or speed test.
