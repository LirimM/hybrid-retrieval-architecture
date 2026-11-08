"""Lead the thesis presentation with Kosovo C-D results; preserve scores and presentation v1."""
from __future__ import annotations

import math
import os
from pathlib import Path
import re
from statistics import mean
import sys
import xml.etree.ElementTree as ET

import build_thesis_results as base

PREVIOUS = base.BENCH / "thesis_results_v1"
OUT = base.BENCH / "thesis_results_v2"


def headline_table(summary):
    rows = []
    for label, metric, count in (("Complete evidence - primary", "all_evidence_at_3000", True),
                                 ("Sufficient context - secondary", "context_sufficient", True),
                                 ("Macro fact F1 - secondary", "fact_f1", False),
                                 ("Strict answer success - secondary", "strict_answer_success", True)):
        c, d = [base.group(summary, s, "Kosovo answerable") for s in "CD"]
        delta = 100 * (d[metric]["macro"] - c[metric]["macro"])
        extra = f"; {round(52*delta/100):+d} questions" if count else ""
        rows.append([label, base.cell(c, metric, count), base.cell(d, metric, count), f"{delta:+.2f} pp{extra}"])
    return {"id": "01_kosovo_cd", "title": "Knowledge graph domain evaluation: 52 answerable Kosovo questions",
            "headers": ["Metric", "C - Hybrid", "D - Hybrid + KG", "Observed difference"], "rows": rows,
            "note": "Complete evidence is the existing prespecified primary endpoint, AllEvidence@3000. "
                    "Its paired D-C 95% cluster-bootstrap interval is +1.89 to +25.00 percentage points. "
                    "The semantic-context and answer-quality measures are secondary. Macro F1 is partial-credit "
                    "scoring, not the percentage of wholly correct answers; strict success requires all mandatory "
                    "facts and qualifications and source-correct material claims. Secondary F1 and strict-success "
                    "intervals include zero. See Table 2 for all paired uncertainty and conditional sample counts."}


def reorganized_tables(summary, collection):
    original = {t["id"]: t for t in base.tables(summary, collection)}
    order = (("07_paired_uncertainty", "02_paired_uncertainty"),
             ("01_answer_quality", "03_answer_quality"),
             ("02_baseline_contrasts", "04_baseline_contrasts"),
             ("03_retrieval", "05_retrieval"), ("04_domains", "06_domains"),
             ("05_grounding_citations", "07_hallucination_grounding_citations"),
             ("06_negative_questions", "08_negative_questions"),
             ("08_performance", "09_performance"), ("09_retrieval_controls", "10_retrieval_controls"),
             ("10_micro_appendix", "11_micro_appendix"))
    tables = [headline_table(summary)]
    for old_id, new_id in order:
        table = {**original[old_id], "id": new_id}
        if old_id == "05_grounding_citations":
            table["title"] = "Hallucination-related errors, context grounding and citations"
            table["rows"] = [*table["rows"],
                             ["Answers with source-unestablished claims (lower)"] +
                             [base.cell(base.group(summary,s), "answer_has_unsupported_claim", True) for s in base.SYSTEMS]]
            table["note"] += (" These are existing distinct error measures, not a newly combined hallucination "
                              "endpoint. Source-unestablished does not mean proven false. Context-unsupported "
                              "does not necessarily mean source-incorrect. Answer-level source-unestablished-claim "
                              "incidence uses all 64 answerable responses, including abstentions.")
        tables.append(table)
    return tables


