"""Reuse approved labels only for exact non-operational repeat inputs; never regenerate."""
from __future__ import annotations

import copy

from diagnostic_review import main_inputs,repeat_inputs,sealed_inputs
from evaluation_core import BENCH,ROOT,binding,canonical,load,semantic,sha
from evaluate_benchmark import score,write_scores
from exploratory_review import SOURCE,check_protected,native,subset,write_json

OUT=BENCH/"repeat_label_reuse_v1"
RUN_OPERATIONAL={"run_id","latency_seconds","total_latency_seconds","ollama_timings"}
SCORE_OPERATIONAL={"api_total_latency_seconds","client_latency_seconds","generation_latency_seconds"}


def review_view(record):
    return {"question_id":record["question_id"],"run":{k:v for k,v in record["run"].items() if k not in RUN_OPERATIONAL}}


def require_same(source,target):
    if review_view(source)!=review_view(target):
        raise ValueError("Repeat review inputs differ; new judgments are required")
    return sha(canonical(review_view(source)))


def rebind(annotation,source_binding,target_binding,proof):
    if annotation["binding"]!=source_binding or annotation["status"] not in {"complete","not_applicable"}:
        raise ValueError("Cannot reuse an unresolved or misbound annotation")
    if annotation["origin"]!="human":raise ValueError("Reuse needs an approved source judgment")
    result=copy.deepcopy(annotation)
    result["binding"]=target_binding
    result["reuse_provenance"]={**proof,"source_binding":source_binding,"source_annotation_sha256":sha(canonical(annotation))}
    return result


