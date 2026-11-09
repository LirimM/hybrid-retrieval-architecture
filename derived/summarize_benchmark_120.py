"""Publish supplementary 120-question scores only after complete exploratory adjudication."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from evaluate_benchmark import score, write_scores
from evaluation_core import aggregate, canonical, sha
from exploratory_review import (BENCH, HANDOFF, LABEL_FILES, ROOT, SPLITS, check_protected, inputs,
                                load, native, protected_inputs, readiness, subset, working, write_json)

DEFAULT_OUTPUT=BENCH/"supplementary_120_results_v1"


def require_complete(state):
    if state["status"]!="ready" or not state["supplementary_120_semantic_results_available"]:
        raise ValueError("Both exploratory batches need complete adjudicated labels and all six import receipts")


def validate_receipts():
    for split in SPLITS:
        for phase,filename in (("contexts","context_labels.json"),("answers","answer_labels.json"),("relevance","relevance_labels.json")):
            receipt=load(HANDOFF/"_private"/f"{split}_{phase}_import_receipt.json")
            if (receipt.get("status")!="complete" or receipt.get("origin")!="author_adjudicated"
                    or receipt.get("split")!=split or receipt.get("phase")!=phase
                    or receipt["imported_labels_sha256"]!=sha(canonical(load(working(split)/filename)))
                    or receipt["manifest_sha256"]!=sha((HANDOFF/"_private"/f"{split}_manifest.json").read_bytes())):
                raise ValueError("An exploratory label set differs from its approved import receipt")


def status_text(state):
    complete=state["status"]=="ready"
    rows=["# Supplementary 120-question evaluation readiness","",
          ("The 80-question final test and all 40 pilot/development reviews are complete. All six approved imports are recorded; "
           "the original saved responses and held-out labels remain unchanged." if complete else
          "The 80-question final test remains complete. The 40 exploratory main questions are not yet included "
          "in a fully adjudicated combined semantic result unless all rows below are complete. "
          "Saved mechanical retrieval coverage is already available; pending semantic labels are not zero scores."),"",
          "| Split | Answers complete / 80 | Contexts complete / 48 | Relevance grades | Import receipts |",
          "|---|---:|---:|---:|---:|"]
    for split,row in state["splits"].items():
        rows.append(f"| {split} | {row.get('answers',{}).get('complete',0)}/80 | "
                    f"{row.get('contexts',{}).get('complete',0)}/48 | {row.get('relevance_complete',0)}/{row.get('relevance_total','?')} | "
                    f"{sum(row.get('import_receipts',{}).values())}/3 |")
    rows.extend(["",f"Status: **{state['status']}**.","",
                 ("Open the [published supplementary results](../supplementary_120_results_v1/README.md). " if complete else
                  "Finish [the review worksheets](README.md), source reconciliation and import. ")+
                 "The supplementary report preserves pilot/development/final splits; the combined 120 view is descriptive. "
                 "The original 52-question Kosovo primary estimate is unchanged. Oracle/repeat labels are separate.",""])
    return "\n".join(rows)


def interpretation(summary):
    """Readable supplement; all cells come from the existing evaluator output."""
    def group(groups,system,kind="answerable"):
        return next(v for k,v in groups.items() if k.endswith(f"/{system}/{kind}"))
    def rate(value):
        return "N/A" if value["macro"] is None else f"{100*value['macro']:.1f}% (n={value['n_scored']})"
    def binary(value):
        return "N/A" if value["macro"] is None else f"{round(value['macro']*value['n_scored'])}/{value['n_scored']} ({100*value['macro']:.1f}%)"
    def rows(groups,metrics):
        out=["| Metric | A | B | C | D |","|---|---:|---:|---:|---:|"]
        for key,label,kind in metrics:
            cells=[]
            for system in "ABCD":
                item=group(groups,system,"negative" if kind=="negative" else "answerable")
                if kind=="micro":cells.append(f"{100*item['micro_answer']['f1']:.1f}%")
                elif kind=="score":cells.append("N/A" if item[key]["macro"] is None else f"{item[key]['macro']:.3f} (n={item[key]['n_scored']})")
                else:cells.append((binary if kind in {"count","negative"} else rate)(item[key]))
            out.append("| "+label+" | "+" | ".join(cells)+" |")
        return out
    primary=summary["primary"]["primary_case_family"]
    ci=primary["ci95_percentage_points"]
    lines=["# Interpretation of the supplementary 120-question evaluation","",
           "All 120 main questions now have completed author-adjudicated A–D answer/citation reviews. "
           "The six newly imported pilot/development worksheets add 160 answers, 96 applicable contexts and 568 passage grades. "
           "Together with the held-out set, this is 480 answers, 288 applicable contexts and 1,605 relevance judgments. "
           "All answers are the original saved outputs; no model was rerun.","",
           "The 80 held-out questions remain the primary scientific report. "
           "The 40 pilot/development questions and mixed 120-question analysis are supplementary/descriptive; "
           "development exposure prevents treating them as additional independent held-out observations.","",
           "## Held-out Kosovo primary inference remains unchanged","",
           f"On the 52 answerable Kosovo final-test questions, complete annotated evidence is C 9/52 versus D 16/52: "
           f"D−C = {primary['difference_percentage_points']:.2f} percentage points "
           f"(95% paired case-family cluster-bootstrap interval {ci[0]:.2f}–{ci[1]:.2f}). "
           "This is a retrieval result, not an answer-accuracy rate. "
           "The saved primary comparison and all 320 held-out per-response score records are exactly unchanged.","",
           "## Combined Kosovo domain — 76 answerable questions","",
           "This combines 52 held-out and 24 pilot/development Kosovo questions. Rates are descriptive.","",
           *rows(summary["combined_descriptive_by_domain"]["Kosovo"],[
               ("fact_f1","Macro fact F1","rate"),("strict_answer_success","Strict answer success","count"),
               ("all_evidence_at_3000","Complete annotated evidence @3000","count"),
               ("context_sufficient","Semantically sufficient context","count"),("ndcg_at_10","Pooled nDCG@10","score")]),"",
           "## All domains — 96 answerable questions; 24 negatives separate","",
           *rows(summary["combined_descriptive"],[
               ("fact_f1","Macro fact F1","rate"),("micro_answer","Pooled micro fact F1","micro"),
               ("strict_answer_success","Strict answer success","count"),
               ("all_evidence_at_3000","Complete annotated evidence @3000","count"),
               ("context_sufficient","Semantically sufficient context","count"),("ndcg_at_10","Pooled nDCG@10","score"),
               ("faithfulness","Context grounding (conditional macro)","rate"),
               ("incorrect_claim_rate","Source-incorrect claim rate (conditional macro)","rate"),
               ("unsupported_claim_rate","Source-unestablished claim rate (conditional macro)","rate"),
               ("citation_precision","Citation precision (conditional macro)","rate"),
               ("correct_abstention","Correct scoped abstention — 24 negatives","negative")]),"",
           "D has the highest combined macro fact F1 and evidence/context coverage. C and D tie at 25/96 strict successes. "
           "C has slightly higher conditional macro grounding and citation precision, and a lower source-incorrect claim rate. "
           "The supplement therefore supports a domain-specific retrieval/fact-coverage advantage, with mixed secondary answer-quality outcomes.","",
           "## Constitution comparison — 20 answerable questions","",
           *rows(summary["combined_descriptive_by_domain"]["Constitution"],[
               ("fact_f1","Macro fact F1","rate"),("strict_answer_success","Strict answer success","count"),
               ("all_evidence_at_3000","Complete annotated evidence @3000","count")]),"",
           "C performs better than D on these combined constitution questions. "
           "This population lies outside the focused Kosovo court graph; the results do not establish a universal KG advantage.","",
           "## Aggregation and limits","",
           "Macro fact F1 averages the per-question F1 values, including answerable abstentions. "
           "Micro F1 pools correct/source-checked claims and 317 mandatory fact units before computing precision, recall and F1. "
           "A larger micro score is not the same statistic as macro F1. "
           "Grounding/error/citation metrics show their conditional sample sizes; answers without material claims or emitted citations "
           "do not acquire perfect grounding or citation precision. A has no supplied context, so its grounding/retrieval entries are N/A. "
           "Source-incorrect and source-unestablished claims are reported separately; neither equals context-unsupported claims.","",
           "The additional labels are source-based proposals explicitly accepted by the thesis author, not a second independent annotation study. "
           "Required qualifications and claim granularity remain visible in the approved worksheets and provenance records. "
           "No new confirmatory confidence interval or significance claim is created from the mixed 120 questions. "
           "The original held-out uncertainty and limitations remain the basis of inference.","",
           "## Files and remaining work","",
           "- [Split comparison](README.md) and full [metrics including micro counts](metrics.json).",
           "- Per-answer scores: [CSV](per_response.csv), [JSON](per_response.json).",
           "- Separate [pilot](splits/pilot/report.md), [development](splits/development/report.md) and [final-test](splits/final_test/report.md) exports.",
           "- Original readable [all-120 A–D answers](../final_experiment_v1/main_answers.md).",
           "- [Approval and closure](../exploratory_review_v1/closure.md); [remaining work](remaining_work.md).","",
           "No further main-120 labeling is needed. Repeat-label reuse and 96 oracle answer reviews remain separate diagnostics; "
           "the original controlled-performance and retrieval-control measurements already exist.",""]
    return "\n".join(lines)


def export_complete(gold,bundle,output,preserved):
    validate_receipts()
    parts={}
    rows=[]
    relevance_labels={}
    for split in (*SPLITS,"final_test"):
        labels=working(split) if split in SPLITS else native(split)
        scored,summary=score(gold,subset(gold,bundle,split),labels)
        parts[split]={"rows":scored,"metrics":summary}
        relevance_labels[split]=load(labels/"relevance_labels.json")
        rows.extend(scored)
    old_rows=load(BENCH/"final_test_results_v1/per_response.json")
    if parts["final_test"]["rows"]!=old_rows:
        raise ValueError("Final-test response scores changed; supplementary publication refused")
    primary=parts["final_test"]["metrics"]["primary"]
    if primary!=load(BENCH/"final_test_results_v1/metrics.json")["primary"]:
        raise ValueError("Prespecified final-test primary comparison changed")
    if len(rows)!=480 or len({r["question_id"] for r in rows})!=120:
        raise ValueError("Supplementary response inventory differs")
    if Counter(r["system"] for r in rows)!={s:120 for s in "ABCD"}:
        raise ValueError("Missing or extra system responses")
    for row in rows:
        if row["answer_review_status"]!="complete" or row["context_review_status"] not in {"complete","not_applicable"}:
            raise ValueError("Incomplete semantic scores cannot enter supplementary results")
        if row["answerable"] and row["system"]!="A" and row["ndcg_at_10"] is None:
            grades=relevance_labels[row["split"]][row["question_id"]]["grades"]
            if not all(value["grade"]==0 for value in grades.values()):
                raise ValueError("Only a fully judged all-zero pool may have undefined answerable nDCG")
    combined=aggregate([{**r,"split":"combined_descriptive"} for r in rows])
    exploratory=aggregate([{**r,"split":"pilot_development_exploratory"} for r in rows if r["split"] in SPLITS])
    def domain(row):
        q=gold.questions[row["question_id"]]
        if q.get("track"):return q["track"].split()[0]
        return "Kosovo" if any(doc.startswith("case_") for doc in q["source_document_ids"]) else "Constitution"
    domains={track:aggregate([{**r,"split":"combined_descriptive"} for r in rows if domain(r)==track])
             for track in ("Kosovo","Constitution")}
    labels_hash={f"{split}/{name}":sha(((working(split) if split in SPLITS else native(split))/name).read_bytes())
                for split in (*SPLITS,"final_test") for name in LABEL_FILES}
    summary={"schema":"supplementary_120_results_v1","purpose":"final_evaluation",
             "inventory_hash":gold.manifest["inventory_hash"],"scoring_units_hash":gold.units_hash,
             "bundle_hash":sha(canonical(bundle)),"responses":480,"question_count":120,
             "answerable_questions":96,"negative_questions":24,"groups":aggregate(rows),
             "combined_descriptive":combined,"pilot_development_exploratory":exploratory,
             "combined_descriptive_by_domain":domains,"primary":primary,"input_labels_sha256":labels_hash,
             "limitations":["Combined 120 includes 40 development-exposed questions; no new confirmatory estimate",
                            "Use 96 answerable and 24 negative denominators separately; retain conditional metric counts",
                            "Pilot, development and final-test remain identifiable; the 52-Kosovo primary inference is unchanged",
                            "Oracle and repeated-run semantics are separate diagnostics, excluded here"]}
    if (output/"validation.json").exists() and load(output/"validation.json")["input_labels_sha256"]!=labels_hash:
        raise ValueError("Preserve this supplementary version; use a new output folder for changed adjudications")
    output.mkdir(parents=True,exist_ok=True)
    for split,part in parts.items():
        dest=output/"splits"/split
        dest.mkdir(parents=True,exist_ok=True)
        write_scores(dest,part["rows"],part["metrics"])
    write_scores(output,rows,summary)
    report=["# Supplementary 120-question results","",
            "The 80-question held-out report remains the main scientific evaluation; the 40 pilot/development "
            "questions are exploratory. Combined rates below are supplementary descriptions, not independent "
            "confirmation. All outputs use the original saved A-D responses under unchanged locks.","",
            "| Population / metric | A | B | C | D |","|---|---:|---:|---:|---:|"]
    for title,groups,prefix in (("Final-test answerable (64)",parts["final_test"]["metrics"]["groups"],"final_test"),
                                ("Pilot/development answerable (32)",exploratory,"pilot_development_exploratory"),
                                ("Combined answerable (96)",combined,"combined_descriptive")):
        for metric,label in (("fact_f1","Macro fact F1"),("strict_answer_success","Strict success"),
                             ("all_evidence_at_3000","Complete evidence"),("faithfulness","Context grounding"),
                             ("incorrect_claim_rate","Source-incorrect claim rate"),("unsupported_claim_rate","Source-unestablished claim rate")):
            values=[]
            for s in "ABCD":
                cell=groups[f"{prefix}/{s}/answerable"][metric]
                values.append("N/A" if cell["macro"] is None else f"{100*cell['macro']:.1f}% (n={cell['n_scored']})")
            report.append("| "+title+" · "+label+" | "+" | ".join(values)+" |")
    report.extend(["","Negative scoped abstention is separate in metrics.json: 16 final-test negatives, "
                   "8 pilot/development negatives, 24 combined negatives. Pooled micro counts, domain subsets, "
                   "all uncertainty and the original primary inference remain separately identified.",""])
    (output/"README.md").write_text("\n".join(report),encoding="utf-8",newline="\n")
    (output/"interpretation.md").write_text(interpretation(summary),encoding="utf-8",newline="\n")
    check_protected(preserved)
    write_json(output/"validation.json",{"schema":"supplementary_120_validation_v1","status":"complete",
               "input_files_sha256":preserved,"input_labels_sha256":labels_hash,
               "final_test_scores_unchanged":True,"primary_52_question_inference_unchanged":True,
               "new_generations":0,"original_native_labels_unchanged":True,"questions":120,"responses":480})
    print(f"Published adjudicated supplementary results to {output.relative_to(ROOT)}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT)
    args=parser.parse_args()
    output=args.output.resolve()
    if output==BENCH or not output.is_relative_to(BENCH):
        parser.error("Supplementary output must be a new folder under derived/benchmark")
    if output.exists() and any(output.iterdir()):
        validation=output/"validation.json"
        if not validation.exists() or load(validation).get("schema")!="supplementary_120_validation_v1":
            parser.error("Refusing an existing folder that is not this supplementary report version")
    state=readiness()
    HANDOFF.mkdir(parents=True,exist_ok=True)
    write_json(HANDOFF/"readiness.json",state)
    (HANDOFF/"readiness.md").write_text(status_text(state),encoding="utf-8",newline="\n")
    if state["status"]!="ready":
        print("Awaiting adjudication; no supplementary semantic result was published.")
        for split,row in state["splits"].items():print(split,row)
        return
    require_complete(state)
    preserved=protected_inputs()
    gold,bundle=inputs()
    export_complete(gold,bundle,output,preserved)


if __name__=="__main__":
    main()
