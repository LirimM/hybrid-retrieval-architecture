# Reporting scope: final test, exploratory splits and combined description

Complete semantic evaluation of all 120 saved main-run questions under the frozen A-D settings. Keep pilot, development and final-test scores identifiable; a combined descriptive view can supplement them after adjudication. This is the existing project scope, not a new experiment.

| Dataset | Questions | Answerable | Corpus-relative negatives | Role |
|---|---:|---:|---:|---|
| Pilot | 20 | 16 | 4 | Exploratory; previously available during system development |
| Development | 20 | 16 | 4 | Exploratory; previously available during system development |
| Final test | 80 | 64 | 16 | Main held-out system evaluation |
| Combined | 120 | 96 | 24 | Supplementary description including development exposure |

The prespecified primary statistical endpoint is D-C AllEvidence@3000 on the **52 answerable Kosovo final-test questions**, nested inside the 80-question test. Other final-test metrics remain secondary or descriptive; calling the 80-question report the main scientific result does not make every metric a new confirmatory endpoint. The constitution and negative populations retain their own denominators.

## What is already available

| Evaluation | Final test | Pilot/development | Combined 120-question description |
|---|---|---|---|
| Saved main A-D responses | Complete: 320 | Complete: 160 | Complete: 480 |
| Mechanical evidence coverage | Complete, 64 answerable questions | Complete, 32 answerable questions | Computable from saved coverage on 96 answerable questions |
| Fact F1, strict success and hallucination-related claims | Complete | Semantic adjudication pending | Pending the exploratory labels; use 96 answerable questions |
| Context sufficiency, grounding and citations | Complete where applicable | Semantic adjudication pending | Pending the exploratory labels; retain N/A and conditional denominators |
| Pooled relevance / nDCG | Complete | 568 passage grades pending | Pending the exploratory grades |
| Correct scoped abstention | Complete on 16 negatives | Adjudication pending on 8 negatives | Pending; use 24 negatives separately |

Mechanical coverage is already available in the [collection summary](../final_experiment_summary_v1/summary.json). Pending here means missing adjudicated semantic reporting, not missing model execution. No rerun or system change is needed to evaluate the saved responses. See the [completed supplementary report](../supplementary_120_results_v1/interpretation.md) and [gold-context results](../oracle_diagnostic_v1/README.md) for the adjudicated outcomes.

## Interpretation of the proposed feedback

The proposed three levels are reasonable: main held-out results, additional exploratory results, then an explicitly mixed descriptive total. Preserve separate pilot/development rows even if an additional 40-question exploratory subtotal is useful. Aggregate rates with their correct question/claim denominators, rather than averaging split percentages without weighting or treating negatives as zero-F1 answers.

Adding development-exposed questions does not strengthen the original confirmatory sample. They may reveal consistency or failure modes on the development pool, but cannot establish new out-of-sample generalization. More questions also do not automatically mean more independent cases; shared-source dependencies remain relevant to uncertainty. Retain the existing case-family primary interval and do not replace it with a more favorable combined estimate. Exact repeats do not add independent questions.

For the KG, report Kosovo-specific scores separately within each split and optionally in the mixed descriptive total after scoring. Do not describe the combined development-exposed questions as a new independent confirmation of D or assume they involve previously unseen cases.

The 96 oracle generations remain separate diagnostics, and the 160 performance responses remain operational measurements. Neither is part of the 120-question A-D accuracy denominator. Presentation v2 changes no configuration, answer, label, hypothesis or frozen artifact.