def run():
    preserved=sealed_inputs()
    if (OUT/"validation.json").exists():
        previous=load(OUT/"validation.json")
        if previous["source_files_sha256"]!=preserved:raise ValueError("Preserve completed reuse version; inputs changed")
        for name,digest in previous["output_files_sha256"].items():
            if sha((OUT/name).read_bytes())!=digest:raise ValueError("Refusing to overwrite edited repeat diagnostic outputs")
        print("Verified completed repeat-label reuse; existing outputs unchanged")
        return
    gold,main,export,lock=main_inputs()
    source_folder=native("final_test")
    source_mapping=load(source_folder/"mapping_private.json")
    source_answer=load(source_folder/"answer_labels.json")
    source_context=load(source_folder/"context_labels.json")
    source_relevance=load(source_folder/"relevance_labels.json")
    original_scores=load(BENCH/"final_test_results_v1/per_response.json")
    source_scores={(r["question_id"],r["system"]):r for r in original_scores}
    by_key={(r["question_id"],r["run"]["system"]):r for r in main["records"]}
    if source_mapping["bundle_hash"]!=sha(canonical(subset(gold,main,"final_test"))):
        raise ValueError("Source manifest differs from approved main split")
    plans=[];audit=[]
    for name in ("repeat_1","repeat_2","repeat_3"):
        bundle=repeat_inputs(name,gold,export,lock)
        folder=SOURCE/"reviews"/name/"final_test"
        mapping=load(folder/"mapping_private.json")
        if mapping["bundle_hash"]!=sha(canonical(bundle)) or mapping["inventory_hash"]!=gold.manifest["inventory_hash"]:
            raise ValueError("Repeat review manifest differs")
        target_answer=load(folder/"answer_labels.json");target_context=load(folder/"context_labels.json")
        target_relevance=load(folder/"relevance_labels.json")
        for r in bundle["records"]:
            key=r["question_id"],r["run"]["system"];source=by_key[key]
            fingerprint=require_same(source,r)
            sb,tb=binding(gold,source),binding(gold,r);sid,tid="S"+sb[:16],"S"+tb[:16]
            if mapping["samples"].get(tid)!={"question_id":key[0],"system":key[1],"binding":tb}:
                raise ValueError("Target sample binding differs")
            semantic(gold,source,source_answer[sid],source_context[sid])
            proof={"method":"exact_non_operational_run_inputs_v1","source_run":"main","source_sample_id":sid,
                   "source_labels_folder":source_folder.relative_to(ROOT).as_posix(),"target_run":name,
                   "target_sample_id":tid,"review_input_sha256":fingerprint,
                   "excluded_fields":sorted(RUN_OPERATIONAL),"new_human_judgment":False}
            target_answer[tid]=rebind(source_answer[sid],sb,tb,proof)
            target_context[tid]=rebind(source_context[sid],sb,tb,proof)
            semantic(gold,r,target_answer[tid],target_context[tid])
            audit.append({"question_id":key[0],"system":key[1],**proof,"source_binding":sb,"target_binding":tb,
                          "source_answer_sha256":sha(canonical(source_answer[sid])),
                          "source_context_sha256":sha(canonical(source_context[sid]))})
        for qid,pool in target_relevance.items():
            old=source_relevance[qid]
            if (old["pool_hash"]!=pool["pool_hash"] or source_mapping["pool_hashes"][qid]!=mapping["pool_hashes"][qid]
                    or source_mapping["pooled_passages"][qid]!=mapping["pooled_passages"][qid]
                    or set(old["grades"])!=set(pool["grades"]) or old["origin"]!="human"
                    or any(g["grade"] not in (0,1,2) or not g["reason"] for g in old["grades"].values())):
                raise ValueError("Relevance pool or approved grade inventory differs")
            target_relevance[qid]={**copy.deepcopy(old),"reuse_provenance":{
                "method":"identical_hashed_pool_v1","source_file":(source_folder/"relevance_labels.json").relative_to(ROOT).as_posix(),
                "source_pool_sha256":sha(canonical(old)),"source_run":"main","target_run":name,"new_human_judgment":False}}
        plans.append((name,bundle,mapping,target_answer,target_context,target_relevance))
    # All equivalence checks finish before any target label is written.
    for name,bundle,mapping,answers,contexts,relevance in plans:
        dest=OUT/name/"labels"
        for filename,value in (("mapping_private.json",mapping),("answer_labels.json",answers),
                               ("context_labels.json",contexts),("relevance_labels.json",relevance)):
            write_json(dest/filename,value,protect=True)
        rows,metrics=score(gold,bundle,dest)
        for row in rows:
            old=source_scores[(row["question_id"],row["system"])]
            if {k:v for k,v in row.items() if k not in SCORE_OPERATIONAL}!={k:v for k,v in old.items() if k not in SCORE_OPERATIONAL}:
                raise ValueError("Reused repeat score differs from main beyond timing")
        write_scores(OUT/name/"scores",rows,metrics)
    check_protected(preserved)
    validation={"schema":"provenance_bound_repeat_reuse_v1","status":"complete","responses_reused":len(audit),
                "contexts_reused":sum(v["status"]=="complete" for p in plans for v in p[4].values()),
                "relevance_grade_slots_reused":sum(len(v["grades"]) for p in plans for v in p[5].values()),
                "distinct_stability_questions":20,"additional_independent_questions":0,
                "new_generations":0,"new_manual_judgments":0,"main_results_changed":False,
                "original_repeat_templates_changed":False,"all_non_timing_scores_equal_main":True,
                "source_files_sha256":preserved,"checks":audit}
    readme=["# Repeated-run semantic review — verified reuse","",
            "All 240 repeat answers have exactly the same non-operational run inputs as their approved main counterparts, "
            "including prose, raw response, prompt/model/configuration, all evidence stages, E ordering and citations. "
            "Only run IDs, timings and timing/token telemetry differ. Complete source adjudications were rebound to the actual target-record hashes; "
            "original main labels and native repeat templates remain unchanged.","",
            "| Run | Answers | Applicable contexts | Relevance grade slots | Scores |","|---|---:|---:|---:|---|"]
    for name,_,_,answers,contexts,relevance in plans:
        readme.append(f"| {name} | {len(answers)} | {sum(v['status']=='complete' for v in contexts.values())} | "
                      f"{sum(len(v['grades']) for v in relevance.values())} | [Report]({name}/scores/report.md) |")
    readme += ["","The [audit and provenance](validation.json) identify each source/target binding and source-label hash. "
               "All non-timing scores equal the corresponding main scores. These are 20 distinct stability questions repeated three times, "
               "not 240 new test questions. No accuracy inference or main denominator is enlarged.","",
               "No repeated-answer/context/relevance manual labeling remains. Oracle answer judgments are separate: "
               "see [the remaining oracle review](../oracle_review_v1/README.md).",""]
    (OUT/"README.md").write_text("\n".join(readme),encoding="utf-8",newline="\n")
    validation["output_files_sha256"]={p.relative_to(OUT).as_posix():sha(p.read_bytes()) for p in OUT.rglob("*") if p.is_file()}
    write_json(OUT/"validation.json",validation,protect=True)
    print("Reused 240 answers, 162 contexts and 852 relevance grade slots; main results preserved")


if __name__=="__main__":run()
