"""Integrate completed supplementary/oracle diagnostics without editing published results."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import re
import sys

import build_thesis_results as base
from exploratory_review import check_protected

ROOT, BENCH = base.ROOT, base.BENCH
PREVIOUS = BENCH / "thesis_results_v2"
OUT = BENCH / "thesis_results_v3"


def files(folder):
    return [p for p in folder.rglob("*") if p.is_file()]


def snapshot(paths):
    return {p.relative_to(ROOT).as_posix(): base.sha(p.read_bytes()) for p in sorted(set(paths))}


def verify_package(folder):
    audit = base.load(folder / "validation.json")
    check_protected(audit["input_files_sha256"])
    check_protected(audit["output_files_sha256"])
    if base.sha(Path(__file__).read_bytes()) != audit["builder_sha256"]:
        raise ValueError("Presentation builder changed; preserve v3 and use another version")
    return audit


def cell(group, metric, binary=False):
    m = group[metric]
    if m["macro"] is None:
        return "N/A"
    value, n = m["macro"], m["n_scored"]
    return f"{round(value*n)}/{n} ({100*value:.1f}%)" if binary else f"{100*value:.1f}% (n={n})"


def new_tables(oracle, supplement):
    comparisons = oracle["matched_main_comparisons_descriptive"]
    comparison_rows = []
    for scope, name in (("final_test_kosovo", "Kosovo (52)"), ("final_test", "All final-test answerable (64)")):
        for metric, title, binary in (("all_evidence_at_3000", "Complete annotated context", True),
            ("context_sufficient", "Sufficient context", True), ("fact_f1", "Macro fact F1", False),
            ("strict_answer_success", "Strict success", True), ("faithfulness", "Claim grounding", False),
            ("citation_precision", "Citation precision", False)):
            comparison_rows.append([name, title, *(cell(comparisons[scope][s], metric, binary) for s in ("C", "D", "ORACLE"))])
    diagnostic_rows = []
    for scope in ("pilot", "development", "final_test", "final_test_kosovo", "final_test_constitutions", "all_96_diagnostic_descriptive"):
        g = oracle["groups"][scope]
        c = g["micro_answer"]["counts"]
        diagnostic_rows.append([scope, cell(g, "context_sufficient", True), cell(g, "strict_answer_success", True),
            cell(g, "fact_f1"), f"{100*g['micro_answer']['f1']:.1f}%",
            f"{c['correct_facts']}/{c['required_facts']}", f"{c['correct_claims']}/{c['claims']}"])
    supplementary_rows = []
    populations = [(split, supplement["groups"], split) for split in ("pilot", "development", "final_test")]
    populations += [("Pilot/development descriptive", supplement["pilot_development_exploratory"], "pilot_development_exploratory"),
                    ("All 120 descriptive", supplement["combined_descriptive"], "combined_descriptive")]
    for name, groups, prefix in populations:
        for metric, title, kind, binary in (("fact_f1", "Macro fact F1", "answerable", False),
            ("strict_answer_success", "Strict success", "answerable", True),
            ("correct_abstention", "Scoped abstention", "negative", True)):
            supplementary_rows.append([name, title, *(cell(groups[f"{prefix}/{s}/{kind}"], metric, binary) for s in "ABCD")])
    return [
        {"id": "12_gold_context_comparison", "title": "Separate gold-context diagnostic on matched final-test questions",
         "headers": ["Population", "Metric", "C - main", "D - main", "Gold-context control"], "rows": comparison_rows,
         "note": "The same saved question IDs are compared descriptively. Gold-set coverage is supplied by construction, not retrieved. "
                 "This condition does not add independent observations, replace D, or change the primary uncertainty. Conditional grounding/citation denominators are shown. "
                 "It is not a guaranteed accuracy ceiling: approved sets can omit required semantic detail and the generator can fail."},
        {"id": "13_gold_context_splits", "title": "Gold-context splits, macro/micro scores and explicit denominators",
         "headers": ["Population", "Sufficient context", "Strict success", "Macro F1", "Micro F1", "Correct/required facts", "Correct/material claims"],
         "rows": diagnostic_rows, "note": "Oracle populations overlap: Kosovo and constitutions partition the 64 final-test answerable items, while all 96 includes pilot/development. "
                 "The 24 negative requests have no oracle generation and are N/A. Five accepted context gaps remain. All-96 reporting is descriptive; macro averages question scores, micro pools counts."},
        {"id": "14_supplementary_120", "title": "Completed main A-D results by split and descriptive combined scope",
         "headers": ["Population", "Metric", "A", "B", "C", "D"], "rows": supplementary_rows,
         "note": "The 120 questions contain 96 answerable and 24 negatives. F1/strict success use answerable questions; scoped abstention uses negatives. "
                 "Pilot/development exposure makes their scores and the combined total descriptive. The 80-question final test and 52-question Kosovo primary inference remain unchanged."},
    ]


def export_tables(tables):
    # Reuse the established renderer with a new destination only.
    original = base.OUT
    try:
        base.OUT = OUT
        base.export_tables(tables)
    finally:
        base.OUT = original
    text = (OUT / "tables.md").read_text(encoding="utf-8").replace(
        "Main held-out final test; frozen A-D systems and approved labels.",
        "Tables 1-11 preserve the held-out results. Tables 12-14 add the completed separate oracle diagnostic and supplementary split reporting.")
    base.write(OUT / "tables.md", text)


def oracle_figure(oracle):
    sys.path.insert(0, str(base.PLOT_DEPS))
    os.environ["MPLCONFIGDIR"] = str(ROOT / "derived/artifacts/thesis_plot_cache")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "svg.fonttype": "none",
        "svg.hashsalt": "thesis_presentation_v3", "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 8))
    data = []
    for row, (scope, title, n) in enumerate((("final_test_kosovo", "Kosovo final test", 52), ("final_test", "All answerable final test", 64))):
        for col, (metric, label, binary) in enumerate((("context_sufficient", "Sufficient context", True),
                ("fact_f1", "Macro fact F1", False), ("strict_answer_success", "Strict answer success", True))):
            ax = axes[row, col]
            groups = oracle["matched_main_comparisons_descriptive"][scope]
            values = [100*groups[s][metric]["macro"] for s in ("C", "D", "ORACLE")]
            ax.bar(["C", "D", "Gold\ncontext"], values, color=[base.COLORS["C"], base.COLORS["D"], "#8064A2"], width=.6)
            ax.set_ylim(0, 110); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_ylabel("Percent")
            ax.set_title(f"{title} (n={n})\n{label}", fontsize=11, pad=13)
            ax.grid(axis="y", color="#E5E7EB"); ax.set_axisbelow(True)
            for i, value in enumerate(values):
                text = f"{round(n*value/100)}/{n}\n({value:.1f}%)" if binary else f"{value:.1f}%"
                ax.text(i, value+2, text, ha="center", va="bottom", fontsize=10)
            data.append({"scope": scope, "n": n, "metric": metric, "systems": ["C", "D", "ORACLE"], "percentages": values})
    fig.suptitle("Reference-fed diagnostic: evidence supply and answer synthesis", fontsize=15, fontweight="bold", y=.98)
    fig.text(.5, .026, "Matched questions; descriptive comparisons, with no new confidence intervals. Rows overlap.\nGold context is supplied evidence, not a new production system or a guaranteed ceiling.", ha="center", fontsize=10)
    fig.subplots_adjust(left=.07, right=.985, top=.86, bottom=.15, wspace=.30, hspace=.72)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"figures/07_gold_context_diagnostic.{ext}", dpi=300,
            metadata={"Date": None} if ext == "svg" else {"Software": "Matplotlib"})
    plt.close(fig)
    return data


def export_docs(oracle, tables, captions):
    base.write(OUT / "figure_captions.md", "# Thesis figure order\n\n" + "\n\n".join(
        f"**Figure {i}.** {f['caption']}\n\n[PNG](figures/{f['id']}.png) | [SVG](figures/{f['id']}.svg)" for i, f in enumerate(captions, 1)) + "\n")
    draft = (PREVIOUS / "results_draft.md").read_text(encoding="utf-8")
    draft = draft.replace("The 40 pilot/development questions are exploratory and remain separate pending scoring. This is presentation revision v2; it is not System D v2.",
        "The 40 pilot/development questions are now scored and reported separately as exploratory results. This is presentation revision v3; all systems and published scores are unchanged.")
    draft = draft.replace("Oracle answer accuracy and the fresh 40-question pilot/development semantic scores remain pending and are excluded here.",
        "Separate provenance-bound labels now score all 240 repeat responses, 162 contexts and 852 relevance slots; all non-timing scores match main. Oracle and pilot/development scoring are complete and reported below with their own denominators.")
    oracle_text = """## Separate gold-context diagnostic

