"""Build an overall-first results chapter from finalized scores, without rescoring."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import build_thesis_results as base
from build_evaluation_summary import group, table, verify as verify_summary
from exploratory_review import check_protected
from reproducibility_handoff import verify as verify_handoff

ROOT, BENCH = base.ROOT, base.BENCH
OUT = BENCH / "results_chapter_v1"
V3 = BENCH / "thesis_results_v3"
COLORS = {**base.COLORS, "Gold context": "#8064A2"}


def write(name, text):
    base.write(OUT / name, text)


def put(name, value):
    base.put(OUT / name, value)


def snapshots(folder):
    return {p.relative_to(ROOT).as_posix(): base.sha(p.read_bytes()) for p in sorted(folder.rglob("*")) if p.is_file()}


def prepare_tables(supplement, final_metrics):
    previous = {t["id"]: t for t in base.load(V3 / "table_data.json")}
    rows = []
    for title, metric, binary in (("Macro fact F1", "fact_f1", False), ("Strict answer success", "strict_answer_success", True),
        ("Complete annotated evidence @3000", "all_evidence_at_3000", True), ("Sufficient context", "context_sufficient", True),
        ("Pooled nDCG@10", "ndcg_at_10", False)):
        rows.append([title, *(base.cell(group(supplement["combined_descriptive"],s),metric,binary,raw=metric=="ndcg_at_10") for s in "ABCD")])
    rows.insert(1,["Micro fact F1", *(f"{100*group(supplement['combined_descriptive'],s)['micro_answer']['f1']:.1f}%" for s in "ABCD")])
    rows.append(["Correct scoped abstention: 24 negatives", *(base.cell(group(supplement["combined_descriptive"],s,"negative"),"correct_abstention",True) for s in "ABCD")])
    overall = {"id":"overall_120", "title":"Complete benchmark overview: 120 questions, descriptive",
        "headers":["Metric","A: model only","B: vector RAG","C: hybrid RAG","D: hybrid + KG"], "rows":rows,
        "note":"The full 120 comprises 96 answerable and 24 negative questions. Answerable F1/strict/retrieval metrics use 96; scoped abstention uses 24. "
        "Forty questions informed development, so combined scores are descriptive. F1 is partial credit, not the percentage of wholly correct answers. A has no retrieval score. Macro and micro are different aggregations."}
    rows=[]
    for category in ("direct factual","linked case/provision","cross-case","attribution/outcome"):
        g=final_metrics["stratified"]["category"][category]
        c,d=group(g,"C"),group(g,"D")
        assert c["responses"]==d["responses"]==13
        rows.append([category,base.cell(c,"fact_f1"),base.cell(d,"fact_f1"),base.cell(c,"strict_answer_success",True),base.cell(d,"strict_answer_success",True),
                     base.cell(c,"all_evidence_at_3000",True),base.cell(d,"all_evidence_at_3000",True)])
    categories={"id":"kosovo_categories","title":"All four Kosovo question categories: 13 questions each",
        "headers":["Category","C fact F1","D fact F1","C strict","D strict","C complete evidence","D complete evidence"],"rows":rows,
        "note":"Predefined final-test categories; these small subgroup comparisons are descriptive without new significance tests. All categories are retained, including C's higher direct factual F1 and zero strict cross-case successes for both systems."}
    ordered=[overall, previous["03_answer_quality"], previous["04_baseline_contrasts"], previous["05_retrieval"],
        previous["01_kosovo_cd"],previous["02_paired_uncertainty"],categories,previous["06_domains"],
        previous["07_hallucination_grounding_citations"],previous["08_negative_questions"],previous["10_retrieval_controls"],
        previous["12_gold_context_comparison"],previous["13_gold_context_splits"],previous["09_performance"],
        previous["11_micro_appendix"],previous["14_supplementary_120"]]
    result=[]
    for i,t in enumerate(ordered,1):
        t=copy.deepcopy(t)
        t["source_table_id"]=t["id"] if t["id"] in previous else None
        suffix=t["id"][3:] if t["id"][:2].isdigit() else t["id"]
        t["id"]=f"{i:02d}_{suffix}"
        if t["source_table_id"]=="01_kosovo_cd":
            t["note"]=t["note"].replace("Table 2", "Table 6")
        result.append(t)
    for old in previous.values():
        target=next(t for t in result if t["source_table_id"]==old["id"])
        assert target["headers"]==old["headers"] and target["rows"]==old["rows"]
    return result


def export_figures(final, native, supplement, oracle, collection):
    sys.path.insert(0,str(base.PLOT_DEPS))
    os.environ["MPLCONFIGDIR"]=str(ROOT/"derived/artifacts/thesis_plot_cache")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from PIL import Image
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,
        "axes.titleweight":"bold","svg.fonttype":"none","svg.hashsalt":"results_chapter_v1","savefig.facecolor":"white"})
    folder=OUT/"figures";folder.mkdir(exist_ok=True)
    captions=[]; plot_data={}

    def save(fig,name,caption,data):
        for ext in ("png","svg"):
            fig.savefig(folder/f"{name}.{ext}",dpi=300,metadata={"Date":None} if ext=="svg" else {"Software":"Matplotlib"})
        plt.close(fig)
        captions.append({"id":name,"caption":caption})
        plot_data[name]=data

    def style(ax,maximum=100):
        ax.set_ylim(0,maximum);ax.grid(axis="y",color="#E5E7EB");ax.set_axisbelow(True)

    def bars(ax,groups,metric,title,n,binary=False):
        values=[100*group(groups,s)[metric]["macro"] for s in "ABCD"]
        ax.bar(list("ABCD"),values,color=[COLORS[s] for s in "ABCD"],width=.6)
        for i,v in enumerate(values):
            text=f"{round(n*v/100)}/{n}\n({v:.1f}%)" if binary else f"{v:.1f}%"
            ax.text(i,v+2,text,ha="center",va="bottom",fontsize=10)
        style(ax,108);ax.set_yticks([0,25,50,75,100]);ax.set_ylabel("Percent");ax.set_title(title,fontsize=12,pad=15)
        return values

    fig,axes=plt.subplots(2,2,figsize=(11.8,8))
    data=[]
    for col,(name,groups,n) in enumerate((("Combined — descriptive",supplement["combined_descriptive"],96),("Held-out final test",final["groups"],64))):
        for row,(metric,label,binary) in enumerate((("fact_f1","Macro fact F1",False),("strict_answer_success","Strict answer success",True))):
            values=bars(axes[row,col],groups,metric,f"{name}: n={n}\n{label}",n,binary)
            data.append({"population":name,"n":n,"metric":metric,"systems":list("ABCD"),"percentages":values})
    fig.suptitle("Overall answer quality: complete benchmark and held-out test",fontsize=16,weight="bold",y=.98)
    fig.text(.5,.025,"A: model only   B: vector RAG   C: hybrid + reranker   D: hybrid + Kosovo KG\nColumns overlap. The combined view includes development exposure; negatives are evaluated separately.",ha="center",fontsize=10)
    fig.subplots_adjust(left=.08,right=.98,top=.85,bottom=.14,hspace=.62,wspace=.26)
    save(fig,"01_overall_answers","Overall A-D answer quality. Combined results use 96 answerable questions from the full 120 and are descriptive; the held-out comparison uses 64 answerable questions from the final 80. Columns overlap. Macro fact F1 gives partial credit; strict success requires every mandatory fact and qualification and all material claims source-correct. The 24/16 negatives are separate populations. No new confidence intervals are introduced.",data)

    kg=final["populations_by_track"]["Kosovo answerable"]
    fig,axes=plt.subplots(2,2,figsize=(10.8,7.8));data=[]
    for ax,(metric,label,binary) in zip(axes.flat,(("all_evidence_at_3000","Complete evidence — primary",True),
        ("context_sufficient","Sufficient context — secondary",True),("fact_f1","Macro fact F1 — secondary",False),("strict_answer_success","Strict success — secondary",True))):
        values=[100*group(kg,s)[metric]["macro"] for s in "CD"]
        ax.bar(["C: hybrid","D: hybrid + KG"],values,color=[COLORS[s] for s in "CD"],width=.52)
        for i,v in enumerate(values):ax.text(i,v+2,f"{round(52*v/100)}/52 ({v:.1f}%)" if binary else f"{v:.1f}%",ha="center",fontsize=11)
        style(ax);ax.set_ylabel("Percent");ax.set_title(label,fontsize=12,pad=15)
        data.append({"metric":metric,"n":52,"systems":list("CD"),"percentages":values})
    fig.suptitle("Kosovo domain: adding the reviewed graph",fontsize=16,weight="bold",y=.98)
    fig.text(.5,.025,"Same 52 answerable final-test questions; identical 0–100% scales.\nPrimary evidence gain: +13.46 pp, 95% interval [+1.89, +25.00]. F1/strict secondary intervals include zero.",ha="center",fontsize=10)
    fig.subplots_adjust(left=.08,right=.98,top=.87,bottom=.16,hspace=.43,wspace=.25)
    save(fig,"02_kosovo_contribution","C-D comparison on 52 answerable Kosovo final-test questions. Complete annotated evidence is the prespecified AllEvidence@3000 endpoint, not answer accuracy. Semantic context sufficiency, fact F1 and strict success are separate outcomes. The graph covers selected issues in the source judgments. The primary interval excludes zero; the F1 and strict-success secondary intervals include zero.",data)

    primary=final["primary"]["primary_case_family"]
    secondary=final["secondary_kosovo_D_minus_C"]
    # Plot full-precision source estimates/bounds, not the rounded table strings.
    source_specs=[("Complete evidence — PRIMARY",primary['difference_percentage_points'],primary['ci95_percentage_points'])]
    for metric,label in (("context_sufficient","Sufficient context"),("fact_f1","Macro fact F1"),("strict_answer_success","Strict success")):
        value=secondary[metric]['primary_case_family']
        source_specs.append((label,value['difference_percentage_points'],value['ci95_percentage_points']))
    fig,ax=plt.subplots(figsize=(10.5,4.8))
    for y,(label,v,ci) in enumerate(source_specs):
        ax.errorbar(v,y,xerr=[[v-ci[0]],[ci[1]-v]],fmt='o',capsize=5,color=COLORS['D'] if y==0 else COLORS['C'],markersize=7)
        ax.text(28,y,f"{v:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}]",va='center',fontsize=10)
    ax.axvline(0,color='#6B7280',lw=1);ax.set_yticks(range(4),[v[0] for v in source_specs]);ax.invert_yaxis()
    ax.set_xlim(-8,46);ax.set_xlabel("D − C difference (percentage points)");ax.set_title("Paired effects and existing 95% intervals",pad=18)
    ax.grid(axis='x',color='#E5E7EB');ax.set_axisbelow(True)
    fig.text(.5,.035,"52 paired Kosovo questions; 5,000 case-family cluster-bootstrap resamples.\nOnly complete evidence is confirmatory; secondary intervals are unadjusted. Full secondary results: Table 6.",ha='center',fontsize=10)
    fig.subplots_adjust(left=.25,right=.98,top=.84,bottom=.24)
    save(fig,"03_paired_uncertainty","Original paired D-C intervals on 52 Kosovo questions, in percentage points. The primary uses 42 case-family clusters, 5,000 resamples and seed 20261031. Secondary intervals are descriptive and unadjusted. The shared-source-component sensitivity and remaining conditional endpoints are retained in Table 6. Values and bounds are reused from the finalized analysis without new estimation.",source_specs)

    categories=["direct factual","linked case/provision","cross-case","attribution/outcome"]
    data={c:{s:group(native["stratified"]["category"][c],s) for s in "CD"} for c in categories}
    fig,axes=plt.subplots(1,3,figsize=(13,5.3),sharey=True);y=np.arange(4)
    for ax,metric,title in zip(axes,("fact_f1","all_evidence_at_3000","strict_answer_success"),("Macro fact F1","Complete evidence","Strict answer success")):
        for s,offset in (("C",-.17),("D",.17)):
            values=[data[c][s][metric]["macro"]*(100 if metric=="fact_f1" else 13) for c in categories]
            ax.barh(y+offset,values,height=.29,color=COLORS[s],label=s)
            for i,v in enumerate(values):ax.text(v+(.7 if metric=='fact_f1' else .13),y[i]+offset,f"{v:.1f}%" if metric=='fact_f1' else f"{round(v)}/13",va='center',fontsize=10)
        ax.set_xlim(0,107 if metric=='fact_f1' else 14.7);ax.set_xticks([0,25,50,75,100] if metric=='fact_f1' else [0,4,8,13]);ax.set_xlabel('Percent' if metric=='fact_f1' else 'Questions / 13')
        ax.set_title(title,pad=15);ax.grid(axis='x',color='#E5E7EB');ax.set_axisbelow(True)
    axes[0].set_yticks(y,['Direct factual','Linked case/provision','Cross-case','Attribution/outcome']);axes[0].invert_yaxis()
    fig.suptitle("All Kosovo question categories",fontsize=16,weight='bold',y=.99)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.6,.91),ncol=2,frameon=False)
    fig.text(.5,.035,"13 questions per category. Descriptive subgroups, without new significance tests.\nBoth systems have zero complete-evidence and strict successes on the cross-case category.",ha='center',fontsize=10)
    fig.subplots_adjust(left=.18,right=.985,top=.77,bottom=.22,wspace=.30)
    save(fig,"04_kosovo_categories","All four predefined Kosovo categories, each with 13 questions. All subgroups are shown, including C's higher direct factual F1, D's strongest linked-case/provision result, and zero strict cross-case successes for both. F1 measures partial credit; the other panels count questions. No new subgroup hypothesis test is performed.",data)

    fig,axes=plt.subplots(1,2,figsize=(11.6,4.6))
    domains={name:final['populations_by_track'][name+' answerable'] for name in ('Kosovo','Constitution')}
    data={}
    for ax,(domain,n) in zip(axes,(("Kosovo",52),("Constitution",12))):
        data[domain]=bars(ax,domains[domain],"fact_f1",f"{domain} questions (n={n})",n)
    fig.suptitle("Domain-specific answer quality",fontsize=16,weight='bold',y=.99)
    fig.text(.5,.025,"Held-out answerable questions; macro fact F1. The focused court graph has no constitution document nodes.\nDifferent domain populations and small constitution sample; no new generalization significance claim.",ha='center',fontsize=10)
    fig.subplots_adjust(left=.07,right=.98,top=.76,bottom=.23,wspace=.25)
    save(fig,"05_domain_comparison","Macro fact F1 on 52 Kosovo and 12 constitution answerable final-test questions. D leads the observed Kosovo comparison; C leads the constitution comparison outside the graph's direct domain. All systems can retrieve the same 66-source corpus. These small domain comparisons do not establish universal graph benefit.",data)

    fig,axes=plt.subplots(1,3,figsize=(12.4,4.7));matched=oracle['matched_main_comparisons_descriptive']['final_test'];data=[]
    for ax,(metric,title,binary) in zip(axes,(("context_sufficient","Sufficient context",True),("fact_f1","Macro fact F1",False),("strict_answer_success","Strict answer success",True))):
        values=[100*matched[s][metric]['macro'] for s in ('C','D','ORACLE')]
        ax.bar(['C','D','Gold\ncontext'],values,color=[COLORS['C'],COLORS['D'],COLORS['Gold context']],width=.6)
        for i,v in enumerate(values):ax.text(i,v+2,f"{round(64*v/100)}/64\n({v:.1f}%)" if binary else f"{v:.1f}%",ha='center',fontsize=10)
        style(ax,110);ax.set_yticks([0,25,50,75,100]);ax.set_title(title,pad=15);ax.set_ylabel('Percent')
        data.append({'metric':metric,'systems':['C','D','ORACLE'],'n':64,'percentages':values})
    fig.suptitle("Reference-fed diagnostic: evidence supply and answer synthesis",fontsize=15,weight='bold',y=.99)
    fig.text(.5,.025,"Same 64 answerable final-test questions; descriptive comparison only.\nGold context is a separate control, not a production system, an independent sample or a guaranteed accuracy ceiling.",ha='center',fontsize=10)
    fig.subplots_adjust(left=.06,right=.985,top=.76,bottom=.24,wspace=.28)
    save(fig,"06_gold_context_diagnostic","Separate gold-context diagnostic on the same 64 answerable final-test questions as main C/D. The original model/prompt/settings are retained. Approved evidence coverage is guaranteed by construction, but semantic sufficiency and answer synthesis are separately adjudicated. Five accepted context limitations and all emitted-ID failures remain; no new inference or ceiling is claimed. Kosovo-specific results are in Table 12.",data)

    fig,axes=plt.subplots(1,2,figsize=(11.8,4.8),sharex=True);data={}
    max_p95=max(v['measurements']['client_seconds']['p95'] for v in collection['performance'].values())
    for ax,condition,label in zip(axes,('model_cold','warm'),('Model cold','Warm')):
        data[condition]={}
        for y,s in enumerate('ABCD'):
            m=collection['performance'][f'{condition}/{s}']['measurements']['client_seconds'];data[condition][s]=m
            ax.plot([m['p50'],m['p95']],[y,y],color=COLORS[s],lw=1.5)
            ax.plot(m['p50'],y,'o',color=COLORS[s],ms=7);ax.plot(m['p95'],y,'|',color=COLORS[s],ms=12)
            ax.text(m['p95']+3,y,f"{m['p50']:.1f} / {m['p95']:.1f}",va='center',fontsize=10)
        ax.set_yticks(range(4),list('ABCD'));ax.invert_yaxis();ax.set_title(label,pad=18);ax.set_xlabel('Client elapsed time (seconds)');ax.grid(axis='x',color='#E5E7EB');ax.set_axisbelow(True)
        ax.set_xlim(0,max_p95+45)
    fig.suptitle("Controlled latency: median and 95th percentile",fontsize=16,weight='bold',y=.99)
    fig.text(.5,.025,"20 questions per system/condition. Dot = p50; right tick = p95, not a confidence interval.\nModel cold does not clear OS caches; warm can reuse prompt caches. Sampled memory is retained in Table 14.",ha='center',fontsize=10)
    fig.subplots_adjust(left=.06,right=.98,top=.77,bottom=.24,wspace=.25)
    save(fig,"07_controlled_latency","Separate operational measurements, with 20 observations per system and model-cold/warm condition. Dots and right ticks show p50 and p95 client times, not statistical uncertainty intervals. Cached prompt/model state and the measured local hardware constrain interpretation. Performance responses are not included in the answer-accuracy population.",data)

    for path in folder.glob('*.png'):
        with Image.open(path) as image:
            assert image.width>=2800 and abs(image.info['dpi'][0]-300)<.1
    for path in folder.glob('*.svg'):
        assert ET.parse(path).getroot().findall('.//{http://www.w3.org/2000/svg}text')
    put('figure_data.json',plot_data);put('figure_captions.json',captions)
    write('figure_captions.md','# Figure captions\n\n'+'\n\n'.join(f"**Figure {i}.** {c['caption']}\n\n[PNG](figures/{c['id']}.png) · [SVG](figures/{c['id']}.svg)" for i,c in enumerate(captions,1))+'\n')
    return captions


def export_chapter(items):
    by_suffix={t['id'][3:]:t for t in items}
    def inline(suffix):
        t=by_suffix[suffix]
        return f"**Table {int(t['id'][:2])}. {t['title']}**\n\n"+table(t['headers'],t['rows'])+'\n\n'+t['note']
    text="""# Results

