"""Export thesis tables and figures from certified scores; never rerun or relabel systems."""
from __future__ import annotations

import gzip
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
RESULTS = BENCH / "final_test_results_v1"
COLLECTION = BENCH / "final_experiment_summary_v1"
EXPORT = BENCH / "final_experiment_v1"
OUT = BENCH / "thesis_results_v1"
PLOT_DEPS = ROOT / "derived/artifacts/reporting_dependencies_v1"
SYSTEMS = "ABCD"
COLORS = dict(zip(SYSTEMS, ("#6B7280", "#0072B2", "#D58A00", "#009E73")))
NAMES = {"A": "LLM alone", "B": "Vector RAG", "C": "Hybrid RAG", "D": "Hybrid RAG + KG"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def put(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def group(summary, system, track=None, negative=False):
    groups = summary["groups"] if track is None else summary["populations_by_track"][track]
    return groups[f"final_test/{system}/{'negative' if negative else 'answerable'}"]


def macro(summary, system, metric, track=None, negative=False):
    return group(summary, system, track, negative)[metric]["macro"]


def cell(g, metric, count=False, raw=False):
    v = g[metric]
    if v["macro"] is None:
        return "N/A"
    n = v["n_scored"]
    value = f"{v['macro']:.3f}" if raw else f"{100*v['macro']:.1f}%"
    if count:
        return f"{round(v['macro']*n)}/{n} ({value})"
    return f"{value} [n={n}]"


def tex_escape(text):
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
                    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
                    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(replacements.get(c, c) for c in str(text))


def tables(summary, collection):
    result = []

    def add(stem, title, headers, rows, note):
        result.append({"id": stem, "title": title, "headers": headers, "rows": rows, "note": note})

    def score_rows(specs, systems=SYSTEMS, track=None):
        return [[label] + [cell(group(summary, s, track), metric, count, raw) for s in systems]
                for label, metric, count, raw in specs]

    add("01_answer_quality", "Answer quality on 64 answerable final-test questions", ["Metric", *SYSTEMS],
        score_rows([("Macro fact F1", "fact_f1", False, False),
                    ("Macro fact recall", "fact_recall", False, False),
                    ("Macro source-correct claim precision", "factual_precision", False, False),
                    ("Strict answer success", "strict_answer_success", True, False),
                    ("Grounded answer success", "grounded_answer_success", True, False),
                    ("False abstention (lower is better)", "false_abstention", True, False)]),
        "Macro averages weight questions equally. Strict success requires all mandatory facts and qualifications, "
        "all material claims source-correct, an answered response and valid JSON. Grounded success also requires "
        "support in supplied evidence. A has no context-grounding score. F1 is partial-credit scoring, not answer accuracy.")

    contrasts = []
    for left, right in (("B", "A"), ("C", "A"), ("D", "A"), ("C", "B"), ("D", "C")):
        contrasts.append([f"{left} minus {right}"] +
                         [f"{100*(macro(summary,left,m)-macro(summary,right,m)):+.2f}"
                          for m in ("fact_f1", "fact_recall", "strict_answer_success", "false_abstention")])
    add("02_baseline_contrasts", "Observed answer-quality gains over A and successive baselines",
        ["Contrast", "Fact F1 delta (pp)", "Fact recall delta (pp)", "Strict success delta (pp)",
         "False abstention delta (pp)"], contrasts,
        "All contrasts use the same 64 answerable final-test questions. Differences are percentage points; "
        "negative false-abstention differences are improvements. These are descriptive contrasts, without new "
        "confidence intervals or significance claims. Relative percentage gains against A's zero strict-success baseline are undefined.")

    add("03_retrieval", "Retrieval and final-context quality on 64 answerable questions", ["Metric", "B", "C", "D"],
        score_rows([("AllEvidence@3000", "all_evidence_at_3000", True, False),
                    ("Final-context annotated span recall", "final_span_recall", False, False),
                    ("Annotated span recall at 5", "recall_at_5", False, False),
                    ("Annotated span recall at 10", "recall_at_10", False, False),
                    ("Annotated span recall at 20", "recall_at_20", False, False),
                    ("Pooled nDCG@10", "ndcg_at_10", False, True),
                    ("Semantic context sufficient", "context_sufficient", True, False)], "BCD"),
        "A has no retrieval score. AllEvidence@3000 requires a complete approved annotated evidence set in the final "
        "context under the locked estimated-token budget. Recall at k measures annotated span coverage in the first k "
        "reranked candidates; it is not document recall or fact recall. nDCG uses the judged B-D pool and exponential "
        "graded gains. Semantic sufficiency can recognize alternative evidence without changing primary gold.")

    domain_rows = []
    for track in ("Kosovo answerable", "Constitution answerable"):
        for label, metric, count, raw in (("Macro fact F1", "fact_f1", False, False),
                                           ("Strict answer success", "strict_answer_success", True, False),
                                           ("AllEvidence@3000", "all_evidence_at_3000", True, False),
                                           ("Sufficient context", "context_sufficient", True, False),
                                           ("Pooled nDCG@10", "ndcg_at_10", False, True)):
            domain_rows.append([track, label] + [cell(group(summary,s,track),metric,count,raw) for s in SYSTEMS])
    add("04_domains", "Separate Kosovo and constitution populations", ["Population", "Metric", *SYSTEMS], domain_rows,
        "Kosovo has 52 answerable questions and contains the prespecified primary population. The 12 constitution "
        "questions test transfer beyond the focused Kosovo graph; they do not redefine the primary endpoint. "
        "Small subgroup estimates remain descriptive.")

    add("05_grounding_citations", "Separate source correctness, context grounding and citations", ["Metric", *SYSTEMS],
        score_rows([("Context grounding", "faithfulness", False, False),
                    ("Citation precision", "citation_precision", False, False),
                    ("Citation coverage", "citation_coverage", False, False),
                    ("Source-unestablished claims (lower)", "unsupported_claim_rate", False, False),
                    ("Source-incorrect claims (lower)", "incorrect_claim_rate", False, False),
                    ("Context-unsupported claims (lower)", "context_unsupported_claim_rate", False, False)]),
        "Macro means cover the indicated defined responses out of 64, not identical conditional populations. "
        "An answer without material claims has no claim-rate score; a response without assessed citation groups "
        "has no citation-precision score. A has no retrieval grounding or citation assessment. "
        "A claim can be source-correct while unsupported by the supplied context; these labels are distinct.")

    negative_rows = []
    for track in (None, "Kosovo negative", "Constitution negative"):
        negative_rows.append([track or "All 16 negatives"] +
                             [cell(group(summary,s,track,True),"correct_abstention",True) for s in SYSTEMS])
    add("06_negative_questions", "Correct scoped abstention on corpus-relative negatives", ["Population", *SYSTEMS],
        negative_rows, "Negatives are scored separately: 12 Kosovo and 4 constitution questions. Correct abstention "
        "requires appropriate corpus-relative scope, satisfied qualifications and no incorrect or unestablished "
        "factual additions. It does not assert that an event never occurred. Negatives have no fact-F1 denominator.")

    primary = summary["primary"]["primary_case_family"]
    uncertainty_rows = [["Primary: AllEvidence@3000", "52", f"{100*primary['C']:.2f}%",
                         f"{100*primary['D']:.2f}%", f"{primary['difference_percentage_points']:+.2f}",
                         "[" + ", ".join(f"{x:+.2f}" for x in primary["ci95_percentage_points"]) + "]"]]
    for metric, label in (("context_sufficient", "Secondary: sufficient context"),
                          ("fact_f1", "Secondary: macro fact F1"),
                          ("strict_answer_success", "Secondary: strict success"),
                          ("grounded_answer_success", "Secondary: grounded success"),
                          ("faithfulness", "Secondary: grounding"),
                          ("citation_precision", "Secondary: citation precision"),
                          ("citation_coverage", "Secondary: citation coverage"),
                          ("unsupported_claim_rate", "Secondary: source-unestablished claims (lower)"),
                          ("ndcg_at_10", "Secondary: nDCG@10 (raw units)")):
        item = summary["secondary_kosovo_D_minus_C"][metric]
        v = item["primary_case_family"]
        raw = metric == "ndcg_at_10"
        scale = .01 if raw else 1
        uncertainty_rows.append([label, str(item["paired_n"]),
                                 f"{v['C']:.3f}" if raw else f"{100*v['C']:.2f}%",
                                 f"{v['D']:.3f}" if raw else f"{100*v['D']:.2f}%",
                                 f"{scale*v['difference_percentage_points']:+.3f}" if raw else
                                 f"{v['difference_percentage_points']:+.2f}",
                                 "[" + ", ".join(f"{scale*x:+.3f}" if raw else f"{x:+.2f}"
                                                  for x in v["ci95_percentage_points"]) + "]"])
    add("07_paired_uncertainty", "Paired D-C differences on answerable Kosovo questions",
        ["Endpoint", "Paired n", "C", "D", "D-C (pp unless raw)", "95% interval"], uncertainty_rows,
        "Existing case-family cluster-bootstrap intervals: 5,000 paired resamples, seed 20261031; 42 clusters "
        "for the primary endpoint. Secondary intervals are descriptive and unadjusted, and conditional sample "
        "sizes vary. nDCG differences use raw 0-1 units. Primary shared-case-component sensitivity: 25 clusters, "
        "95% interval [+3.77, +23.64] percentage points. Only the existing AllEvidence@3000 endpoint is confirmatory.")

    performance_rows = []
    for condition in ("model_cold", "warm"):
        for s in SYSTEMS:
            g = collection["performance"][f"{condition}/{s}"]
            t = g["measurements"]["client_seconds"]
            performance_rows.append([condition, s, str(t["n"]), f"{t['p50']:.1f}", f"{t['p95']:.1f}",
                                     f"{g['sampled_peak_sum_rss_bytes']/2**30:.2f}"])
    add("08_performance", "Controlled latency and sampled deployment memory",
        ["Condition", "System", "n", "Client p50 (s)", "Client p95 (s)", "Peak summed RSS (GiB)"],
        performance_rows, "Twenty prespecified questions per system and condition; these are separate operational "
        "measurements, not an 80-question accuracy population. Model-cold verifies model unload; OS and service "
        "caches remain. Warm can reuse prompt cache. RSS is the maximum sampled process sum across the cell, "
        "includes shared idle services and can double-count shared pages; it is not GPU usage or minimum RAM. "
        "p50 and p95 are distribution percentiles, not confidence limits.")

    controls = []
    for population in ("final_kosovo", "final_test"):
        for item in [x for x in collection["controls"] if x["split"] == population]:
            controls.append([population, item["control"], f"{item['complete']}/{item['n']}",
                             f"{100*item['complete']/item['n']:.1f}%"])
        track = "Kosovo answerable" if population == "final_kosovo" else None
        g = group(summary,"D",track)
        controls.append([population, "D main", f"{round(g['responses']*g['all_evidence_at_3000']['macro'])}/{g['responses']}",
                         f"{100*g['all_evidence_at_3000']['macro']:.1f}%"])
    add("09_retrieval_controls", "Complete annotated evidence in final-test retrieval controls",
        ["Population", "Configuration", "Complete / n", "AllEvidence@3000"], controls,
        "These are retrieval coverage results, not control-answer correctness. Gold-context coverage is guaranteed "
        "by construction and is not measured oracle answer accuracy. No-citation final contexts equal D on 120/120 "
        "questions; citation edges were inactive in this run. Flat metadata is close to D. These controls do not "
        "isolate graph topology as the unique cause of improvement.")

    micro_rows = []
    for s in SYSTEMS:
        g = group(summary,s)["micro_answer"]
        c = g["counts"]
        micro_rows.append([s, f"{c['correct_facts']}/{c['required_facts']}",
                           f"{c['correct_claims']}/{c['claims']}", f"{100*g['precision']:.1f}%",
                           f"{100*g['recall']:.1f}%", f"{100*g['f1']:.1f}%"])
    add("10_micro_appendix", "Micro answer scoring across the 64 answerable questions",
        ["System", "Correct / required facts", "Correct / material claims", "Micro precision", "Micro recall", "Micro F1"],
        micro_rows, "Micro pools counts before computing ratios; macro averages per-question values. Required-fact "
        "and material-claim numerators differ because answers can add facts outside mandatory units. "
        "Each system has 239 mandatory units. Micro results supplement, rather than replace, the main macro results.")
    return result


def export_tables(items):
    combined = ["# Thesis results tables", "", "Main held-out final test; frozen A-D systems and approved labels.",
                "", "A: LLM alone. B: vector RAG. C: hybrid retrieval with reranking. D: hybrid retrieval with the reviewed Kosovo KG.", ""]
    tex = ["% Requires \\usepackage{booktabs,graphicx}. Include from this folder, or adjust relative paths."]
    for table in items:
        rows = [f"## Table {int(table['id'][:2])}. {table['title']}", "",
                "| " + " | ".join(table["headers"]) + " |",
                "|" + "|".join("---" for _ in table["headers"]) + "|"]
        rows.extend("| " + " | ".join(row) + " |" for row in table["rows"])
        rows += ["", table["note"], ""]
        write(OUT / "tables" / f"{table['id']}.md", "\n".join(rows))
        combined.extend(rows)
        aligns = "l" + "r"*(len(table["headers"])-1)
        body = ["\\begin{table}[htbp]", "\\centering", "\\small",
                "\\caption{" + tex_escape(table["title"]) + "}",
                "\\label{tab:" + table["id"].replace("_", "-") + "}",
                "\\resizebox{\\linewidth}{!}{%", "\\begin{tabular}{" + aligns + "}", "\\toprule",
                " & ".join(tex_escape(x) for x in table["headers"]) + r" \\", "\\midrule"]
        body += [" & ".join(tex_escape(x) for x in row) + r" \\" for row in table["rows"]]
        body += ["\\bottomrule", "\\end{tabular}}", "\\par\\smallskip",
                 "\\begin{minipage}{\\linewidth}\\footnotesize " + tex_escape(table["note"]) + "\\end{minipage}",
                 "\\end{table}", ""]
        write(OUT / "tables" / f"{table['id']}.tex", "\n".join(body))
        tex.append("\\input{tables/" + table["id"] + ".tex}")
    write(OUT / "tables.md", "\n".join(combined))
    write(OUT / "tables.tex", "\n".join(tex) + "\n")
    put(OUT / "table_data.json", items)


def audit_repeat_reuse():
    """Read-only equivalence audit; no label is copied or rebound."""
    def bundle(name):
        with gzip.open(EXPORT / f"{name}.json.gz", "rt", encoding="utf-8") as f:
            return json.load(f)

    main = {(r["question_id"],r["run"]["system"]):r for r in bundle("main")["records"]}
    main_map = load(EXPORT / "reviews/main/final_test/mapping_private.json")
    samples = {(v["question_id"],v["system"]):(k,v) for k,v in main_map["samples"].items()}
    main_labels = load(EXPORT / "reviews/main/final_test/answer_labels.json")
    main_contexts = load(EXPORT / "reviews/main/final_test/context_labels.json")
    keys = ("question", "answer", "abstained", "claims", "citations", "raw_citations", "cited_passages",
            "generation_parse_error", "evidence", "evidence_token_estimate", "prompt_sha256", "model_digest",
            "generation_settings", "generator_options", "corpus_hash", "graph_hash")
    checks = []
    for name in ("repeat_1", "repeat_2", "repeat_3"):
        mapping = load(EXPORT / f"reviews/{name}/final_test/mapping_private.json")
        target_samples = {(v["question_id"],v["system"]):(k,v) for k,v in mapping["samples"].items()}
        source_pools = load(EXPORT / "reviews/main/final_test/relevance_labels.json")
        target_pools = load(EXPORT / f"reviews/{name}/final_test/relevance_labels.json")
        source_pool_hashes, target_pool_hashes = main_map["pool_hashes"], mapping["pool_hashes"]
        for record in bundle(name)["records"]:
            key = record["question_id"], record["run"]["system"]
            source = main[key]["run"]
            target = record["run"]
            differing = [k for k in keys if source.get(k) != target.get(k)]
            for field in ("final_context", "reranked_candidates"):
                if (field in source["evidence_trace"]["stages"]) != (field in target["evidence_trace"]["stages"]):
                    differing.append(f"trace.{field}.presence")
                a,b = [r["evidence_trace"]["stages"].get(field,[]) for r in (source,target)]
                if a != b:
                    differing.append(f"trace.{field}.ids")
                if [source["evidence_trace"]["passages"][k] for k in a] != [target["evidence_trace"]["passages"][k] for k in b]:
                    differing.append(f"trace.{field}.passages")
            sid, source_binding = samples[key]
            tid, target_binding = target_samples[key]
            qid = key[0]
            pool_same = (qid not in target_pools or
                         (source_pool_hashes[qid] == target_pool_hashes[qid] and
                          set(source_pools[qid]["grades"]) == set(target_pools[qid]["grades"])))
            checks.append({"run": name, "question_id": qid, "system": key[1],
                           "main_sample_id": sid, "repeat_sample_id": tid,
                           "main_binding": source_binding["binding"], "repeat_binding": target_binding["binding"],
                           "differing_review_inputs": differing,
                           "source_answer_status": main_labels[sid]["status"],
                           "source_context_status": main_contexts[sid]["status"],
                           "relevance_pool_identity_matches": pool_same,
                           "candidate_for_explicit_provenance_reuse": not differing and pool_same and
                           main_labels[sid]["status"] == "complete"})
    return {"schema": "read_only_repeat_reuse_audit_v1", "records_checked": len(checks),
            "candidate_responses": sum(r["candidate_for_explicit_provenance_reuse"] for r in checks),
            "status": "audit_only_no_labels_copied", "checks": checks,
            "remaining_action": "Implement and validate a separate provenance-bound label migration; "
                                "preserve source adjudications and original repeat templates; do not count repeats as independent questions."}


def export_figures(summary, collection):
    if PLOT_DEPS.exists():
        sys.path.insert(0, str(PLOT_DEPS))
    os.environ["MPLCONFIGDIR"] = str(ROOT / "derived/artifacts/thesis_plot_cache")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold", "axes.labelcolor": "#222222",
                         "text.color": "#222222", "svg.fonttype": "none", "svg.hashsalt": "thesis_results_v1",
                         "savefig.facecolor": "white"})
    registry = []

    def save(fig, stem, caption):
        for suffix in ("png", "svg"):
            metadata = {"Date": None} if suffix == "svg" else {"Software": "Matplotlib"}
            fig.savefig(OUT / "figures" / f"{stem}.{suffix}", dpi=300, metadata=metadata)
        registry.append({"id": stem, "caption": caption})
        plt.close(fig)

    def bars(ax, labels, values, annotations, title, ylim=100):
        ax.bar(labels, values, color=[COLORS[s] for s in labels], width=.6, zorder=3)
        ax.set_ylim(0,ylim)
        ax.set_title(title, fontsize=11, pad=12)
        ax.set_ylabel("Percent")
        ax.grid(axis="y", color="#E5E7EB", zorder=0)
        ax.set_axisbelow(True)
        for i,(v,label) in enumerate(zip(values,annotations)):
            ax.text(i,v+ylim*.023,label,ha="center",va="bottom",fontsize=10)

    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(1,3,figsize=(11.6,4.5))
    for ax,metric,title,negative in zip(axs,("fact_f1","strict_answer_success","correct_abstention"),
                                      ("Fact F1 (64 answerable)","Strict success (64 answerable)","Scoped abstention (16 negatives)"),
                                      (False,False,True)):
        vals = [100*macro(summary,s,metric,negative=negative) for s in SYSTEMS]
        n = 16 if negative else 64
        annotations = [f"{v:.1f}%" if metric=="fact_f1" else f"{round(v*n/100)}/{n}" for v in vals]
        bars(ax,list(SYSTEMS),vals,annotations,title)
    fig.suptitle("Answer quality: retrieval systems compared with LLM alone",fontsize=14,fontweight="bold",y=.97)
    fig.text(.5,.025,"A: LLM alone   B: vector RAG   C: hybrid RAG   D: hybrid RAG + Kosovo KG\nF1 gives partial credit; strict success and scoped abstention are separate outcomes.",ha="center",fontsize=9)
    fig.subplots_adjust(left=.06,right=.985,top=.80,bottom=.21,wspace=.32)
    save(fig,"01_answers_vs_llm", "Main final-test answer quality. Fact F1 and strict success cover the same 64 "
         "answerable questions per system; corpus-relative abstention covers 16 separate negative questions. "
         "All F1 values are macro means. Bars show observed scores without confidence intervals.")

    fig, axs = plt.subplots(1,3,figsize=(11.6,4.5))
    for ax,metric,title in zip(axs,("all_evidence_at_3000","context_sufficient","ndcg_at_10"),
                               ("Complete annotated evidence","Semantically sufficient context","Passage ranking: nDCG@10")):
        vals = [macro(summary,s,metric) for s in "BCD"]
        if metric=="ndcg_at_10":
            bars(ax,list("BCD"),[100*v for v in vals],[f"{v:.3f}" for v in vals],title)
            ax.set_yticks([0,25,50,75,100],["0","0.25","0.50","0.75","1.00"])
            ax.set_ylabel("nDCG@10 (0-1)")
        else:
            bars(ax,list("BCD"),[100*v for v in vals],[f"{round(v*64)}/64" for v in vals],title)
    fig.suptitle("Retrieval quality on 64 answerable final-test questions",fontsize=14,fontweight="bold",y=.97)
    fig.text(.5,.035,"Complete span-set coverage and semantic sufficiency are distinct. A has no retrieval score.\nThe prespecified C-D inference uses the 52-question Kosovo subset (Figure 3).",ha="center",fontsize=9)
    fig.subplots_adjust(left=.06,right=.985,top=.80,bottom=.21,wspace=.35)
    save(fig,"02_retrieval", "Retrieval and final-context quality for B-D on all 64 answerable questions. "
         "nDCG uses the graded pooled relevance judgments. Evidence coverage and semantic sufficiency have separate definitions. "
         "The mixed-domain population is descriptive and does not replace the 52-question primary endpoint.")

    labels, effects, lows, highs = [],[],[],[]
    specs = [("primary","Complete evidence - PRIMARY",52),
             ("context_sufficient","Sufficient context",52),("fact_f1","Macro fact F1",52),
             ("strict_answer_success","Strict answer success",52),
             ("grounded_answer_success","Grounded answer success",52),
             ("faithfulness","Context grounding",50),("citation_coverage","Citation coverage",50),
             ("citation_precision","Citation precision",49)]
    for metric,label,n in specs:
        v = summary["primary"]["primary_case_family"] if metric=="primary" else summary["secondary_kosovo_D_minus_C"][metric]["primary_case_family"]
        labels.append(f"{label} (n={n})")
        effects.append(v["difference_percentage_points"])
        lows.append(v["ci95_percentage_points"][0]); highs.append(v["ci95_percentage_points"][1])
    fig,ax = plt.subplots(figsize=(11.4,6.2))
    ypos = np.arange(len(labels))
    ax.axhspan(-.45,.45,color="#E1F2EB",zorder=0)
    ax.axvline(0,color="#8A8A8A",linestyle="--",linewidth=1)
    for i,(v,lo,hi) in enumerate(zip(effects,lows,highs)):
        color=COLORS["D"] if i==0 else "#334155"
        ax.errorbar(v,i,xerr=[[v-lo],[hi-v]],fmt="o",capsize=4,color=color,markersize=7,zorder=3)
        ax.text(28,i,f"{v:+.2f} [{lo:+.2f}, {hi:+.2f}]",va="center",fontsize=9)
    ax.set_yticks(ypos,labels)
    ax.invert_yaxis(); ax.set_xlim(-16,47)
    ax.set_xticks([-10,0,10,20],["-10","0","+10","+20"])
    ax.set_xlabel("D minus C (percentage points); positive values favor D")
    ax.set_title("Paired Kosovo comparison: effect sizes and 95% intervals",pad=16,fontsize=14)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y",length=0)
    fig.text(.5,.035,"52 answerable Kosovo questions; conditional claim/citation metrics use matched defined pairs.\nCase-family bootstrap: 5,000 paired resamples. Only the first endpoint is confirmatory; secondary intervals are unadjusted.",ha="center",fontsize=9)
    fig.subplots_adjust(left=.34,right=.985,top=.87,bottom=.17)
    save(fig,"03_kosovo_paired_effects", "Prespecified D-C complete-evidence effect and descriptive secondary effects "
         "on answerable Kosovo questions. All axes use percentage points. Intervals are the existing paired case-family "
         "cluster bootstrap; conditional pair counts are shown. Intervals spanning zero do not establish an improvement "
         "for that metric. nDCG, with a different raw scale, is reported in Table 7.")

    fig,axs = plt.subplots(1,2,figsize=(10.8,4.8),sharex=True)
    for ax,condition,title in zip(axs,("model_cold","warm"),("Model-cold","Warm")):
        for i,s in enumerate(SYSTEMS):
            v = collection["performance"][f"{condition}/{s}"]["measurements"]["client_seconds"]
            ax.plot([v["p50"],v["p95"]],[i,i],color=COLORS[s],linewidth=2)
            ax.scatter(v["p50"],i,s=65,color=COLORS[s],zorder=3)
            ax.scatter(v["p95"],i,s=36,color=COLORS[s],marker="|",zorder=3)
            ax.text(v["p95"]+2,i,f"{v['p50']:.1f} / {v['p95']:.1f}",va="center",fontsize=9)
        ax.set_yticks(range(4),list(SYSTEMS));ax.invert_yaxis();ax.set_xlim(0,193)
        ax.set_xticks([0,50,100,150]);ax.set_xlabel("Client elapsed seconds (lower is faster)")
        ax.set_title(title);ax.grid(axis="x",color="#E5E7EB");ax.set_axisbelow(True)
    fig.suptitle("Controlled response times: 20 questions per system and condition",fontsize=13,fontweight="bold",y=.97)
    fig.text(.5,.025,"Dot = p50; right tick = p95 (distribution percentiles, not uncertainty intervals).\nModel-cold unloads the model; OS/service caches remain. Warm can reuse prompt cache.",ha="center",fontsize=9)
    fig.subplots_adjust(left=.065,right=.985,top=.81,bottom=.22,wspace=.25)
    save(fig,"04_latency", "Controlled client-elapsed latency, with n=20 questions in each system-condition cell. "
         "Dots show medians and right ticks show 95th percentiles, not confidence limits. "
         "Measured deployment and caching conditions are held separate from the final-test accuracy population.")

    fig,ax = plt.subplots(figsize=(9.7,4.8))
    x = np.arange(2);width=.17
    for i,s in enumerate(SYSTEMS):
        vals=[100*macro(summary,s,"fact_f1",track) for track in ("Kosovo answerable","Constitution answerable")]
        pos=x+(i-1.5)*width
        ax.bar(pos,vals,width,color=COLORS[s],label=f"{s}: {NAMES[s]}",zorder=3)
        for p,v in zip(pos,vals):ax.text(p,v+1.8,f"{v:.1f}",ha="center",fontsize=9)
    ax.set_ylim(0,100);ax.set_ylabel("Macro fact F1 (%)")
    ax.set_xticks(x,["Kosovo judgments (n=52)","Constitutions (n=12)"])
    ax.grid(axis="y",color="#E5E7EB");ax.set_axisbelow(True)
    ax.set_title("Answer quality within and beyond the focused graph domain",fontsize=13,pad=16)
    ax.legend(ncol=2,loc="upper left",fontsize=9,frameon=False)
    fig.text(.5,.025,"Each question has equal weight within its population. Subgroup means are descriptive.\nThe 12 constitution items test transfer beyond the Kosovo graph; they are separate from the primary population.",ha="center",fontsize=9)
    fig.subplots_adjust(left=.08,right=.985,top=.85,bottom=.22)
    save(fig,"05_domain_results", "Macro fact F1 by source domain. Kosovo has 52 answerable questions; constitutions "
         "have 12. D has the highest observed Kosovo F1, while C has the highest observed constitution F1. "
         "No new subgroup significance tests are implied.")
    put(OUT / "figure_captions.json",registry)
    write(OUT / "figure_captions.md","# Figure captions\n\n"+"\n\n".join(
        f"**Figure {i}.** {r['caption']}\n\n[PNG](figures/{r['id']}.png) | [SVG](figures/{r['id']}.svg)"
        for i,r in enumerate(registry,1))+"\n")
    return registry, {name:importlib.metadata.version(name) for name in
                      ("matplotlib","numpy","contourpy","cycler","kiwisolver","pillow",
                       "packaging","pyparsing","python-dateutil","six")}


