"""Identify genuinely new gold-context judgments without modifying A–D outputs."""
from __future__ import annotations

import copy
import re
from collections import Counter

from diagnostic_review import main_inputs,research_inputs,sealed_inputs,source_labels
from evaluation_core import BENCH,ROOT,TOKEN,canonical,emitted_citations,evidence_score,qualifications,sha
from exploratory_review import SOURCE,check_protected,load,write_json
from import_exploratory_review import worksheet
from prepare_answer_review_batch import add_worksheet_section
from prepare_exploratory_review import quote,references,supplied,targets,write
from review_exploratory_outputs import table

OUT=BENCH/"oracle_review_v1"


def parse_worksheet(text,phase):
    """Adapt final-test hyphen IDs to the existing exploratory table grammar."""
    ids=re.findall(r"^## Question \d+ · ([\w-]+)$",text,re.M)
    original={qid.replace("-","_"):qid for qid in ids}
    if len(original)!=len(ids):raise ValueError("Duplicate or colliding oracle question headings")
    normalized=re.sub(r"^(## Question \d+ · )([\w-]+)$",lambda m:m[1]+m[2].replace("-","_"),text,flags=re.M)
    result=worksheet(normalized,phase)
    for row in result.values():row["question_id"]=original[row["question_id"]]
    return result


def context_view(response):
    trace=response["evidence_trace"]
    return [{"label":f"E{i}",**{k:trace["passages"][pid][k] for k in ("doc_id","start","end","text","page")}}
            for i,pid in enumerate(trace["stages"]["final_context"],1)]


def core_verdict(annotation):
    """A source-correctness signature; excludes reasons and context-dependent labels."""
    return {"facts":{k:v["label"] for k,v in annotation["facts"].items()},
            "qualifications":{k:v["label"] for k,v in annotation["qualifications"].items()},
            "answer_behavior":annotation["answer_behavior"],"negative_scope":annotation["negative_scope"],
            "claim_inventory_complete":annotation["claim_inventory_complete"],
            "claims":[(c["answer_quote"],c["correctness"]) for c in annotation["claims"]]}


def oracle_binding(gold,row):
    return sha(canonical({"role":"gold_context_oracle_diagnostic","inventory_hash":gold.manifest["inventory_hash"],
                          "scoring_units_hash":gold.units_hash,"raw_control_record":row}))


def empty_label(gold,q,identity,context=False):
    unit=lambda:{"label":"pending","reason":"",**({"evidence_labels":[]} if context else {})}
    result={"binding":identity,"status":"pending","origin":"human",
            "facts":{a["fact_id"]:unit() for a in gold.atoms(q)},
            "qualifications":{k:unit() for k in qualifications(q)}}
    if not context:result.update(answer_behavior="pending",negative_scope="not_applicable",
                                claim_inventory_complete=False,claims=[],unassigned_citations=[])
    return result


def record_packet(gold,row):
    response=row["response"];generation=response["generation"];q=gold.questions[row["request"]["question_id"]]
    if (not q["answerable"] or row["request"]["control"]!="gold_context" or not row["request"]["generate"]
            or response["question"]!=q["question"] or response["question_id"]!=q["question_id"]
            or response["corpus_hash"]!=gold.manifest["corpus_hash"] or response["oracle_status"]!="ready"
            or generation["parse_error"] or not isinstance(generation["parsed"],dict)):
        raise ValueError("Oracle generation does not match an answerable frozen question")
    evidence=[{"label":f"E{i}",**response["evidence_trace"]["passages"][pid]}
              for i,pid in enumerate(response["evidence_trace"]["stages"]["final_context"],1)]
    for e in evidence:gold.span(e,require_text=True)
    tokens=sum(len(TOKEN.findall(e["text"])) for e in evidence)
    if len(evidence)>8 or tokens>3000 or tokens!=response["evidence_token_estimate"]:
        raise ValueError("Oracle evidence budget differs from the locked rule")
    exact=evidence_score(q,evidence)
    if exact!=row["metrics"]["exact_evidence"] or exact["all_evidence"]!=1:
        raise ValueError("Oracle no longer covers its complete annotated set")
    identity=oracle_binding(gold,row)
    return {"oracle_id":"O"+identity[:16],"binding":identity,"question_id":q["question_id"],"split":q["split"],
            "question":q["question"],"answerable":True,"atomic_facts":gold.atoms(q),"qualifications":qualifications(q),
            "source_reference_sets":[{"set_id":group["set_id"],"spans":[{**s,"text":gold.span(s)} for s in group["spans"]]}
                                     for group in q["complete_evidence_sets"]],
            "supplied_evidence":evidence,"answer":generation["parsed"]["answer"],
            "emitted_citations":emitted_citations({"answer":generation["parsed"]["answer"],
                                                  "raw_citations":generation["parsed"].get("citations",[])}),
            "raw_control_record_sha256":sha(canonical(row)),"oracle_set_id":response["oracle_set_id"],
            "exact_annotated_context_complete":True,"parse_error":generation["parse_error"],
            "completion_reason":generation["ollama_timings"]["done_reason"]}