## 1. Evaluation coverage and complete-benchmark overview

The evaluation is complete for all 120 questions and 480 main A-D responses. The benchmark comprises 20 pilot, 20 development and 80 held-out final-test questions. The complete-set overview is presented first, while the held-out report and original Kosovo primary comparison retain their scientific priority. A uses the language model alone, B adds vector retrieval, C adds hybrid retrieval and reranking, and D adds the reviewed Kosovo graph.

The full set has 96 answerable questions and 24 corpus-relative negatives. Fact F1 and strict success use answerable items; correct scoped abstention uses negatives. The combined results include development exposure and are descriptive. Fact F1 rewards partial correctness; it is not the proportion of wholly correct answers.

"""+inline('overall_120')+"""

![Overall answer quality](figures/01_overall_answers.png)

D has the highest combined macro F1 and evidence/context coverage. C and D tie at 25/96 strict successes. Conditional grounding and citation precision are higher for C in the combined description. These dimensions are retained separately rather than combined into a single winner score. Split-specific and micro results are available in Tables 15-16 and the subgroup appendix.

## 2. Retrieval versus model-only performance on the held-out test

The final test contains 64 answerable questions and 16 negatives. Macro fact F1 is A 5.3%, B 45.8%, C 56.2% and D 58.8%; strict successes are 0/64, 11/64, 13/64 and 15/64. B and C improve observed F1 over A by 40.55 and 50.88 percentage points. C improves over B by 10.33 points. These baseline contrasts are descriptive, not new significance tests.