The same locked model and RAG prompt generated 96 saved reference-fed answers: 16 pilot, 16 development and 64 final-test. The 24 negative requests were not applicable. All oracle contexts and answers are now author-adjudicated, with correctness, supplied-context grounding and citation support assessed separately. These are diagnostic comparisons on the same questions, not independent additional test observations or a replacement for System D.

On 52 Kosovo final-test questions, semantic context sufficiency was C 19/52, D 25/52 and gold context 50/52. Macro fact F1 was 52.0%, 58.3% and 77.7%, and strict success was 7/52, 10/52 and 18/52, respectively. Across all 64 answerable final-test questions, gold-context F1 was 80.2%, sufficient context 62/64 and strict success 25/64. The comparisons are descriptive, without a newly introduced hypothesis test or confidence interval. The original primary D-C AllEvidence@3000 result and uncertainty remain unchanged.

All 96 controls contain a complete annotated evidence set by construction, but only 91/96 were judged semantically sufficient. Five approved coverage limitations remain; no gold ranges were changed. Even among the 62 sufficient final-test contexts, 37 answers failed strict success. This separates evidence-supply limitations from remaining answer-synthesis failures; it does not prove a fixed maximum or attribute every failure causally to retrieval. A single saved generation and strict fact/qualification scoring also limit the interpretation.