def reuse(gold,row,packet,main):
    q=gold.questions[packet["question_id"]]
    candidates=[]
    for source in sorted((r for r in main["records"] if r["question_id"]==q["question_id"]),key=lambda r:r["run"]["system"]):
        run=source["run"];gen=row["response"]["generation"]
        if run["answer"]!=packet["answer"]:continue
        if any(run[k]!=gen[k] for k in ("model_digest","generator_options","generation_settings")):
            continue
        folder,sid,answer,context=source_labels(gold,source)
        candidates.append((source,folder,sid,answer,context))
    answer=empty_label(gold,q,packet["binding"]);context=empty_label(gold,q,packet["binding"],context=True)
    if not candidates:return "new_prose",answer,context,None
    if len({sha(canonical(core_verdict(c[3]))) for c in candidates})!=1:
        return "matching_prose_source_disagreement",answer,context,{"reason":"Existing main source verdicts differ; do not select a favorable donor."}
    source,folder,sid,old_answer,old_context=candidates[0]
    exact_context=(context_view(source["run"])==context_view(row["response"]) and
                   emitted_citations(source["run"])==packet["emitted_citations"])
    proof={"source_labels_folder":folder.relative_to(ROOT).as_posix(),"source_sample_id":sid,
           "source_binding":old_answer["binding"],"source_answer_sha256":sha(canonical(old_answer)),
           "source_context_sha256":sha(canonical(old_context)),"target_binding":packet["binding"],
           "candidate_verdicts_agree":True,"selection":"alphabetical source-system order, never score-based",
           "identical_answer_prose":True,"identical_labelled_source_intervals":exact_context,
           "prompt_hash_equal":source["run"]["prompt_sha256"]==row["response"]["generation"]["prompt_sha256"],
           "opaque_span_ids_may_differ":True,"model_claims_array_not_scored":True}
    answer=copy.deepcopy(old_answer);answer["binding"]=packet["binding"]
    if exact_context:
        # Reuse judgments, not a claim that the generations/prompts are byte-identical.
        context=copy.deepcopy(old_context);context["binding"]=packet["binding"]
        answer["reuse_provenance"]={**proof,"method":"identical_prose_and_labelled_source_witnesses"}
        context["reuse_provenance"]=answer["reuse_provenance"]
        return "fully_reused",answer,context,proof
    answer["status"]="pending"
    for c in answer["claims"]:
        c["grounding"]="pending";c["evidence_labels"]=[]
        for group in c.get("citation_groups",[]):group["support"]="pending";group["reason"]=""
    answer["reuse_provenance"]={**proof,"method":"identical_prose_source_correctness_only",
                                "pending_fields":["claim grounding","citation association/support","context sufficiency"]}
    return "source_only_reused",answer,context,proof


def source_refs(claim,refs):
    result=[]
    for span in claim["source_spans"]:
        label=next((r for r,s in refs.items() if (s["doc_id"],s["start"],s["end"])==(span["doc_id"],span["start"],span["end"])),None)
        result.append(label or f"{span['doc_id']}@{span['start']}:{span['end']}")
    return ", ".join(result)


