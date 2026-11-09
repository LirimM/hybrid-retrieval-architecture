"""Whole-benchmark-first reporting; preserve all finalized metrics and packages."""
from __future__ import annotations

import json
from pathlib import Path
import re

from evaluation_core import BENCH, ROOT, load, sha
from build_thesis_results import cell
from exploratory_review import check_protected
from reproducibility_handoff import verify as verify_handoff

OUT = BENCH / "evaluation_summary_v1"
PREVIOUS = BENCH / "thesis_results_v3"


def write(name, text):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def put(name, value):
    write(name, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"] +
        ["| " + " | ".join(str(x) for x in row) + " |" for row in rows])


def group(groups, system, kind="answerable"):
    matches = [v for k, v in groups.items() if k.endswith(f"/{system}/{kind}")]
    if len(matches) != 1:
        raise ValueError(f"Ambiguous group: {system}/{kind}")
    return matches[0]


def metric_table(groups, extended=False):
    specs = [("Macro fact F1", "fact_f1", False), ("Strict answer success", "strict_answer_success", True),
        ("Complete annotated evidence @3000", "all_evidence_at_3000", True),
        ("Sufficient context", "context_sufficient", True), ("Pooled nDCG@10", "ndcg_at_10", False)]
    if extended:
        specs += [("Context grounding", "faithfulness", False), ("Source-incorrect claim rate (lower)", "incorrect_claim_rate", False),
            ("Source-unestablished claim rate (lower)", "unsupported_claim_rate", False),
            ("Citation precision", "citation_precision", False), ("Citation coverage", "citation_coverage", False)]
    rows = [[label, *(cell(group(groups, s), metric, binary, raw=metric == "ndcg_at_10") for s in "ABCD")]
            for label, metric, binary in specs]
    rows.insert(1, ["Micro fact F1 (pooled counts)", *(f"{100*group(groups,s)['micro_answer']['f1']:.1f}%" for s in "ABCD")])
    rows.append(["Correct scoped abstention — negatives", *(cell(group(groups, s, "negative"), "correct_abstention", True) for s in "ABCD")])
    return table(["Metric / population", "A: model only", "B: vector RAG", "C: hybrid RAG", "D: hybrid + KG"], rows)


def facet_tables(metrics, name, positive=True):
    rows, retrieval = [], []
    for label, groups in metrics["stratified"][name].items():
        kind = "answerable" if positive else "negative"
        if not any(k.endswith(f"/A/{kind}") for k in groups):
            continue
        g = {s: group(groups, s, kind) for s in "ABCD"}
        if positive:
            vals = [f"{100*g[s]['fact_f1']['macro']:.1f}%; " + cell(g[s], "strict_answer_success", True) for s in "ABCD"]
            rows.append([label, g["A"]["responses"], *vals])
            retrieval.append([label, *(cell(g[s], m, m != "ndcg_at_10", raw=m == "ndcg_at_10")
                for m in ("all_evidence_at_3000", "context_sufficient", "ndcg_at_10") for s in "BCD")])
        else:
            rows.append([label, g["A"]["responses"], *(cell(g[s], "correct_abstention", True) for s in "ABCD")])
    result = table(["Subgroup", "Questions", "A", "B", "C", "D"], rows)
    if positive:
        result += "\n\n" + table(["Subgroup", "B evidence", "C evidence", "D evidence", "B context", "C context", "D context",
            "B nDCG", "C nDCG", "D nDCG"], retrieval)
    return result


def local_links():
    broken = []
    for path in OUT.rglob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            target = target.strip("<>").split("#")[0]
            if target and not target.startswith(("http:", "https:")):
                destination = path.parent / target
                if not destination.exists() and destination != OUT / "validation.json":
                    broken.append([path.relative_to(OUT).as_posix(), target])
    if broken:
        raise ValueError(f"Broken summary links: {broken}")
    return broken