def export_figures(summary):
    sys.path.insert(0, str(base.PLOT_DEPS))
    os.environ["MPLCONFIGDIR"] = str(base.ROOT / "derived/artifacts/thesis_plot_cache")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "svg.fonttype": "none",
                         "svg.hashsalt": "thesis_presentation_v2", "savefig.facecolor": "white"})
    folder = OUT / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    figures = []

    def save(fig, name):
        for ext in ("png", "svg"):
            metadata = {"Date": None} if ext == "svg" else {"Software": "Matplotlib"}
            fig.savefig(folder / f"{name}.{ext}", dpi=300, metadata=metadata)
        plt.close(fig)

    fig, axs = plt.subplots(2,2,figsize=(10.5,7.6))
    specs = (("all_evidence_at_3000", "Complete evidence - PRIMARY", True),
             ("context_sufficient", "Sufficient context - secondary", True),
             ("fact_f1", "Answer fact F1 - secondary", False),
             ("strict_answer_success", "Strict answer success - secondary", True))
    for ax,(metric,title,count) in zip(axs.flat,specs):
        vals = [100*base.macro(summary,s,metric,"Kosovo answerable") for s in "CD"]
        ax.bar(["C: Hybrid","D: Hybrid + KG"],vals,color=[base.COLORS[s] for s in "CD"],width=.52,zorder=3)
        ax.set_ylim(0,100); ax.set_ylabel("Percent"); ax.set_title(title,fontsize=12,pad=12)
        ax.grid(axis="y",color="#E5E7EB"); ax.set_axisbelow(True)
        for i,v in enumerate(vals):
            label = f"{round(52*v/100)}/52 ({v:.1f}%)" if count else f"{v:.1f}%"
            ax.text(i,v+2.5,label,ha="center",va="bottom",fontsize=11)
    fig.suptitle("Kosovo domain evaluation: hybrid retrieval with and without the KG",fontsize=15,fontweight="bold",y=.975)
    fig.text(.5,.026,"52 answerable Kosovo final-test questions; all panels use the same 0-100% scale.\nPrimary D-C gain: +13.46 pp; 95% paired interval [+1.89, +25.00].\nSecondary F1 and strict-success intervals include zero; see the paired uncertainty figure.",ha="center",fontsize=10)
    fig.subplots_adjust(left=.08,right=.98,top=.87,bottom=.20,wspace=.28,hspace=.55)
    save(fig,"01_kosovo_cd_overview")
    figures.append({"id":"01_kosovo_cd_overview","caption":
                    "Knowledge graph domain evaluation on 52 answerable Kosovo questions. Complete evidence "
                    "is the prespecified AllEvidence@3000 endpoint; sufficient context, macro fact F1 and strict "
                    "success are secondary. The primary paired interval excludes zero; answer-F1 and strict-success "
                    "intervals include zero. Improved evidence retrieval translates into smaller answer-quality gains. "
                    "All axes start at zero and use the same 0-100% scale."})

    old_figures = {v["id"]:v for v in base.load(PREVIOUS/"figure_captions.json")}
    for old_id,new_id in (("03_kosovo_paired_effects","02_kosovo_paired_effects"),
                          ("01_answers_vs_llm","03_answers_vs_llm")):
        for ext in ("png","svg"):
            (folder/f"{new_id}.{ext}").write_bytes((PREVIOUS/"figures"/f"{old_id}.{ext}").read_bytes())
        figures.append({"id":new_id,"caption":old_figures[old_id]["caption"].replace("Table 7","Table 2"),
                        "copied_from":f"thesis_results_v1/figures/{old_id}"})

    # Re-render the mixed-domain chart to remove its obsolete figure-number cross-reference.
    fig,axs=plt.subplots(1,3,figsize=(11.6,4.5))
    for ax,metric,title in zip(axs,("all_evidence_at_3000","context_sufficient","ndcg_at_10"),
                               ("Complete annotated evidence","Semantically sufficient context","Passage ranking: nDCG@10")):
        raw=metric=="ndcg_at_10"
        vals=[base.macro(summary,s,metric) for s in "BCD"]
        ax.bar(list("BCD"),[100*v for v in vals],color=[base.COLORS[s] for s in "BCD"],width=.6,zorder=3)
        ax.set_ylim(0,100);ax.set_title(title,fontsize=11,pad=12)
        ax.set_ylabel("nDCG@10 (0-1)" if raw else "Percent")
        if raw:ax.set_yticks([0,25,50,75,100],["0","0.25","0.50","0.75","1.00"])
        ax.grid(axis="y",color="#E5E7EB");ax.set_axisbelow(True)
        for i,v in enumerate(vals):ax.text(i,100*v+2.3,f"{v:.3f}" if raw else f"{round(64*v)}/64",ha="center",fontsize=10)
    fig.suptitle("Overall retrieval comparison: 64 answerable final-test questions",fontsize=14,fontweight="bold",y=.97)
    fig.text(.5,.035,"52 Kosovo + 12 constitution questions. A has no retrieval score.\nThis descriptive mixed-domain comparison is separate from the primary Kosovo analysis.",ha="center",fontsize=9)
    fig.subplots_adjust(left=.06,right=.985,top=.80,bottom=.21,wspace=.35)
    save(fig,"04_overall_retrieval")
    figures.append({"id":"04_overall_retrieval","caption":old_figures["02_retrieval"]["caption"]})
    for old_id,new_id in (("05_domain_results","05_domain_results"),("04_latency","06_latency")):
        for ext in ("png","svg"):
            (folder/f"{new_id}.{ext}").write_bytes((PREVIOUS/"figures"/f"{old_id}.{ext}").read_bytes())
        figures.append({"id":new_id,"caption":old_figures[old_id]["caption"],
                        "copied_from":f"thesis_results_v1/figures/{old_id}"})
    for p in folder.glob("*.png"):
        with Image.open(p) as im:assert im.width>=2800 and abs(im.info["dpi"][0]-300)<.1
    for p in folder.glob("*.svg"):
        root=ET.parse(p).getroot()
        assert root.findall(".//{http://www.w3.org/2000/svg}text")
    base.put(OUT/"figure_captions.json",figures)
    base.write(OUT/"figure_captions.md","# Thesis figure order\n\n"+"\n\n".join(
        f"**Figure {i}.** {f['caption']}\n\n[PNG](figures/{f['id']}.png) | [SVG](figures/{f['id']}.svg)"
        for i,f in enumerate(figures,1))+"\n")
    return figures