def partial_section(lines,alias,packet,label,refs):
    aliases={f"F{i}":a["fact_id"] for i,a in enumerate(packet["atomic_facts"],1)}
    rows=[[f,label["facts"][native]["label"],"APPROVED REUSE: same answer prose; source verdict is already adjudicated."] for f,native in aliases.items()]
    rows += [[q,x["label"],"APPROVED REUSE: same prose and frozen qualification."] for q,x in label["qualifications"].items()]
    rows += [["Answer behavior",label["answer_behavior"],"APPROVED REUSE: identical prose."],
             ["Claim inventory complete","yes","APPROVED REUSE: inventory is fixed; review only grounding/citation cells."]]
    lines.extend([f"### Response {alias}","",table(["Item","Label","Reason"],rows),""])
    claims=[[c["claim_id"],c["answer_quote"],c["text"],c["correctness"],source_refs(c,refs),"pending","",
             "Source correctness is inherited; give a reason for this oracle-context grounding judgment."] for c in label["claims"]]
    lines += [table(["Claim ID","Exact quote from answer","Claim in your words","Source correctness","Source references","Grounding","Grounding passages","Reason"],claims),""]
    citations=[[c["claim_id"],", ".join(g["labels"]),"pending",""] for c in label["claims"] for g in c.get("citation_groups",[])]
    lines += [table(["Claim ID or `unassigned`","Emitted citations","Citation support","Reason"],citations),""]


def batch(gold,packets,answers,contexts,number,title):
    folder=OUT/f"batch_{number:02d}"
    docs={key:[f"# Oracle Batch {number:02d} · {title} · {key}",""] for key in
          ("01_context_reading","01_context_worksheet","02_answer_reading","02_answer_worksheet")}
    mapping={}
    for n,p in enumerate(packets,1):
        alias=f"{n:02d}.1";oid=p["oracle_id"];q=gold.questions[p["question_id"]]
        mapping[alias]={"oracle_id":oid,"question_id":q["question_id"],"split":q["split"],"binding":p["binding"],"reuse":p["reuse"]}
        heading=f"## Question {n:02d} · {q['question_id']}"
        for key,lines in docs.items():lines += [heading,"",f"**Split: {q['split']}**", "",p["question"],""]
        cr=docs["01_context_reading"];targets(cr,p)
        cr += [f"### Context {alias}",""]
        supplied(cr,p,gold,folder)
        cw=docs["01_context_worksheet"]
        cw += [f"### Context {alias}","","| Unit | Label | Passages | Reason |","|---|---|---|---|"]
        cw += [f"| {unit} | pending |  |  |" for unit in [*(f"F{i}" for i in range(1,len(p['atomic_facts'])+1)),*p["qualifications"]]]
        cw += [""]
        ar=docs["02_answer_reading"];targets(ar,p);refs=references(ar,p,gold,folder)
        ar += [f"### Response {alias}","","**Saved oracle answer**",""];quote(ar,p["answer"])
        ar += ["**Emitted citations:** "+(", ".join(p["emitted_citations"]) or "none"),"",f"**Reuse status:** {p['reuse']}",""]
        if p["reuse"]=="source_only_reused":
            ar += ["Source correctness, facts, qualifications, behavior and material claim inventory are already approved for this identical prose. "
                   "The target context differs by a trailing newline: do not infer new grounding/citation labels from that fact.",""]
        supplied(ar,p,gold,folder)
        aw=docs["02_answer_worksheet"]
        if p["reuse"]=="source_only_reused":partial_section(aw,alias,p,answers[oid],refs)
        else:add_worksheet_section(aw,alias,[f"F{i}" for i in range(1,len(p["atomic_facts"])+1)],p["qualifications"],True,True)
    for key,lines in docs.items():write(folder/f"{key}.md","\n".join(lines))
    if len(parse_worksheet("\n".join(docs["01_context_worksheet"]),"contexts"))!=len(packets):raise ValueError("Context handoff membership differs")
    if len(parse_worksheet("\n".join(docs["02_answer_worksheet"]),"answers"))!=len(packets):raise ValueError("Answer handoff membership differs")
    write_json(OUT/"_private"/f"batch_{number:02d}_manifest.json",mapping,protect=True)
    return {"batch":f"batch_{number:02d}","title":title,"questions":len(packets),
            "new_prose":sum(p["reuse"]!="source_only_reused" for p in packets),
            "source_only_reused":sum(p["reuse"]=="source_only_reused" for p in packets)}