A falsely abstains on 47/64 answerable questions, compared with B 13/64, C 6/64 and D 8/64. Its speed and error rates therefore need to be interpreted alongside low answer coverage. The baseline is this local model and no-document prompt, rather than every possible model-only configuration. Tables 2-4 retain fact precision/recall, strict/grounded success, all baseline contrasts, exact evidence coverage and pooled ranking quality.

## 3. Focused Kosovo KG contribution and paired uncertainty

The primary domain analysis contains 52 answerable Kosovo final-test questions, nested inside the final 80. Both C and D search the same frozen sources under the same context budget. The graph represents selected assessments in the court decisions; a case being present does not mean every requested fact is encoded.

"""+inline('kosovo_cd')+"""

![Kosovo contribution](figures/02_kosovo_contribution.png)

The primary D-C complete-evidence gain is +13.46 percentage points, with a 95% case-family cluster-bootstrap interval of +1.89 to +25.00. D has nine paired wins, two losses and 41 ties. The analysis uses 5,000 resamples, seed 20261031 and 42 clusters. A 25-component shared-source sensitivity analysis gives +3.77 to +23.64 points. This endpoint measures retrieval coverage, not answer accuracy.

The secondary macro-F1 gain is +6.26 points (95% interval -0.92 to +13.80); strict-success gain is +5.77 points (-3.78 to +15.38). Both intervals include zero. The evidence gain is therefore clearer than the end-to-end answer-quality gain. All other secondary intervals and conditional pair counts are retained in Table 6, unadjusted for multiple comparisons.

