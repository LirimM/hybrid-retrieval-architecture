# Thesis results - Kosovo findings first

**Presentation v2; the systems, scores, confidence intervals and approved labels are unchanged. This is not a new version of System D.** The previous [v1 package](../thesis_results_v1/README.md) is preserved.

## Knowledge graph domain evaluation - lead finding

The primary domain analysis uses 52 answerable Kosovo final-test questions. D supplies complete annotated evidence for 16/52, compared with C 9/52: a +13.46-point difference (95% paired interval +1.89 to +25.00). The clearer retrieval gain translates into smaller answer-quality gains; F1 and strict-success secondary intervals include zero.

| Metric | C - Hybrid | D - Hybrid + KG | Observed difference |
|---|---|---|---|
| Complete evidence - primary | 9/52 (17.3%) | 16/52 (30.8%) | +13.46 pp; +7 questions |
| Sufficient context - secondary | 19/52 (36.5%) | 25/52 (48.1%) | +11.54 pp; +6 questions |
| Macro fact F1 - secondary | 52.0% [n=52] | 58.3% [n=52] | +6.26 pp |
| Strict answer success - secondary | 7/52 (13.5%) | 10/52 (19.2%) | +5.77 pp; +3 questions |

![Kosovo C-D overview](figures/01_kosovo_cd_overview.png)

![Paired uncertainty](figures/02_kosovo_paired_effects.png)

The first endpoint is prespecified. All secondary intervals remain descriptive and unadjusted. [Table 2](tables/02_paired_uncertainty.md) retains conditional pair counts and the shared-case sensitivity analysis.

## Overall system comparison - 80 final-test questions

A: LLM alone; B: vector RAG; C: hybrid retrieval with reranking; D: hybrid retrieval with the reviewed Kosovo KG. Answer quality uses 64 answerable questions (including the primary 52); 16 corpus-relative negatives are assessed separately. The 40 pilot/development questions are not merged into the held-out estimate.

Macro answer fact F1 is A 5.3%, B 45.8%, C 56.2% and D 58.8%. Gains over A are B +40.55, C +50.88 and D +53.51 percentage points. Strict success is A 0/64, B 11/64, C 13/64 and D 15/64. These baseline differences are descriptive, not new hypothesis tests.

![Overall A-D answer comparison](figures/03_answers_vs_llm.png)

### Hallucination-related evaluation is already included

[Hallucination-related measures](hallucination_measures.md) distinguish source-incorrect claims, source-unestablished claims and context-unsupported claims. The answerable conditional macro source-incorrect rates are A 51.9% (n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). These are claim fractions averaged over defined responses, not the percentage of hallucinated answers. Missing corpus support does not establish falsity outside the corpus. A has no context-grounding score.

## Retained results and limitations

- [All 11 tables](tables.md), with [LaTeX fragments](tables.tex): primary results and uncertainty first, then baselines, retrieval, domains, errors/citations, negatives, performance, controls and micro aggregation.
- [All six figures and captions](figure_captions.md): 300-dpi PNG and text-preserving SVG.
- [Reordered thesis results prose](results_draft.md).
- [Reporting scope](reporting_scope.md): 80-question main report, 40 exploratory questions and optional mixed 120-question description; primary inference remains the 52-question Kosovo endpoint.
- [Closure checklist](closure_checklist.md): pilot/development, oracle and provenance-bound repeat work remain separate.

C retains higher observed constitution F1 and all-domain citation precision; B retains higher negative abstention. D is slower than C. Flat-metadata and citation controls limit topology-specific attribution. Single-author adjudication, the small frozen English-language corpus, differing conditional denominators and pending exploratory/oracle scoring remain explicit. The presentation does not imply universal D superiority or publication acceptance.

## Reproduce this presentation

```powershell
& derived/.venv/Scripts/python.exe derived/build_thesis_presentation_v2.py
```

The reporting-only dependencies from v1 are reused. No installation, generation or relabeling is performed by this command. [validation.json](validation.json) records protected-input hashes, output hashes, arithmetic checks and exact reuse of previous table cells. [Table data](table_data.json) and [plot data](figure_data.json) preserve the underlying values. LaTeX fragments require `booktabs` and `graphicx`; compile from this package folder or adjust input paths. LaTeX compilation and final thesis layout remain document-integration tasks.