Citation validity is distinct from correct prose. In 25/96 oracle answers (22/64 final-test), emitted raw span/case identifiers were invalid under the frozen E-label rule. They remain verbatim and unsupported rather than normalized after the experiment. Final-test oracle macro citation precision is 59.2% (n=64), so reference-fed context does not guarantee correctly formatted and supported citations. The five semantic coverage limitations and complete per-response error inventories are retained in the diagnostic export.

See [Table 12](tables/12_gold_context_comparison.md), [Table 13](tables/13_gold_context_splits.md), [Figure 7](figures/07_gold_context_diagnostic.png) and the [separate diagnostic method](../oracle_diagnostic_v1/method.md).

## Supplementary 120-question reporting

All 120 main questions are adjudicated: 480 answers/citation inventories, 288 applicable contexts and 1,605 relevance grades. The 80-question final test remains primary; the 40 development-exposed questions and combined results are descriptive. On the combined 96 answerable questions, macro fact F1 is A 5.9%, B 48.0%, C 55.7% and D 61.1%. Strict successes are A 0/96, B 20/96, C 25/96 and D 25/96. The 24 corpus-relative negatives retain separate scoped-abstention scores. Combined reporting does not strengthen the independent held-out sample.

Single-author source adjudication with accepted assisted reconciliation is not an independent multi-annotator reliability assessment. Source-incorrect, source-unestablished and context-unsupported claims remain separate. Macro means, micro pooled counts and conditional citation/claim denominators are retained rather than replaced by a new composite score. See [Table 14](tables/14_supplementary_120.md) and the [complete supplementary report](../supplementary_120_results_v1/interpretation.md).