def verify():
    audit = load(OUT / "validation.json")
    check_protected(audit["input_files_sha256"])
    check_protected(audit["output_files_sha256"])
    if sha(Path(__file__).read_bytes()) != audit["builder_sha256"]:
        raise ValueError("Preserve this summary and use a new version for a changed builder")
    local_links()
    verify_handoff()
    return audit


def main():
    if (OUT / "validation.json").exists():
        verify()
        print("Verified overall-first evaluation summary; no files changed")
        return
    if OUT.exists() and any(OUT.iterdir()):
        raise ValueError("Refusing incomplete existing summary folder")
    sealed = verify_handoff()
    sources = [p for name in ("final_test_results_v1", "supplementary_120_results_v1", "oracle_diagnostic_v1",
        "repeat_label_reuse_v1", "final_experiment_summary_v1", "thesis_results_v1", "thesis_results_v2",
        "thesis_results_v3", "thesis_writeup_v1", "reproducibility_handoff_v1") for p in (BENCH / name).rglob("*") if p.is_file()]
    inputs = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(sources)}
    final = load(BENCH / "final_test_results_v1/summary.json")
    supplement = load(BENCH / "supplementary_120_results_v1/metrics.json")
    oracle = load(BENCH / "oracle_diagnostic_v1/metrics.json")
    split_metrics = {s: load(BENCH / f"supplementary_120_results_v1/splits/{s}/metrics.json") for s in ("pilot", "development", "final_test")}
    collection = load(BENCH / "final_experiment_summary_v1/summary.json")
    # These checks preserve the reporting hierarchy and exactly reuse all saved
    # aggregation dictionaries, including facets not shown in the short summary.
    assert supplement["primary"] == final["primary"]
    assert sum(group(supplement["combined_descriptive"], "A", k)["responses"] for k in ("answerable", "negative")) == 120
    assert group(supplement["combined_descriptive"], "A")["responses"] == 96
    assert group(final["groups"], "A")["responses"] == 64
    assert group(final["groups"], "A", "negative")["responses"] == 16
    assert final["primary"]["primary_case_family"]["n_questions"] == 52
    for facet in split_metrics["final_test"]["stratified"].values():
        assert sum(group(g, "A")["responses"] for g in facet.values() if any(k.endswith('/A/answerable') for k in g)) == 64
    OUT.mkdir(parents=True)
    retained = {}
    for path in sorted((PREVIOUS / "tables").iterdir()):
        if path.is_file():
            target = OUT / "retained_tables" / path.name
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(path.read_bytes())
            retained[target.relative_to(ROOT).as_posix()] = path.relative_to(ROOT).as_posix()
    # Keep stable identifiers/captions for existing tables; manuscript numbering
    # follows the new outline separately, without editing the original package.
    index = ["# Retained finalized tables", "", "These 14 table artifacts are byte-identical to presentation v3. Their historical table numbers are retained; the new summary changes reading order only.", ""]
    for t in load(PREVIOUS / "table_data.json"):
        index.append(f"- [{t['title']}]({t['id']}.md) · [LaTeX]({t['id']}.tex)")
    write("retained_tables/README.md", "\n".join(index) + "\n")
    put("report_data.json", {"schema": "overall_first_evaluation_report_v1", "presentation_order": ["combined_120_descriptive", "held_out_80", "kosovo_primary_52", "all_subgroups", "controls_and_diagnostics"],
        "combined_and_split_metrics": supplement, "native_split_metrics_with_all_facets": split_metrics,
        "final_summary_with_all_uncertainty": final, "oracle_diagnostic": oracle, "collection_controls_and_performance": collection,
        "primary_endpoint_changed": False, "new_hypothesis_test": False, "values_reused_without_rescoring": True})
    comparisons = []
    for system in "BCD":
        a, g = group(final["groups"], "A"), group(final["groups"], system)
        comparisons.append([system + " vs A", f"{100*(g['fact_f1']['macro']-a['fact_f1']['macro']):+.2f} pp",
            cell(g, "strict_answer_success", True) + " vs " + cell(a, "strict_answer_success", True),
            cell(g, "false_abstention", True) + " vs " + cell(a, "false_abstention", True)])
    court_rows = []
    for category in ("direct factual", "linked case/provision", "cross-case", "attribution/outcome"):
        groups = split_metrics["final_test"]["stratified"]["category"][category]
        c, d = group(groups, "C"), group(groups, "D")
        assert c["responses"] == d["responses"] == 13
        court_rows.append([category, cell(c,"fact_f1"), cell(d,"fact_f1"), cell(c,"strict_answer_success",True), cell(d,"strict_answer_success",True),
            cell(c,"all_evidence_at_3000",True), cell(d,"all_evidence_at_3000",True)])
    overview = """# Evaluation summary: overall systems first, then the Kosovo KG contribution

## 1. Complete 120-question benchmark: overall descriptive results

The completed benchmark contains 120 questions and 480 original main A-D responses. This full-set overview is presented first to show the overall system behaviour. It combines 20 pilot, 20 development and 80 held-out final-test questions. Because the first 40 informed development, this combined view is descriptive. It is not a new independent test sample or a replacement for the prespecified held-out inference.

The 120 questions comprise **96 answerable questions and 24 corpus-relative negatives**. Fact F1, strict success and answerable retrieval scores use the 96; correct scoped abstention uses the 24 negatives. There is no single newly invented accuracy percentage with a 120-question denominator. A is model only; B is vector RAG; C is hybrid retrieval with reranking; D adds the reviewed Kosovo graph.

""" + metric_table(supplement["combined_descriptive"], extended=True) + """

D has the highest combined macro fact F1 and complete-evidence/context coverage. C and D tie at 25/96 strict successes. C has higher conditional grounding/citation precision and lower source-incorrect claim rate in this mixed view. Therefore the overall results show substantial retrieval gains over A and mixed secondary C-D outcomes. Conditional means retain their scored counts; they do not compare identical subsets when denominators differ.

## 2. Retrieval versus model-only performance: held-out 80-question results

The main scientific report contains 80 held-out questions: 64 answerable and 16 negatives. The same frozen sources, configurations and saved outputs are retained. These results follow the complete-set overview so the reader can distinguish broad descriptive coverage from the independent question hold-out.

""" + metric_table(final["groups"]) + "\n\n" + table(["Comparison", "Macro fact-F1 difference", "Strict success", "False abstention (lower)"], comparisons) + """

B and C substantially exceed this particular local model-only baseline in observed fact coverage and strict success. External evidence supplies information that A frequently does not answer: A falsely abstains on 47/64 answerable final-test items. A used the same generator with a no-document prompt; these observations do not compare all possible model-only prompts or larger models. The baseline differences above are descriptive, without a newly introduced significance test. F1 rewards partial correctness and is not the percentage of wholly correct answers.

## 3. Kosovo-specific KG contribution: the original primary comparison

The focused domain analysis uses **52 answerable Kosovo final-test questions**, nested inside the 80. C and D use the same question set, corpus and evidence budget. The graph represents selected assessments in all 46 court judgments, not every fact in every case. Case presence alone is not complete coverage of each question's required facts.

""" + (PREVIOUS / "tables/01_kosovo_cd.md").read_text(encoding="utf-8").split("\n\n",1)[1] + """

The primary AllEvidence@3000 gain is seven additional questions, with nine paired wins, two losses and 41 ties. It measures complete annotated evidence in the final supplied context. It does not establish that all seven additional evidence successes became fully correct generated answers. The secondary answer-F1 and strict-success intervals include zero, so the retrieval contribution is clearer than the end-to-end answer-quality contribution.

All existing paired uncertainty is retained below. Only the original AllEvidence@3000 contrast is confirmatory. The 5,000 paired bootstrap resamples use seed 20261031; the primary uses 42 case-family clusters and the sensitivity analysis 25 connected source-case components. Shared-case dependence remains relevant. Secondary intervals are descriptive and unadjusted. Their paired conditional populations can differ from separate-system conditional macro means.

""" + (PREVIOUS / "tables/02_paired_uncertainty.md").read_text(encoding="utf-8").split("\n\n",1)[1] + """

## 4. All question types, styles and outside-graph results remain visible

The predefined Kosovo categories each contain 13 answerable final-test questions. The table includes all four categories, including lower D scores and unresolved cross-case completeness.

""" + table(["Category", "C fact F1", "D fact F1", "C strict", "D strict", "C complete evidence", "D complete evidence"], court_rows) + """

D's strongest observed category result is linked case/provision questions. Direct factual F1 is higher for C. Cross-case F1 is higher for D, while complete annotated evidence and strict success remain 0/13 for both. Attribution/outcome F1 is higher for D but its strict count is lower. These small subgroup comparisons are descriptive and do not establish new primary findings.

The [complete subgroup appendix](subgroups.md) also retains all six answerable final-test categories, all query styles, negative styles, pilot/development facets and the combined domain views. Explicit-ID and fact-described answerable Kosovo styles each have 26 items. All category/style dictionaries, including every metric and conditional count, are copied unchanged into [report_data.json](report_data.json).

On the 12 answerable final-test constitution items outside the focused court graph, C's fact F1 is 73.9% and D's 60.8%. Over all 20 answerable constitution items including development, C is 79.4% and D 66.5%; that larger comparison is descriptive. The combined 76-answerable Kosovo view is also descriptive and stays separate from the 52-question primary test. Outside-domain cases show deployment trade-offs rather than a universal KG advantage. The pipeline does not guarantee automatic fallback parity with C.

## 5. Controls and diagnostics constrain the interpretation

The [retained control table](retained_tables/10_retrieval_controls.md) preserves every final Kosovo and all-domain control result. On the 52 Kosovo items, D, flat semantic metadata and structure/citation support each retrieve complete evidence for 16 questions. Across 64 answerable final-test items the counts are 22, 21 and 22. Removing citation edges leaves D's final contexts unchanged on all 120 main questions: those edges were inactive in evaluated D. Thus the evidence supports the tested graph-informed configuration without isolating topology or semantic edge joins as its unique cause. These are retrieval controls; answer quality was not generated and scored for each non-oracle control.

The [retained grounding/error/citation table](retained_tables/07_hallucination_grounding_citations.md) keeps all held-out measures and conditional denominators. Source-incorrect, source-unestablished and supplied-context-unsupported claims remain distinct. A statement can be source-correct yet unsupported by its actual context. Missing corpus support does not prove falsehood outside the corpus. Correct scoped abstention on the 16 held-out negatives is A 0/16, B 5/16, C 3/16, D 3/16; an implementation order is not evidence that implementation subsequently occurred.

The separate [gold-context diagnostic](../oracle_diagnostic_v1/README.md) uses the same questions with approved source sets supplied directly, not a fifth production system. On 64 final-test answerable questions it achieves 80.2% macro fact F1, sufficient context 62/64 and strict success 25/64. On 52 Kosovo items those values are 77.7%, 50/52 and 18/52. All 96 oracle contexts cover an annotated set, but only 91 are semantically sufficient; five approved source-coverage limitations remain unchanged. Even with sufficient final-test context, 37/62 answers fail strict success. Malformed emitted IDs occur in 25/96 oracle answers, including 22/64 final-test answers. This diagnostic distinguishes evidence supply from remaining synthesis/citation failures, without providing a guaranteed ceiling or new independent observations.

The [performance table](retained_tables/09_performance.md) retains all eight model-cold/warm system cells, p50/p95 and sampled process-memory peaks, with 20 questions per system-condition. Warm median client time is C 98.7 seconds and D 111.9 seconds. Model-cold is not OS-page-cache cold, warm can benefit from prompt caching, and sampled summed RSS can double-count shared pages and excludes peak GPU usage. Three local loopback services demonstrate process separation, not multi-machine resilience or production throughput. Unmeasured author-curation time remains unknown.

All 240 additional repeat responses have separate provenance-bound labels; their non-timing scores match main on the same 20 stability questions. The 96 oracle and 160 performance generations also remain outside the main-120 accuracy denominator. The collection contains 976 saved generations and 600 control requests, without adding independent questions.

## 6. Scope of the conclusion

The opening whole-benchmark view shows the overall value of retrieval for this local model. The held-out comparison supplies the scientific baseline report. The nested Kosovo analysis provides the prespecified KG-domain evidence result, with smaller and uncertain answer-quality gains. The category results, constitution comparison, negatives, controls, oracle and costs explain the boundaries of that result.

Only questions were held out: source documents were available to retrieval and the graph before the experiment. The corpus is small, selected and English-language. Single-author source adjudication with accepted assisted reconciliation is not an independent annotation study or inter-annotator reliability measurement. Pooled relevance is not exhaustive corpus relevance. No endpoint, source range, question, model, prompt, output or accepted label has been adjusted to improve the observed results. An interval containing zero is not evidence of equivalence, and aggregate ties do not establish identical passage selections or per-question performance.

The declared implementation and evaluation are complete. This summary changes the reading order and emphasis. Manuscript insertion, figure styling and document-specific numbering remain separate writing tasks.
"""
    write("evaluation_summary.md", overview)
    subgroups = ["# Retained subgroup results", "", "Every split retains its original category/style labels. Differently named pilot/development and final categories are not silently merged. The two main columns in positive tables show macro fact F1 followed by strict success. Negative tables show only correctly scoped abstention. All full aggregates are retained in report_data.json.", ""]
    for split in ("final_test", "pilot", "development"):
        subgroups += [f"## {split}: all native categories and styles", ""]
        for facet in ("category", "query_style"):
            subgroups += [f"### {facet}: answerable", "", facet_tables(split_metrics[split], facet), "",
                f"### {facet}: negatives", "", facet_tables(split_metrics[split], facet, False), ""]
    subgroups += ["## Held-out domain populations", ""]
    for domain in ("Kosovo", "Constitution"):
        combined = {**final["populations_by_track"][domain + " answerable"], **final["populations_by_track"][domain + " negative"]}
        subgroups += [f"### {domain}: held-out", "", metric_table(combined, extended=True), ""]
    subgroups += ["## Combined domain views: descriptive only", ""]
    for domain, groups in supplement["combined_descriptive_by_domain"].items():
        subgroups += [f"### {domain}: includes development exposure", "", metric_table(groups, extended=True), ""]
    subgroups += ["## Native splits and mixed total", "", (PREVIOUS / "tables/14_supplementary_120.md").read_text(encoding="utf-8"), "",
        "The full question-style/category metric dictionaries, conditional populations, pooled micro counts, original primary uncertainty and control/performance records are preserved in [report_data.json](report_data.json). N/A is not zero; small subgroups do not establish out-of-sample equivalence or a new confirmatory result.", ""]
    write("subgroups.md", "\n".join(subgroups))
    write("README.md", """# Evaluation summary — whole benchmark first

The presentation order now follows the author's preference: **overall results for the complete question set first**, then the held-out baseline comparison, followed by the focused Kosovo KG analysis. Statistical priority is unchanged: the 80-question final test remains primary, and the original confirmatory endpoint remains D-C AllEvidence@3000 on 52 answerable Kosovo questions.

Open [evaluation_summary.md](evaluation_summary.md) for the reframed, thesis-ready summary. It begins with all 120 questions as a descriptive overview, using 96 answerable items and 24 negatives separately. The held-out table immediately follows with its 64/16 denominators. The original primary and complete secondary uncertainty remain in the Kosovo section.

- [All subgroup results](subgroups.md): every split/category/query-style, final and combined domains, negative strata and exact conditional denominators.
- [Retained tables](retained_tables/README.md): all 14 Markdown/LaTeX tables are byte-identical to the finalized v3 presentation.
- [Complete report data](report_data.json): original split/facet metrics, combined populations, uncertainty, oracle and collection/control/performance dictionaries copied without rescoring.
- [Progress addendum](plan_progress_addendum.md) and [validation](validation.json): current writing round and preservation evidence.

Suggested manuscript order: complete-benchmark overview; held-out retrieval versus model-only results; Kosovo-specific KG contribution and uncertainty; all subgroup/domain comparisons; error/abstention/citation measures; controls/oracle; stability and operational cost; validity and limitations. The new order changes no endpoint, denominator, score, label or experiment.

Previous [thesis presentation v3](../thesis_results_v3/README.md), [methods/discussion draft](../thesis_writeup_v1/README.md) and the sealed [reproducibility handoff](../reproducibility_handoff_v1/README.md) remain unchanged. This is a new writing supplement outside the sealed archive. The root progress file remains part of that original snapshot; this round's progress is recorded locally here. Original table identifiers are preserved; adapt manuscript numbering at insertion rather than editing published tables.

Reproduce/verify: `derived/.venv/Scripts/python.exe derived/build_evaluation_summary.py`. Repeating the command verifies the completed version without rewriting. No model service, new generation, new semantic judgment or new inferential test is used.

Next prompt: "Integrate the overall-first evaluation summary into the thesis results chapter, retaining the held-out and KG-domain boundaries, subgroup findings, controls and uncertainty."
""")
    write("plan_progress_addendum.md", """# Overall-first evaluation summary progress

The original root plan and all published results/archives are preserved. This addendum records the new presentation choice.

| Work | Progress | Outcome |
|---|---|---|
| Declared implementation and evaluation | `██████████` 100% | Complete; no question, source, system, response or adjudication changed |
| Overall-first summary | `██████████` 100% prepared | Full 120-question descriptive overview first, then held-out baseline and focused Kosovo contribution |
| Subgroups, controls and uncertainty retention | `██████████` 100% retained | All native split/category/style dictionaries, domains, 14 finalized tables, primary/secondary intervals and diagnostics preserved |
| Manuscript insertion and final figure style | Pending | Apply the new reading order in the actual thesis document; evaluation remains closed |

This round changes narrative order and emphasis, not the scientific priority of the held-out results or the 52-question primary endpoint.
""")
    check_protected(inputs)
    assert verify_handoff() == sealed
    for target, source in retained.items():
        assert (ROOT / target).read_bytes() == (ROOT / source).read_bytes()
    data = load(OUT / "report_data.json")
    assert data["combined_and_split_metrics"] == supplement and data["native_split_metrics_with_all_facets"] == split_metrics
    assert data["final_summary_with_all_uncertainty"] == final and data["oracle_diagnostic"] == oracle
    broken = local_links()
    put("validation.json", {"schema": "overall_first_summary_validation_v1", "status": "complete",
        "input_files_sha256": inputs, "output_files_sha256": {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file()},
        "builder_sha256": sha(Path(__file__).read_bytes()), "sealed_handoff_files_unchanged": sealed["files"],
        "copied_finalized_table_files": len(retained), "all_original_facet_metrics_retained": True,
        "primary_and_secondary_uncertainty_identical": True, "combined_120_is_descriptive": True,
        "population_counts": {"combined_answerable":96,"combined_negative":24,"final_answerable":64,"final_negative":16,"primary_kosovo":52},
        "new_generations":0,"labels_changed":0,"new_inferential_tests":0,"original_results_changed":False,"broken_local_links":broken})
    verify()
    print({"summary":"overall_120_first_then_held_out_then_KG","retained_table_files":len(retained),"sealed_files_unchanged":sealed["files"],"new_generations":0})


if __name__ == "__main__":
    main()