def run():
    preserved=sealed_inputs()
    if (OUT/"preparation_validation.json").exists():
        prior=load(OUT/"preparation_validation.json")
        if prior["input_files_sha256"]!=preserved:raise ValueError("Preserve prior oracle version; inputs changed")
        for name,digest in prior["output_files_sha256"].items():
            if sha((OUT/name).read_bytes())!=digest:raise ValueError("Refusing to overwrite edited oracle review materials")
        print("Verified existing oracle handoff; no files changed")
        return
    gold,main,export,lock=main_inputs();research,controls=research_inputs(export,lock)
    oracle=[r for r in controls["records"] if r["response"].get("generation")]
    if len(oracle)!=96:raise ValueError("Oracle generation count differs")
    packets=[];answers={};contexts={};audits=[]
    for row in oracle:
        p=record_packet(gold,row);gen=row["response"]["generation"]
        if any(gen[k]!=lock["configuration"][k] for k in ("model_digest","generator_options")) or gen["generation_settings"]!=lock["generation_settings"]:
            raise ValueError("Oracle model/options differ from the locked generator")
        kind,a,c,proof=reuse(gold,row,p,main);p["reuse"]=kind;oid=p["oracle_id"]
        answers[oid]=a;contexts[oid]=c;packets.append(p)
        audits.append({"oracle_id":oid,"question_id":p["question_id"],"split":p["split"],"reuse":kind,"proof":proof})
    counts=Counter(p["reuse"] for p in packets)
    if counts!={"new_prose":91,"source_only_reused":4,"fully_reused":1}:raise ValueError("Oracle reuse inventory changed; inspect before publishing handoff")
    write_json(OUT/"_private/answer_labels.json",answers,protect=True)
    write_json(OUT/"_private/context_labels.json",contexts,protect=True)
    write_json(OUT/"_private/packets.json",packets,protect=True)
    write_json(OUT/"reuse_audit.json",audits,protect=True)
    pending=sorted([p for p in packets if p["reuse"]!="fully_reused"],key=lambda p:(("pilot","development","final_test").index(p["split"]),p["question_id"]))
    exploratory=[p for p in pending if p["split"]!="final_test"]
    final=[p for p in pending if p["split"]=="final_test"]
    batches=[batch(gold,exploratory,answers,contexts,1,"pilot/development"),
             batch(gold,final[:32],answers,contexts,2,"final-test diagnostic, first part"),
             batch(gold,final[32:],answers,contexts,3,"final-test diagnostic, second part")]
    instructions=["# Oracle review — label only new judgments","",
                  "Review each batch's `01_context_reading.md` and fill `01_context_worksheet.md` before opening answer prose. "
                  "Context facts use supported/unsupported; qualifications use supported/unsupported/not_required. "
                  "Give E labels and reasons for support; use not_required only for a purely prohibitive/inapplicable guard.","",
                  "Then read `02_answer_reading.md` and fill `02_answer_worksheet.md`. Facts use correct/missing/contradicted; "
                  "qualifications satisfied/violated; behavior answered/abstained/mixed. Inventory every material prose claim with an exact quote, "
                  "source correctness correct/incorrect/not_established, frozen R or doc@start:end source references, grounding supported/unsupported "
                  "with E labels, and emitted-citation association/support. Mark the inventory yes only after all material claims are included. "
                  "Remove an empty placeholder when a pure uncertainty statement has no factual claims. Every emitted E ID needs a supported or unsupported disposition.","",
                  "Four Batch 01 responses have APPROVED REUSE source fields. Keep their facts, qualifications, behavior, quotes, claim inventory and source correctness; "
                  "review only the pending context, claim-grounding and citation cells. If a source verdict appears wrong, flag it rather than editing the frozen main labels.","",
                  "The oracle uses approved evidence, but exact annotated coverage is not automatic semantic sufficiency or answer correctness. "
                  "For pilot_kosovo_012, the frozen operative-clause anchor does not itself state the hearing guarantee; "
                  "the previously recorded source-coverage limitation remains visible. Do not edit gold to repair this diagnostic.","",
                  "There are no oracle negative answers or pooled-relevance/ranking judgments to add. The 24 negative gold-context requests were N/A. "
                  "Do not reuse the model's separate claims array as the material-prose inventory, infer accuracy from citation presence, or regenerate any output. "
                  "No reviewer identity or date fields are needed.","",
                  "Return the completed context/answer worksheets for source-based reconciliation. Original Oracle controls have a different schema from A–D; "
                  "these packets remain in a separate diagnostic namespace and must not be imported into main A–D bundles. "
                  "No aggregate oracle semantic result is published while the new judgments remain pending.",""]
    write(OUT/"instructions.md","\n".join(instructions))
    lines=["# Only the remaining oracle judgments","",
           "All 240 prescribed repeat answers, 162 contexts and 852 relevance grade slots are now covered by "
           "[verified, separately bound reuse](../repeat_label_reuse_v1/README.md). No repeat review remains.","",
           "Of 96 saved oracle answers, FT-B3-14 has identical prose and the same ordered E-label/source intervals/text as an approved main answer; "
           "its answer/context judgments are reused with explicit provenance. Its opaque span IDs and prompt hash differ, so this is judgment reuse, not a claim of identical generation.","",
           "Four further answers have identical prose but different context intervals: pilot_comparative_001, pilot_comparative_002, "
           "dev_comparative_001 and dev_comparative_002. Each oracle span omits one trailing newline present in the main span. "
           "Only source-independent judgments transfer; context grounding/citations remain pending without silently normalizing this difference.","",
           "**New work: 91 full answer reviews plus four grounding/citation-only completions; 95 corresponding context-support reviews.** "
           "No new pooled-relevance labels, negative-question decisions, main-120 labels or generations are needed.","",
           "Start with [instructions.md](instructions.md), then open the context reading and worksheet for Batch 01. "
           "The pilot/development/final identities remain explicit, and oracle results will remain separate diagnostics.","",
           "| Batch | Population | Contexts | Full new prose reviews | Grounding/citation-only | Files |","|---|---|---:|---:|---:|---|"]
    for b in batches:
        name=b["batch"]
        lines.append(f"| {name} | {b['title']} | {b['questions']} | {b['new_prose']} | {b['source_only_reused']} | "
                     f"[Contexts]({name}/01_context_reading.md), [context worksheet]({name}/01_context_worksheet.md), "
                     f"[answers]({name}/02_answer_reading.md), [answer worksheet]({name}/02_answer_worksheet.md) |")
    lines += ["","[Reuse audit](reuse_audit.json) and [preparation validation](preparation_validation.json) record exact identities. "
              "Pending cells are not zero scores. Original 120-question main results and all raw responses remain unchanged.","",
              "Next-step prompt:","","> Review Oracle Batch 01 using only its new pending cells. Preserve approved reused source judgments, "
              "flag any genuinely unresolved interpretations, and keep all main results unchanged.",""]
    write(OUT/"README.md","\n".join(lines))
    check_protected(preserved)
    validation={"schema":"oracle_review_preparation_v1","status":"pending_new_oracle_judgments","oracle_answers":96,
                "reuse_counts":dict(counts),"new_context_reviews":95,"new_prose_reviews":91,"grounding_citation_only":4,
                "oracle_negatives_generated":0,"new_relevance_grades":0,"oracle_semantic_aggregate_published":False,
                "batches":batches,"main_results_changed":False,"new_generations":0,
                "input_files_sha256":preserved,"output_files_sha256":{
                    p.relative_to(OUT).as_posix():sha(p.read_bytes()) for p in OUT.rglob("*") if p.is_file()}}
    write_json(OUT/"preparation_validation.json",validation,protect=True)
    print("Prepared 91 full oracle reviews, four grounding/citation-only completions and 95 contexts; one exact source-witness case reused")


if __name__=="__main__":run()