def hallucination_text(summary):
    lines=["# Hallucination-related evaluation", "",
           "These measurements are already scored from the approved answer/claim/citation labels. "
           "No additional generation, judge model or manual final-test review is needed to report them. "
           "They remain separate existing measures; no new composite hallucination endpoint is introduced.", "",
           "| Existing measure | What it detects | What it does not establish |",
           "|---|---|---|",
           "| Source-incorrect claim rate | A material claim conflicts with the frozen source evidence | A universal definition of every kind of hallucination |",
           "| Source-unestablished claim rate | The frozen sources do not establish a material claim | That the claim must be false outside this corpus |",
           "| Context-unsupported claim rate | The supplied retrieved passages do not support a material claim | That a source-correct claim elsewhere in the corpus is false |",
           "| Answers with source-unestablished claims | Response-level incidence of at least one unestablished claim | Incidence of all errors, or a pooled per-claim rate |", "",
           "## Answerable final-test questions: conditional macro rates", "",
           "| Measure (lower is better) | A | B | C | D |", "|---|---:|---:|---:|---:|"]
    for label,key in (("Source-incorrect claims","incorrect_claim_rate"),
                       ("Source-unestablished claims","unsupported_claim_rate"),
                       ("Context-unsupported claims","context_unsupported_claim_rate")):
        lines.append("| "+label+" | "+" | ".join(base.cell(base.group(summary,s),key) for s in base.SYSTEMS)+" |")
    lines += ["", "Macro rates average the per-response claim fractions among responses with material claims: "
              "A n=20, B n=59, C n=63 and D n=62, from 64 answerable questions per system. "
              "Abstentions without claims are N/A rather than zero error. A falsely abstains on 47/64 answerable "
              "questions, so its conditional rates do not describe all 64 responses or a matched set of answers. "
              "An abstaining response can still contain a material claim, so the claim-rate denominator need not equal the number of answered responses.", "",
              "The observed source-incorrect rate is lower for B, C and D than A. D's difference from C is small "
              "(19.7% versus 20.4%), while D has less context-unsupported content (25.5% versus 29.5%). "
              "B has the lowest macro source-unestablished rate (1.1%, versus C 2.1% and D 1.9%). "
              "These all-domain contrasts are descriptive, have different defined populations and do not prove "
              "uniform hallucination reduction or a significant D-C difference.", "",
              "## Fixed 64-question denominator: answer-level source-unestablished incidence", "",
              "| System | Answers with at least one source-unestablished claim |", "|---|---:|"]
    for s in base.SYSTEMS:
        lines.append(f"| {s} | {base.cell(base.group(summary,s),'answer_has_unsupported_claim',True)} |")
    lines += ["", "This existing answer-level measure covers all 64 answerable responses. It measures source-unestablished "
              "additions, rather than the incidence of all source errors. It must be interpreted "
              "alongside fact recall, strict success and abstention, because not answering can avoid unsupported additions.", "",
              "## Macro and micro remain separate", "",
              "The frozen evaluator also pools claim counts for micro error rates. For example, D has "
              "47 source-incorrect and 4 source-unestablished claims among 233 material claims; micro rates "
              "are 20.2% and 1.7%, respectively. These differ from the macro rates above because questions "
              "with more claims receive more weight. Use the named aggregation consistently and do not switch "
              "to whichever rate looks more favorable. Detailed micro counts remain in the certified evaluator output.", "",
              "## Negative questions", "",
              "The 16 corpus-relative negatives remain a separate population. Report correct scoped abstention "
              "as A 0/16, B 5/16, C 3/16 and D 3/16. A cautious opening followed by invented or incorrect "
              "events fails this measure. Do not pool negative-only claim rates into the 64-question table.", "",
              "See [Table 7](tables/07_hallucination_grounding_citations.md), "
              "[negative results](tables/08_negative_questions.md), "
              "[per-response scores](../final_test_results_v1/per_response.csv) and "
              "[certified aggregate metrics](../final_test_results_v1/metrics.json).", ""]
    return "\n".join(lines)


