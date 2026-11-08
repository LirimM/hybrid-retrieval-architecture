"""Validate exploratory worksheets; import only adjudicated judgments into separate working labels."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re

from evaluation_core import binding, canonical, semantic, sha
from exploratory_review import (HANDOFF, SPLITS, batch_dir, check_protected, inputs, load,
                                native, protected_inputs, readiness, subset, working, write_json)
from import_context_review_batch import replace_labels


def cells(line):
    return [v.strip().replace(r"\|","|") for v in re.split(r"(?<!\\)\|",line.strip().strip("|"))]


def worksheet(text,phase):
    """Parse aliases and rows, never guess a pending or missing judgment."""
    result={}
    qid=alias=kind=None
    for line in text.replace("\r\n","\n").splitlines():
        match=re.fullmatch(r"## Question \d+ · ([a-zA-Z0-9_]+)",line)
        section=re.fullmatch(r"### (Context|Response) (\d+\.\d+)",line)
        if match:
            qid=match[1];alias=kind=None
        elif section:
            if section[1]!={"contexts":"Context","answers":"Response"}.get(phase):
                raise ValueError("Worksheet section belongs to another review phase")
            alias=section[2]
            if alias in result or not qid:
                raise ValueError("Duplicate or unassigned response/context alias")
            result[alias]={"question_id":qid,"summary":{},"claims":[],"citations":[]}
        elif line.startswith("|"):
            row=cells(line)
            if phase=="relevance":
                if re.fullmatch(r"\d+\.P\d+",row[0]):
                    if len(row)!=3 or row[0] in result or not qid:
                        raise ValueError("Duplicate/unassigned relevance row or wrong column count")
                    result[row[0]]={"question_id":qid,"grade":row[1],"reason":row[2]}
            elif row[0] in {"Item","Unit"}:
                kind="summary"
            elif row[0]=="Claim ID":
                kind="claims"
            elif row[0]=="Claim ID or `unassigned`":
                kind="citations"
            elif row[0].startswith("---"):
                continue
            elif alias and kind:
                if kind=="summary":
                    expected=4 if phase=="contexts" else 3
                    if len(row)!=expected or row[0] in result[alias]["summary"]:
                        raise ValueError(f"Wrong column count or duplicate item for {alias}: {row[0]}")
                    result[alias]["summary"][row[0]]=row[1:]
                else:
                    expected=8 if kind=="claims" else 4
                    if len(row)!=expected:
                        raise ValueError(f"Wrong {kind} column count in {alias}; escape literal pipes as \\|")
                    # An untouched placeholder is deliberately unresolved, not an empty claim inventory.
                    result[alias][kind].append(row)
    return result


def refs(value):
    result=[x.strip() for x in value.split(",") if x.strip()]
    if len(result)!=len(set(result)):
        raise ValueError("Duplicate references in a judgment")
    return result


def reason(value):
    if not value.strip():
        raise ValueError("Every judgment needs a substantive reason")
    return value


def source_refs(gold,labels,reference,evidence):
    result=[]
    for label in refs(labels):
        if label in reference:
            result.append(reference[label])
        elif label in evidence:
            result.append({k:evidence[label][k] for k in ("doc_id","start","end")})
        else:
            # Extra source offsets are allowed only when explicitly resolved during source reconciliation.
            extra=re.fullmatch(r"([a-zA-Z0-9_]+)@(\d+):(\d+)",label)
            if not extra:
                raise ValueError(f"Unknown source reference {label}; resolve new PDF-page notes before import")
            result.append({"doc_id":extra[1],"start":int(extra[2]),"end":int(extra[3])})
        gold.span(result[-1])
    return list({(r['doc_id'],r['start'],r['end']):r for r in result}.values())


def context_annotation(entry,parsed):
    expected=set(entry["facts"])|set(entry["qualifications"])
    if set(parsed["summary"])!=expected:
        raise ValueError("Context worksheet has missing/extra fact or qualification rows")
    out={"binding":entry["binding"],"status":"complete","origin":"human","facts":{},"qualifications":{}}
    for alias,unit in [(a,u) for a,u in entry["facts"].items()]+[(q,q) for q in entry["qualifications"]]:
        label,passages,why=parsed["summary"][alias]
        target=out["facts"] if alias in entry["facts"] else out["qualifications"]
        target[unit]={"label":label,"reason":reason(why),"evidence_labels":refs(passages)}
    return out


def answer_annotation(gold,entry,parsed,record,manifest):
    q=gold.questions[entry["question_id"]]
    summary=parsed["summary"]
    expected=set(entry["facts"])|set(entry["qualifications"])|{"Answer behavior","Claim inventory complete"}
    if not q["answerable"]:expected.add("Negative scope")
    if set(summary)!=expected:
        raise ValueError("Answer worksheet has missing/extra summary rows")
    if summary["Claim inventory complete"][0]!="yes":
        raise ValueError("Claim inventory must be explicitly complete; pending is not an empty inventory")
    for _,why in summary.values():reason(why)
    out={"binding":entry["binding"],"status":"complete","origin":"human",
         "facts":{native_id:{"label":summary[alias][0],"reason":summary[alias][1]} for alias,native_id in entry["facts"].items()},
         "qualifications":{q:{"label":summary[q][0],"reason":summary[q][1]} for q in entry["qualifications"]},
         "answer_behavior":summary["Answer behavior"][0],"negative_scope":summary["Negative scope"][0] if not q["answerable"] else "not_applicable",
         "claim_inventory_complete":True,"claims":[],"unassigned_citations":[]}
    trace=record["run"]["evidence_trace"]
    evidence={f"E{i}":trace["passages"][pid] for i,pid in enumerate(trace["stages"]["final_context"],1)}
    reference=manifest["questions"][entry["question_id"]]["source_references"]
    ids=set()
    for row in parsed["claims"]:
        cid,quote,text,correctness,sources,grounding,ground_refs,why=row
        if not re.fullmatch(r"C[1-9]\d*",cid) or cid in ids:
            raise ValueError("Material claim IDs must be unique C1, C2, ...")
        ids.add(cid)
        out["claims"].append({"claim_id":cid,"answer_quote":quote.replace(r"\n","\n"),"text":text,
                              "correctness":correctness,"grounding":grounding,"reason":reason(why),
                              "source_spans":source_refs(gold,sources,reference,evidence),
                              "evidence_labels":refs(ground_refs),"citation_groups":[]})
    by_id={c["claim_id"]:c for c in out["claims"]}
    for cid,labels,support,why in parsed["citations"]:
        labels=refs(labels)
        if not labels:raise ValueError("Citation disposition needs emitted IDs, or remove the empty placeholder row")
        if cid=="unassigned":
            if support!="unsupported":raise ValueError("Unassigned citations are unsupported")
            out["unassigned_citations"].extend({"label":label,"reason":reason(why)} for label in labels)
        elif cid in by_id:
            by_id[cid]["citation_groups"].append({"labels":labels,"support":support,"reason":reason(why)})
        else:
            raise ValueError("Citation refers to an absent claim")
    return out


def stage(gold,bundle,split,phase,text):
    manifest=load(HANDOFF/"_private"/f"{split}_manifest.json")
    if (manifest["inventory_hash"]!=gold.manifest["inventory_hash"] or manifest["scoring_units_hash"]!=gold.units_hash
            or manifest["bundle_hash"]!=sha(canonical(subset(gold,bundle,split)))):
        raise ValueError("Worksheet manifest is bound to different frozen inputs")
    if any(sha((native(split)/name).read_bytes())!=value for name,value in manifest["packet_files_sha256"].items()):
        raise ValueError("Original review packets changed")
    parsed=worksheet(text,phase)
    key={"contexts":"contexts","answers":"responses","relevance":"passages"}[phase]
    entries=manifest[key]
    if set(parsed)!=set(entries):
        raise ValueError("Worksheet must contain exactly this split and phase's aliases")
    if any(parsed[a]["question_id"]!=e["question_id"] for a,e in entries.items()):
        raise ValueError("Question/alias association differs from the prepared worksheet")
    filename={"contexts":"context_labels.json","answers":"answer_labels.json","relevance":"relevance_labels.json"}[phase]
    labels=load(working(split)/filename)
    outcomes=[]
    if phase=="relevance":
        for alias,entry in entries.items():
            row=parsed[alias]
            if row["grade"] not in {"0","1","2"}:
                raise ValueError(f"Unresolved relevance grade at {alias}")
            judgment={"grade":int(row["grade"]),"reason":reason(row["reason"])}
            pool=labels[entry["question_id"]]
            if pool["pool_hash"]!=entry["pool_hash"] or pool["origin"]!="human":
                raise ValueError("Pool identity changed")
            current=pool["grades"][entry["passage_id"]]
            if current["grade"] is not None and current!=judgment:
                raise ValueError("Refusing to overwrite an existing relevance judgment")
            pool["grades"][entry["passage_id"]]=judgment
    else:
        records={"S"+binding(gold,r)[:16]:r for r in subset(gold,bundle,split)["records"]}
        for alias,entry in entries.items():
            record=records[entry["sample_id"]]
            current=labels[entry["sample_id"]]
            if current["binding"]!=entry["binding"]:
                raise ValueError("Working label binding changed")
            if phase=="contexts":
                annotation=context_annotation(entry,parsed[alias])
                outcome=semantic(gold,record,context=annotation)
            else:
                annotation=answer_annotation(gold,entry,parsed[alias],record,manifest)
                outcome=semantic(gold,record,review=annotation)
            if current["status"]!="pending" and current!=annotation:
                raise ValueError("Refusing to overwrite an existing adjudication")
            labels[entry["sample_id"]]=annotation
            outcomes.append(outcome)
    return filename,labels,outcomes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch",choices=SPLITS,required=True)
    parser.add_argument("--phase",choices=("contexts","answers","relevance"),required=True)
    parser.add_argument("--worksheet",type=Path,required=True)
    parser.add_argument("--apply",action="store_true",help="Write only the adjudicated worksheet; default is structural validation")
    args=parser.parse_args()
    preserved=protected_inputs()
    gold,bundle=inputs()
    worksheet_bytes=args.worksheet.read_bytes()
    text=worksheet_bytes.decode("utf-8-sig")
    path=working(args.batch)/{"contexts":"context_labels.json","answers":"answer_labels.json","relevance":"relevance_labels.json"}[args.phase]
    before=path.read_bytes()
    filename,labels,outcomes=stage(gold,bundle,args.batch,args.phase,text)
    # Whole-file compare protects against a concurrent import between validation and replacement.
    receipt={"schema":"exploratory_review_import_v1","split":args.batch,"phase":args.phase,
             "status":"complete","origin":"author_adjudicated","worksheet_sha256":sha(worksheet_bytes),
             "manifest_sha256":sha((HANDOFF/"_private"/f"{args.batch}_manifest.json").read_bytes()),
             "imported_labels_sha256":sha(canonical(labels)),"native_templates_unchanged":True}
    if args.apply:
        receipt_path=HANDOFF/"_private"/f"{args.batch}_{args.phase}_import_receipt.json"
        if receipt_path.exists() and load(receipt_path)!=receipt:
            raise ValueError("Existing import receipt differs; preserve the prior adjudication")
        if load(path)!=labels:replace_labels(path,before,labels)
        write_json(receipt_path,receipt,protect=True)
        write_json(HANDOFF/"readiness.json",readiness())
    check_protected(preserved)
    print(f"{'Imported adjudicated' if args.apply else 'Structurally validated'} {args.batch} {args.phase}; original templates/final-test artifacts unchanged.")


if __name__=="__main__":
    main()