"""
    draft = draft.replace("All numeric entries are sourced", oracle_text + "All numeric entries are sourced")
    base.write(OUT / "results_draft.md", draft)
    base.write(OUT / "reporting_scope.md", """# Completed reporting scope

| Scope | Questions | Saved responses | Reporting status |
|---|---:|---:|---|
| Pilot | 20 (16 answerable, 4 negative) | 80 | Adjudicated; exploratory |
| Development | 20 (16 answerable, 4 negative) | 80 | Adjudicated; exploratory |
| Final test | 80 (64 answerable, 16 negative) | 320 | Adjudicated; primary scientific report |
| Mixed main total | 120 (96 answerable, 24 negative) | 480 | Complete supplementary description |
| Stability | Same 20 distinct final-test questions, repeated three times | 240 | Separate exact-input label reuse; no extra independent questions |
| Gold context | Same 96 answerable main questions | 96 | Separate adjudicated diagnostic; 24 negative requests N/A |
| Performance | Same 20 questions per system/condition | 160 | Model-cold/warm timing and sampled memory; 20 per cell |

The prespecified statistical endpoint remains D-C AllEvidence@3000 on 52 answerable Kosovo final-test questions. It is nested inside the 80-question final test. Other final-test outcomes are secondary/descriptive with the original paired uncertainty. Oracle, pilot/development and combined comparisons introduce no new confirmatory tests.

The 600 control requests contain 480 retrieval-only requests, 96 gold-context generations and 24 negative gold-context N/A requests. There are 976 saved generations in total: 480 main + 240 repeats + 96 oracle + 160 performance. Do not add any control or repeated response to the 120-question accuracy denominator.

All planned semantic reviews are complete. Older pending-label documents describe historical preparation/collection snapshots and are preserved. Read the current oracle diagnostic, supplementary report and this v3 closeout for current status. Source-based proposals accepted by the thesis author are not an independent annotation pass. Remaining work is manuscript integration and submission-specific layout, not another labeling batch or model run.
""")
    base.write(OUT / "closure_checklist.md", """# Evaluation closure and thesis handoff

- [x] Frozen corpus/index, reviewed Kosovo graph, approved gold and A-D configuration.
- [x] All 976 planned generations and 600 control requests preserved.
- [x] Main 120: 480 answer/citation reviews, 288 contexts, 1,605 relevance grades; scored by split and domain.
- [x] Stability: 240 separately rebound answer reviews, 162 contexts and 852 grade slots; source judgments preserved, no added independent questions.
- [x] Oracle: 96 context/answer pairs adjudicated; three author-approved batches closed; separate scores published.
- [x] Existing primary and secondary uncertainty, retrieval controls, cold/warm timing and memory retained.
- [x] Previous published results and v1/v2 presentations preserved; v3 adds three tables and one diagnostic figure.
- [x] Offline analysis handoff is provided separately with a SHA-256 manifest, read-only verification, score recomputation and an archive command.

No further manual evaluation batch or generation remains. The [reproducibility handoff](../reproducibility_handoff_v1/README.md) documents archive verification and current completion evidence.

Remaining thesis work: insert the results/methods text and figures, check document-specific LaTeX/Word layout and references, and select the permitted supplementary files for submission. Do not change frozen systems to improve held-out results. Retain the small English-language corpus, single-author adjudication, source metadata limitations, pooled relevance, conditional denominators, inactive citation-edge control and unmeasured curation time. The diagnostic supports analysis of bottlenecks; it does not establish universal KG superiority or publication acceptance.
""")
    intro = """# Thesis results v3 — completed evaluation and oracle diagnostic

The Kosovo C-D findings remain the lead result. All previous scores, uncertainty, first 11 tables and six figures are preserved. This presentation adds the completed reference-fed diagnostic and split-specific supplementary results. It changes no system, label, frozen source or saved answer.

## Primary Kosovo result remains unchanged