def export_docs(summary,collection,reuse,figures):
    g = lambda s,m: macro(summary,s,m)
    baseline_lines=[]
    for s in "BCD":
        baseline_lines.append(f"- {s} versus A: macro fact F1 +{100*(g(s,'fact_f1')-g('A','fact_f1')):.2f} percentage points; "
                              f"strictly successful answers {round(64*g(s,'strict_answer_success'))}/64 versus 0/64; "
                              f"required facts recovered {group(summary,s)['micro_answer']['counts']['correct_facts']}/239 versus 11/239.")
    draft = ["# Results text for thesis integration", "", "## Systems compared with the LLM-only baseline", "",
             "The held-out final test contained 80 questions: 64 answerable and 16 corpus-relative negatives. "
             "All 320 A-D responses were scored against approved references using separate correctness, "
             "context-grounding and citation judgments. The author performed source-based adjudication with "
             "assisted reconciliation; this is not a multi-annotator or independent-judge reliability study.", "",
             "On answerable questions, macro fact F1 increased from 5.3% for A (LLM alone) to 45.8% for B "
             "(vector RAG), 56.2% for C (hybrid RAG) and 58.8% for D (hybrid RAG with the Kosovo KG). "
             "Strict success was 0/64, 11/64, 13/64 and 15/64, respectively. F1 rewards partial correctness "
             "and completeness and must not be described as the percentage of wholly correct answers.", "", *baseline_lines, "",
             "A falsely abstained on 47/64 answerable questions, compared with B 13/64, C 6/64 and D 8/64. "
             "Its short responses and frequent abstention therefore contextualize both its low completeness "
             "and its speed. The observed baseline gains apply to this frozen local model and protocol, "
             "rather than all possible LLM-only systems.", "", "## Primary graph-augmented comparison", "",
             "On the prespecified 52 answerable Kosovo questions, C supplied complete annotated evidence "
             "for 9/52 (17.3%) and D for 16/52 (30.8%). The paired D-C difference was +13.46 percentage "
             "points (95% case-family cluster-bootstrap interval +1.89 to +25.00; 42 clusters, 5,000 resamples). "
             "The shared-case-component sensitivity interval was +3.77 to +23.64 points (25 clusters). "
             "This endpoint measures retrieval coverage, not generated-answer accuracy.", "",
             "Kosovo macro fact F1 was C 52.0% and D 58.3%, a secondary paired difference of +6.26 points "
             "(95% unadjusted interval -0.92 to +13.80). Strict success was C 7/52 and D 10/52, a +5.77-point "
             "difference (interval -3.78 to +15.38). Those intervals include zero. Retrieval gains were "
             "therefore clearer than end-to-end answer gains. Secondary nDCG improved by +0.088 "
             "(interval +0.042 to +0.145 on the raw 0-1 scale).", "",
             "## Other dimensions and limitations", "",
             "All-domain citation precision was C 61.4% (62 defined responses) and D 58.0% (63 defined "
             "responses), while context grounding was C 70.5% (63) and D 74.5% (62). These conditional "
             "macro means have different defined populations. On 12 constitution questions, C had higher "
             "macro fact F1 (73.9%) than D (60.8%); the graph benefit was not universal. Correct scoped "
             "abstention remained low: A 0/16, B 5/16, C 3/16 and D 3/16.", "",
             "Controlled warm median client times were A 1.9, B 22.4, C 98.7 and D 111.9 seconds, with "
             "20 questions per system-condition cell. Model-cold medians were 9.8, 34.9, 109.7 and 119.8 "
             "seconds. C/D CPU reranking contributed substantial overhead. Sampled summed deployment "
             "RSS ranged from 5.01 to 7.37 GiB; it may double-count shared pages and does not measure GPU memory.", "",
             "Controls constrain causal attribution: complete evidence on 64 answerable final-test questions "
             "was D 22/64, flat metadata 21/64 and structure/citation control 22/64. Removing citation "
             "edges produced identical final contexts on 120/120 questions; those edges were inactive. "
             "These results support the tested graph-augmented pipeline, but do not isolate graph topology "
             "as the unique cause. Performance on a small frozen English-language corpus with single-author "
             "adjudication does not establish broad legal generalization or publication acceptance.", "",
             "Across the 20 prescribed stability questions per system, answer prose and final context "
             "were identical across main and all three repeats. This measures consistency, not correctness; "
             "repeats do not enlarge the independent question sample. Oracle answer accuracy and the "
             "fresh 40-question pilot/development semantic scores remain pending and are excluded here.", "",
             "All numeric entries are sourced from [certified final-test scores](../final_test_results_v1/) "
             "and the [verified collection/performance summary](../final_experiment_summary_v1/). "
             "No answer, reference, prompt, model, schedule or frozen evaluator was changed.", ""]
    write(OUT/"results_draft.md","\n".join(draft))
    remaining=["# Closure checklist", "", "## Completed and ready to report", "",
               "- Frozen corpus, vector index, reviewed graph, 120 reference/evidence records and A-D configurations.",
               "- All 976 planned generations and 600 control requests collected; no new generation is needed to score saved outputs.",
               "- Main final test: 320 answer/citation reviews, 192 applicable contexts, 1,037 passage grades and all corresponding metrics.",
               "- Primary paired interval and sensitivity analysis; descriptive secondary paired intervals.",
               "- Retrieval controls, exact-output stability, and all 160 cold/warm timing/memory measurements.",
               "- Ten Markdown/LaTeX tables, five PNG/SVG figures, captions and thesis results prose in this folder.", "",
               "## Remaining evaluation to close the full declared scope", "",
               "| Work | Remaining amount | Manual involvement | Why / next action |",
               "|---|---:|---|---|",
               "| Fresh pilot/development semantic scoring | 160 answers/citations, 96 contexts, 568 passage grades | Source judgments still needed | Complete the promised 120-question split-specific report; retain exploratory status |",
               "| Oracle answer diagnostic | 96 answers: 16 pilot, 16 development, 64 final | Correctness/claim judgments still needed | Score saved outputs with approved evidence; supplied evidence does not guarantee a correct answer |",
               "| Repeated-run semantic labels | 240 response templates, 162 applicable contexts, 852 grade slots | Avoid duplicate judgments where equivalence is certified | Bind reused adjudications with explicit source/target provenance and validate; never multiply independent n |",
               "| Consolidated evaluation closeout | One versioned report after the above | Approve any genuinely new reconciled judgments | Keep main, exploratory, repeats, controls and oracle populations separate |", "",
               f"The read-only [repeat-reuse audit](repeat_reuse_audit.json) checked {reuse['records_checked']} repeat responses; "
               f"{reuse['candidate_responses']} have matching review-relevant inputs, complete source answer labels and matching relevance pools. "
               "This is eligibility evidence only. No labels were copied, rebound or marked complete. "
               "The native 240 repeat answer rows, 162 context rows and 852 relevance slots remain pending.", "",
               "A provenance-bound reuse implementation should compare the question/scoring units, answer/abstention/claim/citation payload, "
               "ordered E labels and exact source spans/text, relevant ranking and pool identity. Revalidate all source/target bindings and "
               "write separate derived labels/receipts rather than overwriting original templates. If any input differs, retain a new review item.", "",
               "## Thesis work after evaluation closure", "",
               "1. Integrate the methods and results text, tables and vector figures into the thesis. Match terminology to the frozen protocol.",
               "2. Document corpus selection, English translation limitations, single-author adjudication, pooled relevance, cache/hardware conditions, "
               "and the limited topology-specific attribution. Manual curation time is unmeasured; do not invent it.",
               "3. Archive the reproducibility bundle and input/output hash manifest; verify all commands, links, counts and split boundaries.", "",
               "No additional main final-test review is required. D v2, further tuning, new questions and re-generation are outside this closure path. "
               "The 13 unresolved Gazette publication dates and unknown constitution effective dates remain declared source metadata limitations; "
               "they do not reopen the already frozen source snapshots or final-test labels.", "",
               "## Where the next review material already exists", "",
               "- [Pilot packets](../final_experiment_v1/reviews/main/pilot/) and [development packets](../final_experiment_v1/reviews/main/development/).",
               "- [Saved oracle answers](../final_experiment_summary_v1/oracle_answers.md), with split headings.",
               "- [Main A-D answers](../final_experiment_v1/main_answers.md), preserving pilot/development/final separation.",
               "- [Exact pending-label inventory](../final_test_results_v1/remaining_work.md).", "",
               "Next prompt: \"Prepare the remaining pilot/development and oracle review handoff, implement separately bound reuse for verified "
               "identical repeats, and show me only the genuinely new judgments needed. Preserve all frozen systems and original review artifacts.\"", ""]
    write(OUT/"closure_checklist.md","\n".join(remaining))
    readme=["# Thesis results package", "", "**Main final-test evaluation and presentation: complete. Full 120-question exploratory/oracle/repeat semantic closeout: pending.**", "",
            "A is the LLM alone, B vector RAG, C hybrid retrieval with reranking, and D hybrid retrieval with the reviewed Kosovo KG. "
            "This package makes B/C/D gains over A explicit, alongside the separate prespecified C-D comparison. "
            "It reads saved certified scores; it does not rerun or relabel a system.", "",
            "## Open these first", "",
            "1. [Tables](tables.md): ten thesis tables with counts, units, conditional denominators and limitations.",
            "2. [Figures and captions](figure_captions.md): five scientific figures, 300-dpi PNG and editable vector SVG.",
            "3. [Results prose](results_draft.md): source-linked draft for thesis integration.",
            "4. [Closure checklist](closure_checklist.md): completed work, remaining manual judgments and technical closeout.", "",
            "## Observed baseline improvements", "", *baseline_lines, "",
            "These differences use the same 64 answerable held-out questions and are descriptive; no new baseline significance tests were added. "
            "Retrieval/citation/grounding scores for A are N/A, not zero.", "", "## Figures", ""]
    for i,f in enumerate(figures,1):
        readme += [f"### Figure {i}","",f"![Figure {i}](figures/{f['id']}.png)","",f["caption"],""]
    readme += ["## Export and reproduction", "",
               "Markdown tables can be copied into documents. SVG figures preserve vector text and lines. "
               "[tables.tex](tables.tex) includes the ten LaTeX fragments; load `booktabs` and `graphicx`. "
               "Compile from this package folder or adjust input paths. The wide appendix tables use linewidth scaling; "
               "choose final thesis placement and font size during document integration.", "",
               "From the repository root, install plotting-only dependencies into the isolated ignored folder if absent:", "",
               "```powershell", "& derived/.venv/Scripts/python.exe -m pip install --no-deps --target derived/artifacts/reporting_dependencies_v1 -r derived/requirements-reporting.txt",
               "& derived/.venv/Scripts/python.exe derived/build_thesis_results.py", "```", "",
               "The existing experiment environment supplies its already installed numpy, Pillow, packaging, pyparsing, dateutil and six; "
               "their actual versions are recorded in [validation.json](validation.json). No package is installed into the frozen environment. "
               "The builder refuses changed certified inputs under this output version; use a new version after any new adjudication. "
               "Tables use full-precision source values and round only for display. [Table data](table_data.json), "
               "[plot inputs](figure_data.json) and [validation](validation.json) retain provenance. "
               "Only existing paired confidence intervals are displayed; no new hypothesis, metric or weighted overall score was introduced.", ""]
    write(OUT/"README.md","\n".join(readme))