def export_docs(summary, figures):
    old=base.load(PREVIOUS/"table_data.json")
    assert len(old)==10
    draft=(PREVIOUS/"results_draft.md").read_text(encoding="utf-8")
    sections={part.split("\n",1)[0]:part.split("\n",1)[1].strip() for part in draft.split("\n## ")[1:]}
    headline=(OUT/"tables/01_kosovo_cd.md").read_text(encoding="utf-8")
    table_body=headline[headline.index("| Metric"):headline.index("\n\nComplete evidence")]
    result=["# Thesis results: primary domain analysis and overall comparison", "",
            "The held-out final test contains 80 questions: 64 answerable (52 Kosovo and 12 constitution) "
            "and 16 corpus-relative negatives. All 320 main responses are adjudicated. The 52 Kosovo questions "
            "are a subset of the 80, not an additional dataset. The 40 pilot/development questions are exploratory "
            "and remain separate pending scoring. This is presentation revision v2; it is not System D v2.", "",
            "## Knowledge graph domain evaluation - primary analysis", "", table_body, "",
            sections["Primary graph-augmented comparison"], "",
            "Semantic context sufficiency increases from 19/52 (36.5%) to 25/52 (48.1%). "
            "Its secondary paired interval is +0.00 to +24.49 percentage points. "
            "The [paired uncertainty table](tables/02_paired_uncertainty.md) preserves all reported intervals, "
            "including those crossing or touching zero. Evidence completeness, semantic sufficiency, partial "
            "fact F1 and strict answer success are distinct outcomes.", "",
            "## Overall A-D system comparison - 80 final-test questions", "",
            sections["Systems compared with the LLM-only baseline"], "",
            "The answer-quality means above use the 64 answerable questions. The 16 negatives have separate "
            "correct scoped-abstention scores: A 0/16, B 5/16, C 3/16 and D 3/16. Do not interpret a 64-question "
            "answer-F1 value as accuracy over all 80. Do not merge the 40 exploratory questions into this held-out estimate.", "",
            "### Hallucination-related errors", "",
            "Among answerable responses with material claims, macro source-incorrect claim rates are A 51.9% "
            "(n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). Macro source-unestablished rates "
            "are A 22.1%, B 1.1%, C 2.1% and D 1.9%, with the same defined-response counts. Context-unsupported "
            "claim rates are B 33.8%, C 29.5% and D 25.5%; A has no supplied retrieval context. These existing "
            "metrics distinguish contradiction, lack of corpus support and lack of supplied-context support. "
            "Their conditional denominators vary, and unsupported does not necessarily mean false. "
            "These contrasts are descriptive; no new composite endpoint or D-C significance claim is added. "
            "See the [hallucination-measures explanation](hallucination_measures.md) for definitions, aggregation "
            "and the separate fixed-denominator answer-level measure.", "",
            "## Generalization, controls, performance and limitations", "",
            sections["Other dimensions and limitations"], ""]
    base.write(OUT/"results_draft.md","\n".join(result))
    base.write(OUT/"hallucination_measures.md",hallucination_text(summary))
    scope=["# Reporting scope: final test, exploratory splits and combined description", "",
           "Complete semantic evaluation of all 120 saved main-run questions under the frozen A-D settings. "
           "Keep pilot, development and final-test scores identifiable; a combined descriptive view can supplement "
           "them after adjudication. This is the existing project scope, not a new experiment.", "",
           "| Dataset | Questions | Answerable | Corpus-relative negatives | Role |",
           "|---|---:|---:|---:|---|",
           "| Pilot | 20 | 16 | 4 | Exploratory; previously available during system development |",
           "| Development | 20 | 16 | 4 | Exploratory; previously available during system development |",
           "| Final test | 80 | 64 | 16 | Main held-out system evaluation |",
           "| Combined | 120 | 96 | 24 | Supplementary description including development exposure |", "",
           "The prespecified primary statistical endpoint is D-C AllEvidence@3000 on the **52 answerable Kosovo "
           "final-test questions**, nested inside the 80-question test. Other final-test metrics remain secondary "
           "or descriptive; calling the 80-question report the main scientific result does not make every metric "
           "a new confirmatory endpoint. The constitution and negative populations retain their own denominators.", "",
           "## What is already available", "",
           "| Evaluation | Final test | Pilot/development | Combined 120-question description |",
           "|---|---|---|---|",
           "| Saved main A-D responses | Complete: 320 | Complete: 160 | Complete: 480 |",
           "| Mechanical evidence coverage | Complete, 64 answerable questions | Complete, 32 answerable questions | Computable from saved coverage on 96 answerable questions |",
           "| Fact F1, strict success and hallucination-related claims | Complete | Semantic adjudication pending | Pending the exploratory labels; use 96 answerable questions |",
           "| Context sufficiency, grounding and citations | Complete where applicable | Semantic adjudication pending | Pending the exploratory labels; retain N/A and conditional denominators |",
           "| Pooled relevance / nDCG | Complete | 568 passage grades pending | Pending the exploratory grades |",
           "| Correct scoped abstention | Complete on 16 negatives | Adjudication pending on 8 negatives | Pending; use 24 negatives separately |", "",
           "Mechanical coverage is already available in the [collection summary](../final_experiment_summary_v1/summary.json). "
           "Pending here means missing adjudicated semantic reporting, not missing model execution. No rerun or system "
           "change is needed to evaluate the saved responses. The [closure checklist](closure_checklist.md) lists exact workloads.", "",
           "## Interpretation of the proposed feedback", "",
           "The proposed three levels are reasonable: main held-out results, additional exploratory results, then "
           "an explicitly mixed descriptive total. Preserve separate pilot/development rows even if an additional "
           "40-question exploratory subtotal is useful. Aggregate rates with their correct question/claim denominators, "
           "rather than averaging split percentages without weighting or treating negatives as zero-F1 answers.", "",
           "Adding development-exposed questions does not strengthen the original confirmatory sample. They may "
           "reveal consistency or failure modes on the development pool, but cannot establish new out-of-sample "
           "generalization. More questions also do not automatically mean more independent cases; shared-source "
           "dependencies remain relevant to uncertainty. Retain the existing case-family primary interval and "
           "do not replace it with a more favorable combined estimate. Exact repeats do not add independent questions.", "",
           "For the KG, report Kosovo-specific scores separately within each split and optionally in the mixed "
           "descriptive total after scoring. Do not describe the combined development-exposed questions as a new "
           "independent confirmation of D or assume they involve previously unseen cases.", "",
           "The 96 oracle generations remain separate diagnostics, and the 160 performance responses remain "
           "operational measurements. Neither is part of the 120-question A-D accuracy denominator. "
           "Presentation v2 changes no configuration, answer, label, hypothesis or frozen artifact.", ""]
    base.write(OUT/"reporting_scope.md","\n".join(scope))
    closure=(PREVIOUS/"closure_checklist.md").read_text(encoding="utf-8")
    closure=closure.replace("Ten Markdown/LaTeX tables, five PNG/SVG figures", "Eleven Markdown/LaTeX tables, six PNG/SVG figures")
    closure += ("\n## Presentation revision\n\nThe [v2 presentation](README.md) leads with the Kosovo domain analysis, "
                "then the overall 80-question comparison and existing hallucination-related measures. "
                "The v1 presentation, all scored inputs and original review labels are preserved. "
                "This reordering adds no manual review and changes no result.\n")
    base.write(OUT/"closure_checklist.md",closure)
    readme=["# Thesis results - Kosovo findings first", "",
            "**Presentation v2; the systems, scores, confidence intervals and approved labels are unchanged. "
            "This is not a new version of System D.** The previous [v1 package](../thesis_results_v1/README.md) is preserved.", "",
            "## Knowledge graph domain evaluation - lead finding", "",
            "The primary domain analysis uses 52 answerable Kosovo final-test questions. "
            "D supplies complete annotated evidence for 16/52, compared with C 9/52: "
            "a +13.46-point difference (95% paired interval +1.89 to +25.00). "
            "The clearer retrieval gain translates into smaller answer-quality gains; F1 and strict-success "
            "secondary intervals include zero.", "", table_body, "",
            "![Kosovo C-D overview](figures/01_kosovo_cd_overview.png)", "",
            "![Paired uncertainty](figures/02_kosovo_paired_effects.png)", "",
            "The first endpoint is prespecified. All secondary intervals remain descriptive and unadjusted. "
            "[Table 2](tables/02_paired_uncertainty.md) retains conditional pair counts and the shared-case sensitivity analysis.", "",
            "## Overall system comparison - 80 final-test questions", "",
            "A: LLM alone; B: vector RAG; C: hybrid retrieval with reranking; D: hybrid retrieval with the reviewed Kosovo KG. "
            "Answer quality uses 64 answerable questions (including the primary 52); 16 corpus-relative negatives "
            "are assessed separately. The 40 pilot/development questions are not merged into the held-out estimate.", "",
            "Macro answer fact F1 is A 5.3%, B 45.8%, C 56.2% and D 58.8%. Gains over A are "
            "B +40.55, C +50.88 and D +53.51 percentage points. Strict success is A 0/64, B 11/64, C 13/64 "
            "and D 15/64. These baseline differences are descriptive, not new hypothesis tests.", "",
            "![Overall A-D answer comparison](figures/03_answers_vs_llm.png)", "",
            "### Hallucination-related evaluation is already included", "",
            "[Hallucination-related measures](hallucination_measures.md) distinguish source-incorrect claims, "
            "source-unestablished claims and context-unsupported claims. The answerable conditional macro "
            "source-incorrect rates are A 51.9% (n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). "
            "These are claim fractions averaged over defined responses, not the percentage of hallucinated "
            "answers. Missing corpus support does not establish falsity outside the corpus. A has no context-grounding score.", "",
            "## Retained results and limitations", "",
            "- [All 11 tables](tables.md), with [LaTeX fragments](tables.tex): primary results and uncertainty first, then baselines, retrieval, domains, errors/citations, negatives, performance, controls and micro aggregation.",
            "- [All six figures and captions](figure_captions.md): 300-dpi PNG and text-preserving SVG.",
            "- [Reordered thesis results prose](results_draft.md).",
            "- [Reporting scope](reporting_scope.md): 80-question main report, 40 exploratory questions and optional mixed 120-question description; primary inference remains the 52-question Kosovo endpoint.",
            "- [Closure checklist](closure_checklist.md): pilot/development, oracle and provenance-bound repeat work remain separate.", "",
            "C retains higher observed constitution F1 and all-domain citation precision; B retains higher "
            "negative abstention. D is slower than C. Flat-metadata and citation controls limit topology-specific "
            "attribution. Single-author adjudication, the small frozen English-language corpus, differing conditional "
            "denominators and pending exploratory/oracle scoring remain explicit. The presentation does not imply "
            "universal D superiority or publication acceptance.", "",
            "## Reproduce this presentation", "",
            "```powershell", "& derived/.venv/Scripts/python.exe derived/build_thesis_presentation_v2.py", "```", "",
            "The reporting-only dependencies from v1 are reused. No installation, generation or relabeling is "
            "performed by this command. [validation.json](validation.json) records protected-input hashes, "
            "output hashes, arithmetic checks and exact reuse of previous table cells. "
            "[Table data](table_data.json) and [plot data](figure_data.json) preserve the underlying values. "
            "LaTeX fragments require `booktabs` and `graphicx`; compile from this package folder or adjust input paths. "
            "LaTeX compilation and final thesis layout remain document-integration tasks.", ""]
    base.write(OUT/"README.md","\n".join(readme))