"""
    headline = (OUT / "tables/01_kosovo_cd.md").read_text(encoding="utf-8")
    intro += headline[headline.index("| Metric"):headline.index("\n\nComplete evidence")]
    intro += """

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
"""
    base.write(OUT / "README.md", intro)


def main():
    if (OUT / "validation.json").exists():
        verify_package(OUT)
        print("Verified thesis presentation v3; no files changed")
        return
    if OUT.exists() and any(OUT.iterdir()):
        raise ValueError("Refusing incomplete existing publication; use an empty new version")
    roots = [BENCH / name for name in ("thesis_results_v1", "thesis_results_v2", "final_test_results_v1",
        "supplementary_120_results_v1", "oracle_diagnostic_v1", "oracle_review_v1", "repeat_label_reuse_v1", "final_experiment_summary_v1")]
    paths = [p for folder in roots for p in files(folder)]
    previous = base.load(PREVIOUS / "validation.json")
    check_protected(previous["input_files_sha256"])
    check_protected(previous["output_files_sha256"])
    oracle_validation = base.load(BENCH / "oracle_diagnostic_v1/validation.json")
    check_protected(oracle_validation["input_files_sha256"])
    paths += [ROOT / p for p in oracle_validation["input_files_sha256"]]
    inputs = snapshot(paths)
    oracle = base.load(BENCH / "oracle_diagnostic_v1/metrics.json")
    supplement = base.load(BENCH / "supplementary_120_results_v1/metrics.json")
    tables = copy.deepcopy(base.load(PREVIOUS / "table_data.json")) + new_tables(oracle, supplement)
    export_tables(tables)
    copied = {}
    for path in files(PREVIOUS / "figures"):
        target = OUT / "figures" / path.name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(path.read_bytes())
        copied[target.relative_to(ROOT).as_posix()] = path.relative_to(ROOT).as_posix()
    plot = oracle_figure(oracle)
    captions = copy.deepcopy(base.load(PREVIOUS / "figure_captions.json")) + [{"id": "07_gold_context_diagnostic", "caption":
        "Separate reference-fed diagnostic on matched Kosovo (52) and all answerable final-test questions (64). Rows overlap. "
        "C and D use their saved main outputs; gold-context outputs use supplied reference sets under the locked generator/prompt. "
        "All panels share a zero-based percentage scale. No oracle uncertainty or new inferential comparison is introduced. "
        "Semantic context coverage and strict answer success differ; five approved source-coverage limitations and citation-ID failures remain."}]
    base.put(OUT / "figure_captions.json", captions)
    base.put(OUT / "figure_data.json", {"preserved_v2": base.load(PREVIOUS / "figure_data.json"), "oracle_panels": plot})
    (OUT / "hallucination_measures.md").write_bytes((PREVIOUS / "hallucination_measures.md").read_bytes())
    export_docs(oracle, tables, captions)
    assert tables[:11] == base.load(PREVIOUS / "table_data.json")
    for name in (p.name for p in (PREVIOUS / "tables").iterdir()):
        if (OUT / "tables" / name).read_bytes() != (PREVIOUS / "tables" / name).read_bytes():
            raise ValueError("An existing published table changed")
    check_protected(inputs)
    base.put(OUT / "validation.json", {"schema": "thesis_presentation_validation_v3", "status": "complete",
        "input_files_sha256": inputs, "output_files_sha256": snapshot(files(OUT)),
        "builder_sha256": base.sha(Path(__file__).read_bytes()), "copied_figures": copied,
        "tables": 14, "figures": 7, "previous_eleven_tables_identical": True,
        "previous_six_figures_identical": True, "primary_and_secondary_uncertainty_changed": False,
        "new_generations": 0, "labels_changed": 0, "main_results_changed": False,
        "pending_evaluation_batches": 0, "latex_compilation": "not performed; final manuscript layout remains"})
    print({"tables": len(tables), "figures": len(captions), "protected_files": len(inputs), "new_generations": 0})


if __name__ == "__main__":
    main()
