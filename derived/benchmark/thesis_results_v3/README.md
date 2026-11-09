# Thesis results v3 — completed evaluation and oracle diagnostic

The Kosovo C-D findings remain the lead result. All previous scores, uncertainty, first 11 tables and six figures are preserved. This presentation adds the completed reference-fed diagnostic and split-specific supplementary results. It changes no system, label, frozen source or saved answer.

## Primary Kosovo result remains unchanged

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

The prespecified retrieval gain is +13.46 percentage points (95% paired case-family interval +1.89 to +25.00). Secondary fact-F1 and strict-success intervals include zero. C retains higher constitution F1 and all-domain citation precision; B has higher scoped negative abstention. The original baseline, control and performance comparisons remain explicit.

![Primary Kosovo comparison](figures/01_kosovo_cd_overview.png)

## Gold-context diagnostic — completed and separate

On 52 Kosovo final-test questions, gold-context F1 is 77.7%, semantic context sufficiency 50/52 and strict success 18/52. Across all 64 answerable final-test questions, these are 80.2%, 62/64 and 25/64. This diagnoses remaining evidence-supply and answer-synthesis limitations; it is not a fifth production system or a guaranteed accuracy ceiling. Five accepted context gaps and all malformed emitted IDs remain recorded.

![Gold-context diagnostic](figures/07_gold_context_diagnostic.png)

## Files to use

- [Results prose](results_draft.md): primary Kosovo findings, overall A-D comparison, controls/performance, oracle interpretation and completed supplementary scope.
- [All 14 tables](tables.md), [LaTeX table inputs](tables.tex), [seven figure captions](figure_captions.md), [table data](table_data.json) and [plot data](figure_data.json).
- [Reporting scope](reporting_scope.md), [hallucination-related measures](hallucination_measures.md) and [closure checklist](closure_checklist.md).
- [Main held-out results](../final_test_results_v1/README.md), [supplementary 120-question results](../supplementary_120_results_v1/interpretation.md) and [separate oracle results](../oracle_diagnostic_v1/README.md).
- [Readable main A-D answers](../final_experiment_v1/main_answers.md), [oracle answers with scores](../oracle_diagnostic_v1/answers_with_scores.md) and [reproducibility handoff](../reproducibility_handoff_v1/README.md).

The 80-question final test remains the main scientific report; 40 pilot/development questions and the mixed 120 total remain descriptive. Main, repeats, oracle and performance retain separate denominators. Every planned evaluation review is closed. Earlier pending documents and [presentation v2](../thesis_results_v2/README.md) remain historical snapshots.

Reproduce or verify this presentation from the repository root:

```powershell
& derived/.venv/Scripts/python.exe derived/build_thesis_presentation_v3.py
```

An existing publication is verified without rewriting. A fresh figure build uses the pinned reporting dependencies; offline score verification needs only Python's standard library. The handoff documents both routes. No new inference, model execution or label adjustment occurs. Final thesis layout and LaTeX compilation remain manuscript tasks.