def validate_error_measures(summary,rows):
    checks=0
    for s in base.SYSTEMS:
        selected=[r for r in rows if r["system"]==s and r["answerable"]]
        for metric in ("incorrect_claim_rate","unsupported_claim_rate","context_unsupported_claim_rate",
                       "answer_has_unsupported_claim"):
            values=[r[metric] for r in selected if r[metric] is not None]
            v=base.group(summary,s)[metric]
            assert len(values)==v["n_scored"]
            assert (not values and v["macro"] is None) or math.isclose(mean(values),v["macro"],abs_tol=1e-12)
            checks+=1
    counts=base.group(summary,"D")["micro_answer"]["counts"]
    assert (counts["claims"],counts["incorrect_claims"],counts["unsupported_claims"])==(233,47,4)
    return checks


def main():
    previous=base.load(PREVIOUS/"validation.json")
    # Include the entire v1 presentation and the unchanged v1 builder in the protected inputs.
    paths={base.ROOT/k for k in previous["input_files_sha256"]}
    paths.update(p for p in PREVIOUS.rglob("*") if p.is_file())
    paths.update((base.ROOT/"derived/build_thesis_results.py",base.ROOT/"derived/requirements-reporting.txt"))
    inputs={base.relative(p):base.sha(p.read_bytes()) for p in sorted(paths)}
    for key,value in {**previous["input_files_sha256"],**previous["output_files_sha256"]}.items():
        assert inputs[key]==value,f"Previous certified artifact changed: {key}"
    assert base.sha((base.ROOT/"derived/build_thesis_results.py").read_bytes())==previous["builder_sha256"]
    if (OUT/"validation.json").exists():
        assert base.load(OUT/"validation.json")["input_files_sha256"]==inputs,"Use a new version for changed input scores"
    summary=base.load(base.RESULTS/"summary.json")
    collection=base.load(base.COLLECTION/"summary.json")
    rows=base.load(base.RESULTS/"per_response.json")
    checks=base.validate_sources(summary,rows)+validate_error_measures(summary,rows)
    base.OUT=OUT
    items=reorganized_tables(summary,collection)
    base.export_tables(items)
    figures=export_figures(summary)
    for name in ("figure_data.json","repeat_reuse_audit.json"):
        (OUT/name).write_bytes((PREVIOUS/name).read_bytes())
    export_docs(summary,figures)
    # Every previous displayed metric cell remains verbatim; only identifiers/order/titles/notes change.
    old=base.load(PREVIOUS/"table_data.json")
    for table in old:
        match=next(t for t in items if t["headers"]==table["headers"] and t["rows"][:len(table["rows"])]==table["rows"])
        assert match
    broken=[]
    for p in OUT.rglob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)",p.read_text(encoding="utf-8")):
            destination=p.parent/target.split("#")[0]
            if (not target.startswith(("https:","http:","#")) and not destination.exists()
                    and destination!=OUT/"validation.json"):
                broken.append((base.relative(p),target))
    assert not broken,broken
    assert all(base.sha((base.ROOT/k).read_bytes())==v for k,v in inputs.items())
    outputs={base.relative(p):base.sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name!="validation.json"}
    base.put(OUT/"validation.json",{"schema":"thesis_presentation_validation_v2","status":"complete",
             "input_files_sha256":inputs,"output_files_sha256":outputs,"previous_presentation_unchanged":True,
             "frozen_inputs_unchanged":True,"builder_sha256":base.sha(Path(__file__).read_bytes()),
             "source_arithmetic_checks":checks,"all_ten_previous_table_cells_preserved":True,
             "new_headline_population":"52 answerable Kosovo final-test questions",
             "overall_population":"80 final-test: 64 answerable and 16 negatives scored separately",
             "new_endpoint_or_composite_hallucination_metric":False,"confidence_intervals_changed":False,
             "new_generations":0,"labels_changed":0,"tables":len(items),"figures":len(figures),
             "png_dpi":300,"svg_text_preserved":True,"broken_local_links":broken,
             "latex_compilation":"not performed; final document integration remains separate"})
    print({"output":base.relative(OUT),"tables":len(items),"figures":len(figures),"protected_files":len(inputs),
           "source_checks":checks,"new_generations":0,"labels_changed":0})


if __name__=="__main__":
    main()