def validate_sources(summary,rows):
    assert len(rows)==320 and len({r['question_id'] for r in rows})==80
    checks=0
    for s in SYSTEMS:
        selected=[r for r in rows if r['system']==s and r['answerable']]
        assert len(selected)==64 and all(r['answer_review_status']=='complete' for r in selected)
        for metric in ("fact_f1","fact_recall","strict_answer_success","false_abstention",
                       "all_evidence_at_3000","context_sufficient","ndcg_at_10","faithfulness",
                       "citation_precision","citation_coverage"):
            defined=[r[metric] for r in selected if r[metric] is not None]
            g=group(summary,s)[metric]
            assert g['n_scored']==len(defined)
            assert (not defined and g['macro'] is None) or math.isclose(mean(defined),g['macro'],abs_tol=1e-12)
            checks+=1
        for key,value in group(summary,s)['micro_answer']['counts'].items():
            assert sum(r['counts'][key] for r in selected)==value
        assert group(summary,s)['micro_answer']['counts']['required_facts']==239
    assert summary['primary']['primary_case_family']['n_questions']==52
    return checks


def main():
    # Preserve every certified input and original experiment artifact listed by the preceding verified reports.
    certified=load(RESULTS/'validation.json')
    paths={ROOT/k for k in certified['input_files_sha256']}
    paths.update(p for base in (RESULTS,COLLECTION) for p in base.rglob('*') if p.is_file())
    paths.update(EXPORT/f'{r}.json.gz' for r in ('main','repeat_1','repeat_2','repeat_3'))
    paths.update(p for p in (EXPORT/'reviews').rglob('*.json'))
    inputs={relative(p):sha(p.read_bytes()) for p in sorted(paths)}
    for path,expected in certified['input_files_sha256'].items():
        if inputs[path]!=expected:
            raise ValueError(f'Certified source changed: {path}; recertify in a new version.')
    previous=OUT/'validation.json'
    if previous.exists() and load(previous)['input_files_sha256']!=inputs:
        raise ValueError('Changed report inputs: preserve thesis_results_v1 and use a new output version.')
    summary,collection=load(RESULTS/'summary.json'),load(COLLECTION/'summary.json')
    rows=load(RESULTS/'per_response.json')
    check_count=validate_sources(summary,rows)
    OUT.mkdir(parents=True,exist_ok=True)
    items=tables(summary,collection)
    export_tables(items)
    reuse=audit_repeat_reuse()
    put(OUT/'repeat_reuse_audit.json',reuse)
    figures,versions=export_figures(summary,collection)
    put(OUT/'figure_data.json',{'groups':summary['groups'],'populations_by_track':summary['populations_by_track'],
                              'primary':summary['primary'],'secondary':summary['secondary_kosovo_D_minus_C'],
                              'performance':collection['performance']})
    export_docs(summary,collection,reuse,figures)
    assert all(sha((ROOT/p).read_bytes())==h for p,h in inputs.items()), 'Protected file changed'
    outputs={relative(p):sha(p.read_bytes()) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='validation.json'}
    put(OUT/'validation.json',{'schema':'thesis_results_validation_v1','status':'complete',
                             'source_arithmetic_checks':check_count,'main_final_test_responses':320,
                             'main_final_test_answerable_questions':64,'main_final_test_negative_questions':16,
                             'protected_files_unchanged':True,'input_files_sha256':inputs,
                             'output_files_sha256':outputs,'builder_sha256':sha(Path(__file__).read_bytes()),
                             'reporting_requirements_sha256':sha((ROOT/'derived/requirements-reporting.txt').read_bytes()),
                             'plotting_package_versions':versions,'tables':len(items),'figures':len(figures),
                             'new_generations':0,'labels_changed':0,'frozen_systems_changed':False,
                             'repeat_reuse_candidates':reuse['candidate_responses'],'repeat_labels_imported':0,
                             'confidence_intervals':'existing certified D-C intervals only; no new inference',
                             'latex_compilation':'not performed; document integration remains separate'})
    print(json.dumps({'output':relative(OUT),'tables':len(items),'figures':len(figures),
                      'protected_files':len(inputs),'source_checks':check_count,
                      'repeat_reuse_candidates':reuse['candidate_responses'],'new_generations':0}))


if __name__=='__main__':
    main()