![Paired uncertainty](figures/03_paired_uncertainty.png)

## 4. Question types and performance outside the graph domain

All four predefined Kosovo categories contain 13 questions. D's linked case/provision F1 is 80.6%, versus C 68.0%, with strict successes 7/13 versus 3/13. Direct factual F1 is higher for C, 56.9% versus D 49.2%. Cross-case F1 is higher for D, 39.6% versus C 24.2%, but complete evidence and strict success are 0/13 for both. Attribution/outcome F1 is C 59.0%, D 63.8%, while strict success is C 3/13, D 2/13. These small subgroup results are descriptive.

![All Kosovo categories](figures/04_kosovo_categories.png)

On the 12 answerable constitution questions, C has higher macro F1 than D, 73.9% versus 60.8%. The focused court graph has no constitution document nodes, although all retrieval systems can search those documents. This small outside-domain comparison limits a universal KG-benefit claim. The 26 explicit-ID and 26 fact-described Kosovo items, single-/two-country constitution items, all negative strata and pilot/development subgroups remain available in the subgroup appendix and original metric exports.

![Domain comparison](figures/05_domain_comparison.png)

## 5. Errors, citations and corpus-relative abstention

On answerable final-test responses with material claims, conditional macro source-incorrect rates are A 51.9% (n=20), B 24.5% (n=59), C 20.4% (n=63) and D 19.7% (n=62). Source-unestablished, source-incorrect and context-unsupported claims retain separate meanings; an unsupported claim is not necessarily false outside the supplied context or corpus.

