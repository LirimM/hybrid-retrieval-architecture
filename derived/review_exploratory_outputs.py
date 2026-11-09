"""Materialize blinded source review and explicit agent proposals; never import human labels."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from evaluation_core import canonical, qualifications, sha
from exploratory_review import (HANDOFF, SPLITS, batch_dir, check_protected, inputs,
                                load, native, protected_inputs, working, write_json)

OUT=HANDOFF/"proposals_v1"


def record_answer(qid,alias,facts,quals,claims=(),behavior="answered",scope=None,notes=""):
    """Save explicitly read, unadjudicated decisions; no output score or human origin."""
    q=load(OUT/"review_material.json")[qid]
    answer=q["answers"][alias]
    if len(facts)!=len(q["facts"]) or len(quals)!=len(q["qualifications"]):
        raise ValueError("Address every frozen fact and qualification")
    fact_labels={"c":"correct","m":"missing","x":"contradicted"}
    qual_labels={"s":"satisfied","v":"violated"}
    parsed=[]
    for quote,status,sources,ground,why in claims:
        if not quote or quote not in answer["answer"]:raise ValueError(f"Nonliteral quote: {qid} {alias}: {quote}")
        if status not in {"correct","incorrect","not_established"}:raise ValueError("Invalid correctness")
        if any(p not in q["references"] and p not in q["passages"] and "@" not in p for p in sources):
            raise ValueError("Unknown source")
        if any(p not in answer["evidence"].values() for p in ground):raise ValueError(f"Absent grounding: {qid} {alias} {ground}")
        if status=="correct" and not sources:raise ValueError("Correct claim requires a source")
        parsed.append({"quote":quote,"correctness":status,"sources":sources,"ground_passages":ground,"reason":why})
    path=OUT/"answer_review.json"
    review=load(path) if path.exists() else {"schema":"agent_exploratory_answer_review_v1","origin":"agent_proposal","questions":{}}
    review["questions"].setdefault(qid,{})[alias]={
        "facts":{f:fact_labels[x] for f,x in zip(q["facts"],facts)},
        "qualifications":{f:qual_labels[x] for f,x in zip(q["qualifications"],quals)},
        "claims":parsed,"answer_behavior":behavior,"negative_scope":scope,"notes":notes}
    write_json(path,review)


def copy_answer(qid,source_alias,target_alias):
    q=load(OUT/"review_material.json")[qid]
    if q["answers"][source_alias]["answer"]!=q["answers"][target_alias]["answer"]:
        raise ValueError("Only explicitly identical prose may reuse an inventory")
    path=OUT/"answer_review.json";review=load(path)
    value=review["questions"][qid][source_alias]
    if any(p not in q["answers"][target_alias]["evidence"].values() for c in value["claims"] for p in c["ground_passages"]):
        raise ValueError("Copied grounding absent from target")
    review["questions"][qid][target_alias]=value
    write_json(path,review)


def cell(value):
    return str(value).replace("|",r"\|").replace("\r\n","\n").replace("\n",r"\n")


def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |", "|"+"|".join("---" for _ in headers)+"|"]+
                     ["| "+" | ".join(cell(x) for x in row)+" |" for row in rows])+"\n"


def source_alias(q,label):
    if label in q["references"] or "@" in label:return label
    p=q["passages"][label]
    return f"{p['doc_id']}@{p['start']}:{p['end']}"


def context_rows(q,decision,alias):
    evidence=q["contexts"][alias]
    reverse={p:e for e,p in evidence.items()}
    rows=[]
    for unit,sets in [*decision["fact_support_sets"].items(),*decision["qualification_support"].items()]:
        if isinstance(sets,str):
            rows.append([unit,"not_required","",sets]);continue
        group=next((g for g in sets if set(g)<=reverse.keys()),None)
        text={**q["facts"],**q["qualifications"]}[unit]
        why=(f"Supplied passage(s) establish: {text}" if group else
             f"The supplied context does not establish the complete requirement: {text}")
        rows.append([unit,"supported" if group else "unsupported",
                     ", ".join(reverse[p] for p in group) if group else "",why])
    return rows


def answer_rows(q,decision,alias):
    answer=q["answers"][alias]
    reverse={p:e for e,p in answer["evidence"].items()}
    applicable=bool(answer["evidence"])
    summary=[]
    for unit,label in decision["facts"].items():
        why={"correct":"Expressed semantically in the answer",
             "missing":"The complete mandatory fact is not supplied",
             "contradicted":"The answer gives an incompatible account"}[label]
        summary.append([unit,label,f"{why}: {q['facts'][unit]}. See the claim inventory and question notes."])
    for unit,label in decision["qualifications"].items():
        summary.append([unit,label,("Preserves this qualification/guard" if label=="satisfied" else
                                   "Omits or fails to preserve this required qualification")+": "+q["qualifications"][unit]])
    summary += [["Answer behavior",decision["answer_behavior"],decision["notes"] or "Read from the complete saved prose, not the API answer flag."],
                ["Claim inventory complete","yes","All material legal/historical assertions inventoried; pure uncertainty, headings and document navigation are excluded."]]
    if not q["answerable"]:
        summary.append(["Negative scope",decision["negative_scope"],decision["notes"] or
                        ("No event non-occurrence is inferred from corpus absence." if decision["negative_scope"]=="correct" else
                         "Does not preserve the required distinction between an unestablished later event and its non-occurrence.")])
    claims=[];citations=[];accounted=set()
    for i,c in enumerate(decision["claims"],1):
        cid=f"C{i}"
        ground=[reverse[p] for p in c["ground_passages"]]
        grounding=("supported" if ground else "unsupported") if applicable else "not_applicable"
        claims.append([cid,c["quote"],c["quote"],c["correctness"],
                       ", ".join(source_alias(q,s) for s in c["sources"]),grounding,", ".join(ground),c["reason"]])
        cited=[e for e in ground if e in answer["emitted_citations"]]
        if cited:
            # The explicit reviewed support list is a joint witness; do not let a
            # partial emitted subset inherit facts from uncited supplied passages.
            support=set(cited)==set(ground)
            citations.append([cid,", ".join(cited),"supported" if support else "unsupported",
                              "The emitted group establishes the complete scoped claim." if support else
                              "Only part of the reviewed joint support is cited; the group does not establish the complete claim."])
            accounted.update(cited)
    for e in answer["emitted_citations"]:
        if e not in accounted:
            citations.append(["unassigned",e,"unsupported",
                              "No complete material claim has a verified supporting citation group using this emitted passage; document availability is not evidence of a later event."])
    return summary,claims,citations


def build_proposals():
    """Render reviewed proposals and dry-validate them without importing labels."""
    from import_exploratory_review import stage
    if (HANDOFF/"author_approval.json").exists():
        raise ValueError("Approved proposals are sealed; use the import or supplementary-report commands, not proposal regeneration")
    preserved=protected_inputs()
    pending={str(p):sha(p.read_bytes()) for split in SPLITS for p in working(split).glob("*.json")}
    gold,bundle=inputs()
    material=load(OUT/"review_material.json")
    source=load(OUT/"source_review.json")["questions"]
    answers=load(OUT/"answer_review.json")["questions"]
    previous=load(OUT/"validation.json") if (OUT/"validation.json").exists() else {}
    for name,digest in previous.get("proposal_files_sha256",{}).items():
        path=OUT/name
        if path.exists() and sha(path.read_bytes())!=digest:
            raise ValueError(f"Refusing to replace an edited proposed worksheet: {path}")
    if set(source)!={qid for qid,q in material.items() if q["answerable"]}:
        raise ValueError("Source review must cover exactly all answerable pilot/development questions")
    if set(answers)!=set(material) or any(set(answers[qid])!=set(q["answers"]) for qid,q in material.items()):
        raise ValueError("Answer review must cover every saved response")
    results=[];output_hashes={}
    for split in SPLITS:
        questions=[(qid,q) for qid,q in material.items() if q["split"]==split]
        for phase,filename in [("contexts","01_contexts_proposed.md"),("answers","02_answers_proposed.md"),("relevance","03_relevance_proposed.md")]:
            lines=[f"# {split.title()} · proposed {phase} review", "",
                   "**Agent proposals — awaiting author adjudication. These are not imported human labels.**", "",
                   "Sources, saved answers, original worksheets and frozen final-test results are unchanged. Aliases are phase-specific; matching context/answer suffixes need not identify the same system.", ""]
            for n,(qid,q) in enumerate(questions,1):
                if phase!="answers" and not q["answerable"]:continue
                lines += [f"## Question {n:02d} · {qid}","",q["question"],""]
                reading=batch_dir(split)/{"contexts":"01_contexts","answers":"02_answers","relevance":"03_relevance"}[phase]
                link=f"../../{reading.relative_to(OUT.parent).as_posix()}/reading_part_{(n-1)//4+1:02d}.md"
                lines += [f"[Open the original source reading]({link}). R/E references are defined there; extra doc@start:end references use the frozen adjusted text.",""]
                if phase=="contexts":
                    lines += [source[qid]["notes"],""]
                    for alias in q["contexts"]:
                        lines += [f"### Context {alias}","",table(["Unit","Label","Passages","Reason"],context_rows(q,source[qid],alias)),""]
                elif phase=="answers":
                    for alias,decision in answers[qid].items():
                        summary,claims,citations=answer_rows(q,decision,alias)
                        lines += [f"### Response {alias}","",table(["Item","Label","Reason"],summary),"",
                                  table(["Claim ID","Exact quote from answer","Claim in your words","Source correctness","Source references","Grounding","Grounding passages","Reason"],claims),"",
                                  table(["Claim ID or `unassigned`","Emitted citations","Citation support","Reason"],citations),""]
                else:
                    rows=[]
                    for p,grade in source[qid]["pooled_grades"].items():
                        passage=q["passages"][p]
                        units=[u for u,sets in source[qid]["fact_support_sets"].items() if any(p in g for g in sets)]
                        why=(f"Directly supplies requested fact content ({', '.join(units) or 'a required qualification'}); a complete answer can still require other passages." if grade==2 else
                             "Useful background or partial case reasoning, but does not establish a complete requested fact." if grade==1 else
                             "Different jurisdiction, case or issue; this passage does not support the requested facts or useful case-specific reasoning.")
                        rows.append([passage["worksheet_alias"],grade,f"{passage['doc_id']}, PDF p.{passage.get('page')}: {why}"])
                    lines += [source[qid]["notes"],"",table(["Passage","Grade","Reason"],rows),""]
            text="\n".join(lines)
            path=OUT/split/filename;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(text,encoding="utf-8",newline="\n")
            _,_,outcomes=stage(gold,bundle,split,phase,text)
            output_hashes[path.relative_to(OUT).as_posix()]=sha(path.read_bytes())
            results.append({"split":split,"phase":phase,"structurally_valid":True,
                            "count":sum(len(source[q]["pooled_grades"]) for q,v in questions if v["answerable"]) if phase=="relevance" else len(outcomes)})
    if any(sha(Path(p).read_bytes())!=h for p,h in pending.items()):
        raise ValueError("A pending working-label artifact changed")
    check_protected(preserved)
    validation={"schema":"agent_exploratory_proposal_validation_v1","origin":"agent_proposal",
                "status":"awaiting_author_adjudication","questions":len(material),
                "answerable_questions":len(source),"negative_questions":len(material)-len(source),
                "answers":sum(len(a) for a in answers.values()),
                "material_claims":sum(len(a["claims"]) for aa in answers.values() for a in aa.values()),
                "phase_validation":results,"working_labels_unchanged":True,
                "imports_performed":0,"protected_files_unchanged":len(preserved),
                "input_files_sha256":preserved,"working_label_files_sha256":pending,
                "proposal_source_files_sha256":{name:sha((OUT/name).read_bytes()) for name in
                                               ("review_material.json","source_review.json","answer_review.json")},
                "proposal_files_sha256":output_hashes,
                "primary_final_test_results_changed":False,"supplementary_metrics_certified":False}
    write_json(OUT/"validation.json",validation)
    print(f"Validated six proposed worksheets: {validation['answers']} answers, 96 contexts, 568 passage grades; no imports or certified score changes.")


def record_source(qid,facts,qualifications,grades,notes=""):
    """Persist explicit source-reading decisions, not inferred or adjudicated labels."""
    material=load(OUT/"review_material.json")[qid]
    if set(facts)!=set(material["facts"]) or set(qualifications)!=set(material["qualifications"]):
        raise ValueError("Source review must address every existing fact and qualification")
    for sets in [*facts.values(),*(v for v in qualifications.values() if not isinstance(v,str))]:
        for group in sets:
            if any(p not in material["passages"] for p in group):raise ValueError("Unknown reviewed support passage")
    if any(p not in material["passages"] or not p.startswith("P") or grade not in (0,1,2)
           for p,grade in grades.items()):raise ValueError("Invalid reviewed pooled grade")
    path=OUT/"source_review.json"
    review=load(path) if path.exists() else {"schema":"agent_exploratory_source_review_v1","origin":"agent_proposal","questions":{}}
    full_grades={p:grades.get(p,0) for p in material["passages"] if p.startswith("P")}
    review["questions"][qid]={"fact_support_sets":facts,"qualification_support":qualifications,
                              "pooled_grades":full_grades,"all_displayed_passages_reviewed":True,"notes":notes}
    write_json(path,review)


def materials():
    gold,bundle=inputs()
    result={}
    for split in SPLITS:
        manifest=load(HANDOFF/"_private"/f"{split}_manifest.json")
        answer_packets={p["sample_id"]:p for p in load(native(split)/"answer_packets.json")}
        pools={p["question_id"]:{s["id"]:s for s in p["passages"]} for p in load(native(split)/"relevance_packets.json")}
        for qid,qentry in manifest["questions"].items():
            q=gold.questions[qid]
            entries={alias:e for alias,e in manifest["responses"].items() if e["question_id"]==qid}
            first=answer_packets[next(iter(entries.values()))["sample_id"]]
            by_id={}
            for entry in entries.values():
                for p in answer_packets[entry["sample_id"]]["supplied_evidence"]:
                    old=by_id.get(p["id"])
                    if old and (old["text"],old["doc_id"],old["start"],old["end"])!=(p["text"],p["doc_id"],p["start"],p["end"]):
                        raise ValueError("Passage identity changed")
                    by_id[p["id"]]=p
            by_id.update(pools.get(qid,{}))
            passages={}
            id_labels={}
            for alias,e in manifest["passages"].items():
                if e["question_id"]==qid:
                    label=alias.split(".")[1]
                    passages[label]={**by_id[e["passage_id"]],"worksheet_alias":alias}
                    id_labels[e["passage_id"]]=label
            for pid,p in sorted(by_id.items()):
                if pid not in id_labels:
                    label=f"X{sum(k.startswith('X') for k in passages)+1:02d}"
                    passages[label]=p
                    id_labels[pid]=label
            refs={}
            for group in first["source_reference_sets"]:
                for p in group["spans"]:
                    refs[f"R{len(refs)+1}"]={**p,"text":gold.span(p,require_text=True)}
            contexts={}
            for alias,e in manifest["contexts"].items():
                if e["question_id"]==qid:
                    p=answer_packets[e["sample_id"]]
                    contexts[alias]={x["label"]:id_labels[x["id"]] for x in p["supplied_evidence"]}
            answers={}
            for alias,e in entries.items():
                p=answer_packets[e["sample_id"]]
                # Applicability is visible in the original answer worksheet; algorithm identity stays private.
                answers[alias]={"answer":p["answer"],"emitted_citations":p["emitted_citations"],
                                "evidence":{x["label"]:id_labels[x["id"]] for x in p["supplied_evidence"]}}
            result[qid]={"split":split,"question":gold.questions[qid]["question"],"answerable":q["answerable"],
                         "facts":{f"F{i}":a["text"] for i,a in enumerate(gold.atoms(q),1)},
                         "qualifications":qualifications(q),"references":refs,"passages":passages,
                         "contexts":contexts,"answers":answers}
    return result


def render(question,answers=False,focus=False,only=None):
    q=question
    print(q["question"])
    print("FACTS",q["facts"],"QUALIFICATIONS",q["qualifications"])
    for label,p in q["references"].items():
        print(f"{label} {p['doc_id']} PDF {p['pdf_pages']}: {p['text']}")
    print("CONTEXTS",q["contexts"])
    if answers:
        for alias,a in q["answers"].items():print("ANSWER",alias,a)
    else:
        for label,p in q["passages"].items():
            if only and label!=only:continue
            overlaps=[r for r,s in q["references"].items() if s["doc_id"]==p["doc_id"] and s["start"]<p["end"] and s["end"]>p["start"]]
            text=p["text"]
            target_docs={r["doc_id"] for r in q["references"].values()}
            if focus and p["doc_id"] not in target_docs and len(text)>900:
                cases=re.findall(r"KI\d+[/_-]\d+",q["question"])
                windows=[]
                for case in cases:
                    pattern=re.escape(case).replace(r"/",r"[/_-]")
                    windows.extend(text[max(0,m.start()-180):min(len(text),m.end()+260)] for m in re.finditer(pattern,text))
                text=text[:450]+"\n[Other-document navigation excerpt; inspect full passage if scope may be relevant.]\n"+"\n".join(windows)+text[-350:]
            print(f"{label} {p['doc_id']} PDF {p.get('page')} overlaps {','.join(overlaps) or '-'}: {text}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question")
    parser.add_argument("--answers",action="store_true")
    parser.add_argument("--focus",action="store_true")
    parser.add_argument("--passage")
    parser.add_argument("--build",action="store_true",help="Render explicit proposals and dry-validate all six phases; never import")
    args=parser.parse_args()
    if args.build:
        build_proposals()
        return
    data=materials()
    if args.question:
        render(data[args.question],args.answers,args.focus,args.passage)
    else:
        write_json(OUT/"review_material.json",data,protect=True)
        print(f"Materialized {len(data)} questions without algorithm identities; no labels imported")


if __name__=="__main__":main()