Context grounding is C 70.5% (n=63), D 74.5% (n=62). Citation precision is C 61.4% (n=62), D 58.0% (n=63); citation coverage is C 62.7% and D 69.6%, with n=63 and n=62. These conditional means do not compare identical answer populations. Full rates, defined counts and answer-level source-unestablished incidence are retained in Table 9.

"""+inline('negative_questions')+"""

## 6. Controls and gold-context diagnosis

On the 52 Kosovo questions, D, flat semantic metadata and structure/citation support each cover complete evidence for 16 questions. Across 64 answerable final-test items the counts are 22, 21 and 22. Removing citation edges leaves D's final contexts identical on all 120 main questions because those edges were inactive. The controls support the evaluated graph-informed configuration without identifying topology or semantic edge joins as the unique cause. The non-oracle controls are retrieval measurements, not scored generated-answer alternatives. Table 11 retains all final-test control results.

With approved evidence supplied directly, the separate gold-context condition achieves final-test F1 of 80.2%, sufficient context 62/64 and strict success 25/64. On the 52 Kosovo items those values are 77.7%, 50/52 and 18/52. All 96 oracle contexts cover annotated gold sets, but only 91 are judged semantically sufficient. Five approved coverage limitations remain; 37/62 answers with sufficient final-test oracle context still fail strict success. Invalid emitted IDs occur in 25/96 oracle answers, including 22/64 final-test answers. Tables 12-13 retain the full matched and split-specific diagnostic.

![Gold-context diagnostic](figures/06_gold_context_diagnostic.png)

## 7. Stability and operational cost

The three additional repeats contain 240 responses on the same 20 selected questions. Answer prose and final contexts are identical to their main counterparts; separate provenance-bound label reuse preserves source and target identities. Repeat scores do not add independent test observations or establish robustness to new questions.

Controlled warm median client times are A 1.9, B 22.4, C 98.7 and D 111.9 seconds. Model-cold medians are 9.8, 34.9, 109.7 and 119.8 seconds. Every system-condition cell has 20 questions. Warm sampled peak summed RSS reaches 7.21 GiB for C and 7.37 GiB for D; the full p50/p95 and cold/warm memory table is retained as Table 14. Summed RSS can double-count shared pages and does not represent peak GPU memory. Model cold is not OS-cache cold, and warm can reuse prompt caches.

![Controlled latency](figures/07_controlled_latency.png)

The collection retains 976 generations: 480 main, 240 repeats, 96 oracle and 160 performance responses. Its 600 control requests comprise 480 retrieval-only, 96 oracle generations and 24 negative-oracle N/A requests. None enlarges the main-question accuracy denominator. Historical extraction, embedding and author-curation times were not measured.

## 8. Supported interpretation

Retrieval substantially improves observed answer coverage for this local model. Within the focused Kosovo domain, D supplies more complete annotated evidence than C, with smaller and uncertain generated-answer gains. Linked case/provision questions show the strongest observed category advantage, while cross-case completeness, unsupported-event abstention and citation handling remain limitations. C's constitution and citation results, the metadata controls and the latency cost prevent a universal D-superiority claim.

The source corpus is small, selected and English-language. Only questions were held out; source documents were already available. Adjudication was performed by the thesis author with accepted assisted reconciliation, not independent annotators. Pooled relevance is not exhaustive corpus relevance, and related source cases remain dependent. The gold-context condition is a separate diagnostic, not a fifth production system or guaranteed accuracy ceiling. The original endpoint, confidence intervals, gold, source bytes, outputs and accepted labels remain unchanged.
"""
    write('chapter.md',text)
    write('appendix.md',"""# Detailed results and supporting artifacts

The main chapter is concise; the following finalized detail remains available for assessment and thesis appendices.

- [All 16 Markdown tables](tables.md) and [LaTeX inputs](tables.tex): main outcomes, full paired uncertainty, all-domain comparisons, controls, error/citation measures, negatives, oracle, operational measurements, micro counts and individual pilot/development splits.
- [All source subgroups](../evaluation_summary_v1/subgroups.md): every split, category and query style, plus final/combined domain populations. Original labels and denominators are preserved.
- [Figure captions](figure_captions.md), [plot data](figure_data.json), [table data](table_data.json) and [original metrics used](source_data.json).
- [Main A-D prose](../final_experiment_v1/main_answers.md), [per-answer scores](../supplementary_120_results_v1/per_response.csv) and [oracle prose with scores](../oracle_diagnostic_v1/answers_with_scores.md).
- [Evaluation methods](../thesis_writeup_v1/evaluation_methods.md), [extended discussion](../thesis_writeup_v1/discussion.md), [oracle limitations](../oracle_diagnostic_v1/context_limitations.md) and [offline reproducibility handoff](../reproducibility_handoff_v1/README.md).

The 120-question mixed view remains descriptive, the 80-question final test remains the main scientific report, and the original 52-question D-C complete-evidence comparison remains the sole confirmatory endpoint. Full metric dictionaries and uncertainty are retained without a new weighted score or post-test exclusion. This package is a new presentation, outside the preserved sealed archive.
""")
    write('README.md',"""# Results chapter package v1

Open [chapter.md](chapter.md) for the concise overall-first results chapter, with seven embedded figures and selected core tables. The full 120-question descriptive overview comes first, followed by the held-out 80, the Kosovo primary comparison, all subgroup findings, controls/diagnostics and operational measurements.

- [All 16 tables](tables.md), individual Markdown/LaTeX files in `tables/`, and [LaTeX table inputs](tables.tex).
- Seven figures, each in 300-dpi PNG and text-preserving SVG, with consistent A/B/C/D colours, typography and zero-based percentage scales; [captions](figure_captions.md).
- [Appendix/source index](appendix.md), [table data](table_data.json), [figure data](figure_data.json), [source metrics](source_data.json) and [verification](validation.json).
- [Metric guide](metric_guide.md) and [progress addendum](plan_progress_addendum.md).

For the thesis, insert the chapter text, choose the appropriate figure format, and align chapter/table/figure numbering to the institutional template. The main chapter links the detailed tables rather than repeating every statistic in prose. All 14 previously finalized tables retain their metric cells; two additional descriptive tables collect the whole benchmark and all four Kosovo categories. Existing reports, accepted labels and the original reproducibility archive remain unchanged.

Reproduce/verify from the repository root: `derived/.venv/Scripts/python.exe derived/build_results_chapter.py`. Existing publications are verified without rewriting. A first figure build uses the existing pinned reporting dependencies and never runs model services or rescoring. The final Word/LaTeX layout and LaTeX compilation remain manuscript tasks.

Next prompt: "Integrate this results chapter into my thesis template, aligning chapter numbering, tables, figures, captions and bibliography without changing the results or reporting boundaries."
""")
    write('metric_guide.md',"""# Reading the results

| Measure | What a larger value means | Scope/caveat |
|---|---|---|
| Macro fact F1 | More source-correct generated claims and more required facts conveyed, balanced per question | Partial credit; not the percentage of wholly correct answers |
| Micro fact F1 | Better pooled claim precision and required-fact recall | Questions with more facts/claims contribute more; differs from macro |
| Strict answer success | Every required fact/qualification conveyed and all material claims source-correct, with an answered response and valid JSON | Report successes / answerable questions |
| Complete annotated evidence @3000 | At least one approved complete evidence set supplied within the same context budget | Retrieval coverage, not generated-answer correctness |
| Sufficient context | Actual supplied passages support every required fact/applicable qualification | Secondary semantic judgment; can recognize alternatives to exact spans |
| Pooled nDCG@10 | Better ranking within the shared judged candidate pool | 0-1 scale; not exhaustive corpus relevance |
| Context grounding | More material claims supported by the supplied passages | Conditional denominator; A is N/A |
| Citation precision / coverage | More emitted claim-citation groups supported / more claims have a supported citation | Distinct from source correctness; N/A without applicable content |
| Source-incorrect / source-unestablished / context-unsupported rates | Larger is worse | Three different failure types; no newly combined hallucination score |
| Correct scoped abstention | Correctly declines a fact not established in the corpus without inventing additions | Negatives only; not proof an event never happened |

Percentage-point differences are absolute differences in rates. n identifies the scored population; conditional n can differ between systems. Main and subset populations overlap and must not be summed as independent observations. Repeats add no independent questions. Gold-context evidence is supplied, not retrieved, and is not a guaranteed upper bound.
""")
    write('plan_progress_addendum.md',"""# Results-chapter progress

The sealed root plan and previously published packages remain unchanged.

| Work | Progress | Outcome |
|---|---|---|
| Declared implementation/evaluation | `██████████` 100% | Complete; all original outputs and labels preserved |
| Concise overall-first chapter | `██████████` 100% prepared | Complete 120-question overview, held-out comparison, KG contribution and remaining outcomes |
| Figures, captions and tables | `██████████` 100% prepared | Seven consistently styled PNG/SVG figures; 16 Markdown/LaTeX tables; source data and metric guide |
| Verification | `██████████` 100% | Source hashes, prior metric cells, population counts, existing uncertainty and file/link checks |
| Final thesis document | Pending | Insert into the thesis template and check final numbering, layout and bibliography |
""")


def check_links():
    broken=[]
    for p in OUT.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
            target=target.strip('<>').split('#')[0]
            if target and not target.startswith(('https:','http:')):
                q=p.parent/target
                if not q.exists() and q!=OUT/'validation.json':broken.append([p.name,target])
    if broken:raise ValueError(broken)
    return broken


def verify():
    audit=base.load(OUT/'validation.json')
    check_protected(audit['input_files_sha256']);check_protected(audit['output_files_sha256'])
    if base.sha(Path(__file__).read_bytes())!=audit['builder_sha256']:raise ValueError('Use a new version for a changed builder')
    check_links();verify_handoff();verify_summary()
    return audit


def main():
    if (OUT/'validation.json').exists():
        verify();print('Verified results chapter; no files changed');return
    if OUT.exists() and any(OUT.iterdir()):raise ValueError('Refusing existing incomplete chapter package')
    seal=verify_handoff();verify_summary()
    inputs={}
    for name in ('thesis_results_v1','thesis_results_v2','thesis_results_v3','thesis_writeup_v1','evaluation_summary_v1',
        'final_test_results_v1','supplementary_120_results_v1','oracle_diagnostic_v1','repeat_label_reuse_v1','final_experiment_summary_v1','reproducibility_handoff_v1'):
        inputs.update(snapshots(BENCH/name))
    final=base.load(BENCH/'final_test_results_v1/summary.json')
    native=base.load(BENCH/'final_test_results_v1/metrics.json')
    supplement=base.load(BENCH/'supplementary_120_results_v1/metrics.json')
    oracle=base.load(BENCH/'oracle_diagnostic_v1/metrics.json')
    collection=base.load(BENCH/'final_experiment_summary_v1/summary.json')
    assert final['primary']==supplement['primary']
    assert group(supplement['combined_descriptive'],'A')['responses']==96 and group(supplement['combined_descriptive'],'A','negative')['responses']==24
    assert group(final['groups'],'A')['responses']==64 and group(final['groups'],'A','negative')['responses']==16
    assert final['primary']['primary_case_family']['n_questions']==52
    OUT.mkdir(parents=True)
    items=prepare_tables(supplement,native)
    prior_out=base.OUT
    try:base.OUT=OUT;base.export_tables(items)
    finally:base.OUT=prior_out
    combined=(OUT/'tables.md').read_text(encoding='utf-8').replace('Main held-out final test; frozen A-D systems and approved labels.',
        'Complete benchmark overview first (descriptive), followed by held-out and Kosovo-domain results; denominators and original inference are preserved.')
    write('tables.md',combined)
    captions=export_figures(final,native,supplement,oracle,collection)
    put('source_data.json',{'final_summary':final,'final_native_metrics':native,'supplementary_metrics':supplement,'oracle_diagnostic':oracle,'collection':collection})
    export_chapter(items)
    check_protected(inputs);assert verify_handoff()==seal
    broken=check_links()
    put('validation.json',{'schema':'results_chapter_validation_v1','status':'complete','input_files_sha256':inputs,'output_files_sha256':snapshots(OUT),
        'builder_sha256':base.sha(Path(__file__).read_bytes()),'tables':len(items),'figures':len(captions),'prior_14_table_cells_preserved':True,
        'sealed_files_unchanged':seal['files'],'population_counts':{'combined_answerable':96,'combined_negatives':24,'final_answerable':64,'final_negatives':16,'primary_kosovo':52},
        'existing_uncertainty_reused':True,'new_inferential_tests':0,'new_generations':0,'labels_changed':0,'old_results_changed':False,
        'png_dpi':300,'svg_text_preserved':True,'broken_local_links':broken,'latex_compilation':'not performed; final thesis layout remains'})
    verify()
    print({'tables':len(items),'figures':len(captions),'sealed_files_unchanged':seal['files'],'new_generations':0})


if __name__=='__main__':main()
