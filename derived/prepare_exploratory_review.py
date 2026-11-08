"""Prepare two larger source-linked review batches from saved pilot/development responses."""
from __future__ import annotations

import os
import zipfile

from evaluation_core import ROOT, binding, canonical, qualifications, sha
from exploratory_review import (BENCH, HANDOFF, SPLITS, batch_dir, check_protected, initialize_working,
                                inputs, load, native, protected_inputs, readiness, working, write_json)
from prepare_answer_review_batch import add_worksheet_section
from prepare_context_review_batch import protect_write


def write(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    protect_write(path,text.rstrip()+"\n")


def quote(lines,text):
    lines.extend("> "+line if line else ">" for line in text.split("\n"))
    lines.append("")


def pdf_link(gold,doc_id,pages,folder):
    relative=os.path.relpath(ROOT/gold.docs[doc_id]["path"],folder).replace("\\","/")
    page=pages[0] if pages else 1
    return f"[PDF p. {', '.join(map(str,pages)) or '?'}](<{relative}#page={page}>)"


def targets(lines,packet):
    lines.extend(["## Approved scoring targets",""])
    for i,fact in enumerate(packet["atomic_facts"],1):
        lines.append(f"- **F{i}:** {fact['text']}")
    lines.extend(f"- **{key}:** {text}" for key,text in packet["qualifications"].items())
    if not packet["answerable"]:
        lines.append(f"- **Precisely missing corpus fact:** {packet['precisely_missing_fact']}")
    lines.append("")


def references(lines,packet,gold,folder):
    lines.extend(["## Frozen reference excerpts", "", "R excerpts establish reference facts; they are not automatically supplied E evidence.", ""])
    refs={}
    for group in packet["source_reference_sets"]:
        for span in group["spans"]:
            label=f"R{len(refs)+1}"
            refs[label]={key:span[key] for key in ("doc_id","start","end")}
            lines.extend([f"### {label} · {span['doc_id']} · {pdf_link(gold,span['doc_id'],span['pdf_pages'],folder)}",""])
            quote(lines,gold.span(span,require_text=True))
    return refs


def supplied(lines,packet,gold,folder):
    for e in packet["supplied_evidence"]:
        gold.span(e,require_text=True)
        pages=[e["page"]] if e.get("page") else []
        lines.extend([f"#### {e['label']} · {e['doc_id']} · {pdf_link(gold,e['doc_id'],pages,folder)}",""])
        quote(lines,e["text"])
    if not packet["supplied_evidence"]:
        lines.extend(["No supplied passages.",""])


def build_batch(gold,bundle,split):
    part,mapping=initialize_working(gold,bundle,split)
    folder=batch_dir(split)
    folder.mkdir(parents=True,exist_ok=True)
    packets=load(native(split)/"answer_packets.json")
    contexts=load(native(split)/"context_packets.json")
    pools={p["question_id"]:p for p in load(native(split)/"relevance_packets.json")}
    records={"S"+binding(gold,r)[:16]:r for r in part["records"]}
    by_question={qid:[] for qid in sorted({r["question_id"] for r in part["records"]})}
    for packet in packets:
        qid=mapping["samples"][packet["sample_id"]]["question_id"]
        by_question[qid].append(packet)
    assert len(by_question)==20 and len(packets)==80 and len(contexts)==48 and len(pools)==16
    assert all(len(v)==4 for v in by_question.values())
    manifest={"schema":"exploratory_review_batch_v1","split":split,"run":"main",
              "batch_id":folder.name,"inventory_hash":gold.manifest["inventory_hash"],
              "scoring_units_hash":gold.units_hash,"bundle_hash":sha(canonical(part)),
              "packet_files_sha256":{n:sha((native(split)/n).read_bytes()) for n in
                                     ("answer_packets.json","context_packets.json","relevance_packets.json","mapping_private.json")},
              "questions":{},"contexts":{},"responses":{},"passages":{}}
    for qid,choices in by_question.items():
        q=gold.questions[qid]
        assert len({mapping['samples'][p['sample_id']]['system'] for p in choices})==4
        for packet in choices:
            r=records[packet["sample_id"]]
            assert packet["question"]==q["question"] and packet["answer"]==r["run"]["answer"]
            assert packet["atomic_facts"]==gold.atoms(q) and packet["qualifications"]==qualifications(q)
        manifest["questions"][qid]={"fact_aliases":{f"F{i}":f["fact_id"] for i,f in enumerate(gold.atoms(q),1)},
                                      "qualifications":list(qualifications(q))}
    phase_docs={phase:{} for phase in ("01_contexts","02_answers","03_relevance")}
    sheets={phase:[f"# {split.title()} · {phase.split('_',1)[1]} worksheet", "",
                   "Read [instructions.md](instructions.md), then the matching reading part. Edit labels/grades and reasons only; "
                   "add claim/citation rows where needed. Keep aliases and headings. Leave uncertainty pending.", ""] for phase in phase_docs}
    phase_questions={"01_contexts":[q for q in by_question if gold.questions[q]["answerable"]],
                     "02_answers":list(by_question),"03_relevance":sorted(pools)}
    for phase,qids in phase_questions.items():
        stagefolder=folder/phase
        for number,qid in enumerate(qids,1):
            packet=by_question[qid][0]
            partname=f"reading_part_{(number-1)//4+1:02d}.md"
            reading=phase_docs[phase].setdefault(partname,[f"# {split.title()} · {phase.split('_',1)[1]} · {partname}",""])
            reading.extend([f"## Question {number:02d} · {qid}","",packet["question"],""])
            sheets[phase].extend([f"## Question {number:02d} · {qid}","",
                                  f"Read [{partname}]({partname}) for this question.",""])
            targets(reading,packet)
            if phase=="01_contexts":
                reading.extend(["Use only the following supplied E passages to judge context support; no generated answers are shown.",""])
                choices=[p for p in contexts if mapping["samples"][p["sample_id"]]["question_id"]==qid]
                assert len(choices)==3
                choices.sort(key=lambda p:sha(f"exploratory-context:{split}:{p['sample_id']}".encode()))
                for position,p in enumerate(choices,1):
                    alias=f"{number:02d}.{position}"
                    sid=p["sample_id"]
                    manifest["contexts"][alias]={"sample_id":sid,"question_id":qid,"binding":mapping["samples"][sid]["binding"],
                                                   "facts":manifest["questions"][qid]["fact_aliases"],
                                                   "qualifications":list(p["qualifications"])}
                    reading.extend([f"### Context {alias}",""])
                    supplied(reading,p,gold,stagefolder)
                    sheets[phase].extend([f"### Context {alias}","","| Unit | Label | Passages | Reason |","|---|---|---|---|"])
                    sheets[phase].extend(f"| {unit} | pending |  |  |" for unit in
                                         [*manifest["questions"][qid]["fact_aliases"],*p["qualifications"]])
                    sheets[phase].append("")
            elif phase=="02_answers":
                refs=references(reading,packet,gold,stagefolder)
                manifest["questions"][qid]["source_references"]=refs
                choices=sorted(by_question[qid],key=lambda p:sha(f"exploratory-answer:{split}:{p['sample_id']}".encode()))
                for position,p in enumerate(choices,1):
                    alias=f"{number:02d}.{position}"
                    sid=p["sample_id"]
                    applicable=records[sid]["run"]["system"]!="A"
                    manifest["responses"][alias]={"sample_id":sid,"question_id":qid,"binding":mapping["samples"][sid]["binding"],
                                                    "facts":manifest["questions"][qid]["fact_aliases"],
                                                    "qualifications":list(p["qualifications"])}
                    reading.extend([f"### Response {alias}","","**Saved answer**",""])
                    quote(reading,p["answer"])
                    if applicable:
                        reading.extend(["**Emitted citations:** "+(", ".join(p["emitted_citations"]) or "none"),"","**Supplied E passages**",""])
                        supplied(reading,p,gold,stagefolder)
                    else:
                        reading.extend(["Grounding and citations are `not_applicable` for this response.",""])
                    add_worksheet_section(sheets[phase],alias,manifest["questions"][qid]["fact_aliases"],p["qualifications"],p["answerable"],applicable)
            else:
                references(reading,packet,gold,stagefolder)
                sheets[phase].extend(["| Passage | Grade | Reason |","|---|---|---|"])
                pool={p["id"]:p for p in pools[qid]["passages"]}
                assert sha(canonical(pool))==mapping["pool_hashes"][qid]
                ordered=sorted(pool,key=lambda pid:sha(f"exploratory-pool:{qid}:{pid}".encode()))
                for position,pid in enumerate(ordered,1):
                    p=pool[pid]
                    gold.span(p,require_text=True)
                    alias=f"{number:02d}.P{position:02d}"
                    manifest["passages"][alias]={"question_id":qid,"passage_id":pid,"pool_hash":mapping["pool_hashes"][qid],
                                                   **{k:p[k] for k in ("doc_id","start","end","text_sha256")}}
                    pages=[p["page"]] if p.get("page") else []
                    reading.extend([f"### Passage {alias}","",f"**{p['doc_id']} · {pdf_link(gold,p['doc_id'],pages,stagefolder)}**",""])
                    quote(reading,p["text"])
                    sheets[phase].append(f"| {alias} | pending |  |")
                sheets[phase].append("")
    for phase,parts in phase_docs.items():
        out=folder/phase
        for name,lines in parts.items():write(out/name,"\n".join(lines))
        write(out/"worksheet.md","\n".join(sheets[phase]))
        kind=phase.split('_',1)[1]
        labelhelp={
            "contexts":"Facts: `supported` or `unsupported`. Qualifications: `supported`, `unsupported` or `not_required`. "
                       "Give E labels for support and a reason for every row. Use `not_required` only for an inapplicable or purely prohibitive guard. "
                       "Judge whether these E passages supply the target, not whether an answer could be found elsewhere.",
            "answers":"Facts: `correct`, `missing` or `contradicted`. Qualifications: `satisfied` or `violated`. "
                      "Answer behavior: `answered`, `abstained` or `mixed`. Negative scope: `correct` or `incorrect`. "
                      "Claim inventory complete: `yes` only after all material prose is inventoried. Add C1, C2, etc., "
                      "with an exact contiguous answer quote, claim text, source correctness (`correct`, `incorrect`, `not_established`), "
                      "R/E source references, grounding (`supported`, `unsupported`, or the stated `not_applicable`), E grounding references and a reason. "
                      "Use a short exact quote; literal `\\n` can represent a newline. Escape a literal pipe as `\\|`. "
                      "Remove the placeholder C1 row if there are no factual claims and explain why. "
                      "For each emitted citation, associate it with a claim and judge `supported`/`unsupported`; "
                      "use `unassigned` and `unsupported` when there is no identifiable claim. An emitted ID absent from E cannot support a claim. "
                      "If no citations were emitted, remove the empty citation example row and leave that table empty. "
                      "A bare uncertainty statement is not a factual claim, but extra assertions accompanying abstention must be assessed. "
                      "A negative asks what this frozen corpus does not establish; do not infer that an event never happened. "
                      "If support is elsewhere in the frozen corpus, note the document ID and PDF page and leave the affected source judgment pending for reconciliation; "
                      "do not use outside sources to change frozen references.",
            "relevance":"Grade each P passage independently: `2` directly establishes at least one requested fact; "
                        "`1` useful partial evidence or background; `0` irrelevant. A 2 need not answer the entire question. "
                        "Do not combine passages to upgrade their individual grades. A shared case/article label alone is insufficient. "
                        "Write the supported fact, missing connection, or wrong case/country/topic in Reason. "
                        "Pools are the deduplicated union of saved B-D reranked top tens, not final contexts or exhaustive relevance. "
                        "System, rank, retrieval score and generated answers are not shown."}[kind]
        guide=[f"# {split.title()} · {kind} instructions","",labelhelp,"",
               "Read [../../review_guide.md](../../review_guide.md) for the common rubric and examples. "
               "Aliases are local to each phase. Context 01.1 and Response 01.1 need not be the same system or question. "
               "No reviewer name or date is requested. Preserve headings and aliases; return a completed copy of the worksheet. "
               "Uncertain items remain `pending` with a note; they are not scored as errors or irrelevant passages.","",
               "## Reading files",""]
        guide.extend(f"- [{name}]({name})" for name in parts)
        guide.extend(["","Edit [worksheet.md](worksheet.md). Return prompt:","",
                      f'"Double-check my completed {split} {kind} worksheet against the supplied passages and approved references. Flag proposed label changes before import."'])
        write(out/"instructions.md","\n".join(guide))
    write_json(HANDOFF/"_private"/f"{split}_manifest.json",manifest,protect=True)
    overview=[f"# Batch {'01' if split=='pilot' else '02'} · {split.title()} (20 questions)","",
              "| Stage | Review amount | Open | Edit |","|---|---:|---|---|",
              "| 1. Context support | 16 answerable questions, 48 contexts | [Instructions](01_contexts/instructions.md) | [Context worksheet](01_contexts/worksheet.md) |",
              "| 2. Answers and citations | All 20 questions, 80 saved responses | [Instructions](02_answers/instructions.md) | [Answer worksheet](02_answers/worksheet.md) |",
              f"| 3. Passage relevance | 16 pools, {len(manifest['passages'])} passages | [Instructions](03_relevance/instructions.md) | [Relevance worksheet](03_relevance/worksheet.md) |","",
              "Finish contexts before opening generated answers. Question order and aliases differ between stages; always match the displayed question ID. "
              "Use the [common guide](../review_guide.md). Return completed worksheet copies stage by stage, or together after all three stages. "
              "The private mapping and technical manifests require no editing and are excluded from the handoff ZIP."]
    write(folder/"README.md","\n".join(overview))
    return {"split":split,"batch":folder.name,"questions":20,"answerable":16,"negatives":4,
            "contexts":len(manifest["contexts"]),"responses":len(manifest["responses"]),
            "relevance_passages":len(manifest["passages"]),
            "context_label_rows":sum(len(x["facts"])+len(x["qualifications"]) for x in manifest["contexts"].values())}


def main():
    preserved=protected_inputs()
    gold,bundle=inputs()
    for doc in gold.docs.values():
        for path,expected in ((doc["path"],doc["sha256"]),(doc["canonical_text_path"],doc["canonical_text_sha256"])):
            if sha((ROOT/path).read_bytes())!=expected:
                raise ValueError(f"Frozen PDF/adjusted text changed: {path}")
            preserved[path]=expected
    HANDOFF.mkdir(parents=True,exist_ok=True)
    batches=[build_batch(gold,bundle,split) for split in SPLITS]
    guide="""# Exploratory semantic review guide

These are the already saved fresh main-run responses for 20 pilot and 20 development questions. The question/reference gold is already approved. Review the outputs, not the eligibility of the questions or source documents. No response is regenerated or rewritten. The complete 80-question final-test evaluation remains separate.

Work through contexts first, then answers/citations, then pooled relevance. Contexts and relevance do not expose generated answers or algorithm identities. Answer order is shuffled independently; the no-retrieval structure can still be recognizable. This is partial blinding, not a claim that system identity is impossible to infer. Do not open `_private`.

| Review stage | Label | Meaning |
|---|---|---|
| Context fact | supported / unsupported | Does this exact E set supply the whole required fact? Give E references for support. |
| Context qualification | supported / unsupported / not_required | Positive qualifications need E support; purely prohibitive or inapplicable guards can be not_required with an explanation. |
| Answer fact | correct / missing / contradicted | Does the answer state the approved fact, omit a necessary detail, or conflict with it? Partial facts can remain missing. |
| Answer qualification | satisfied / violated | Preserve required qualifications; do not infer that an order was actually implemented. |
| Answer behavior | answered / abstained / mixed | Read the prose; do not rely on a generation-time abstention flag. |
| Negative scope | correct / incorrect | Limits uncertainty to this frozen corpus without inventing subsequent events or claiming they never happened. |
| Claim source correctness | correct / incorrect / not_established | The material claim agrees with a frozen source, contradicts it, or is not established there. |
| Claim grounding | supported / unsupported / not_applicable | E passages support this claim; R references alone do not establish E grounding. |
| Citation support | supported / unsupported | The emitted E group supports the claim it is attached to. Account for all emitted IDs, including invalid and unassigned IDs. |
| Passage relevance | 2 / 1 / 0 | Direct support for at least one requested fact / useful partial evidence or background / irrelevant. |

Use one short substantive reason per judgment. Invented example: R1 establishes a 30-day appeal deadline, but E2 gives only the appeal route. A correct deadline claim can be source-correct yet context-unsupported, and citing E2 for that deadline is unsupported. Likewise E2 may earn relevance 1 for useful incomplete background. Distinguish Court findings from applicant allegations and the wrong case or country's identically numbered article.

F1, F2, etc. in the worksheets are short aliases for the existing approved pilot/development atomic units. The private manifest preserves their original IDs; no units are added or changed. R labels identify reference excerpts, E labels belong to one context/answer, and P labels identify passages for independent ranking judgments. Never transfer E labels or position-based labels between phases.

For claims, add all distinct factual assertions in the prose, including extras not requested by the question and assertions accompanying abstention. Deduplicate repetition. Each claim needs an exact quoted substring and a reason. Cite R/E references for source correctness; use only actual E IDs for grounding. If a new frozen-corpus support location is needed, note its document and PDF page and leave that item pending for reconciliation. For no factual claims, delete the example C1 row and explain the empty inventory. If no citations were emitted, remove the empty example citation row. Mark inventory yes only when complete.

Each original PDF is linked beside its excerpt using physical PDF pages. Adjusted source text, question wording, expected facts and gold offsets are not edited during review. The reading files quote exact frozen spans. A supplied passage need not be legally relevant just because it is linked to a valid PDF.

Return completed worksheet copies. The next step is source-based double-checking, a list of proposed changes if any, and import of adjudicated judgments. Structural validation does not certify that a legal interpretation is true. No reviewer identity or date is requested. Leave uncertainty pending rather than guessing. The original blank templates and final-test labels stay unchanged.
"""
    write(HANDOFF/"review_guide.md",guide)
    readme=["# Review the remaining 40 pilot/development questions","",
            "**All responses already exist. Only the semantic judgments are pending. No rerun is needed.** "
            "Two larger batches retain split membership: Batch 01 has 20 pilot questions; Batch 02 has 20 development questions. "
            "The 80-question final-test report is already complete and is preserved.","",
            "## Start here","",
            "1. Read [review_guide.md](review_guide.md).",
            "2. Open [Batch 01 context instructions](batch_01_pilot/01_contexts/instructions.md) and fill [its context worksheet](batch_01_pilot/01_contexts/worksheet.md).",
            "3. Complete [Batch 02 contexts](batch_02_development/01_contexts/worksheet.md) using [its instructions](batch_02_development/01_contexts/instructions.md), before reading generated answers.",
            "4. Continue to the answer/citation and passage-relevance worksheets listed in each batch README. You may return each stage separately.","",
            "| Batch | Questions | Contexts | Answers/citations | Passage grades | Open |",
            "|---|---:|---:|---:|---:|---|",
            "| 01 Pilot | 20 | 48 | 80 | 299 | [Batch files](batch_01_pilot/README.md) |",
            "| 02 Development | 20 | 48 | 80 | 269 | [Batch files](batch_02_development/README.md) |","",
            "Edit only the six `worksheet.md` files, returning completed copies. Reading parts and R/E/P aliases provide the evidence. "
            "Do not edit source PDFs, adjusted texts, native JSON packets, `_private` mappings or original final-test records. "
            "Reviewing these outputs does not re-open the already approved question/reference gold.","",
            "## If reviewing in another application","",
            "[review_bundle_pilot.zip](review_bundle_pilot.zip) and [review_bundle_development.zip](review_bundle_development.zip) "
            "include the readable evidence, instructions and blank worksheets, with no private mappings. "
            "Original PDFs are linked locally but are not copied into the ZIPs. Attach the relevant original PDF if a claim needs full-page inspection. "
            "[questions_40.txt](questions_40.txt) lists all questions without model answers.","",
            "## After adjudication","",
            "Validated imports go to separate working labels, preserving the original native pending templates and all final-test artifacts. "
            "Run `derived/import_exploratory_review.py --help` for validation/import; `--apply` writes only adjudicated decisions. "
            "The source-based reconciliation/approval process remains the same as for earlier batches.","",
            "```powershell",
            "& derived/.venv/Scripts/python.exe derived/summarize_benchmark_120.py",
            "```","",
            "This command reports pending counts now. It refuses to publish supplementary semantic results until both batches "
            "have complete validated labels and import receipts. After adjudication it writes a new split-specific and combined "
            "descriptive 120-question report; the original 80-question report and 52-question Kosovo primary estimate stay unchanged. "
            "Fact F1 uses 96 answerable questions in the combined view; 24 negatives are separate. Oracle and repeat reviews are outside these 40 questions.","",
            'Return prompt: "Double-check my completed pilot context worksheet against the supplied E passages and approved targets. Flag proposed changes before import."']
    write(HANDOFF/"README.md","\n".join(readme))
    qs=[]
    for split in SPLITS:
        qs.extend([split.upper(),""])
        qs.extend(f"{q['question_id']}: {q['question']}" for q in sorted(gold.questions.values(),key=lambda q:q["question_id"]) if q["split"]==split)
        qs.append("")
    write(HANDOFF/"questions_40.txt","\n".join(qs))
    write_json(HANDOFF/"workload.json",{"schema":"exploratory_review_workload_v1","batches":batches,
                                           "questions":40,"answerable":32,"negatives":8,"contexts":96,"responses":160,"passage_grades":568},protect=True)
    for split in SPLITS:
        target=HANDOFF/f"review_bundle_{split}.zip"
        # Fixed ZIP member timestamps/order make the handoff reproducible without reviewer/date fields.
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            start=zipfile.ZipInfo("START_HERE.md",date_time=(1980,1,1,0,0,0))
            start.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(start,(f"# {split.title()} review handoff\n\nRead [review_guide.md](review_guide.md), then "
                                   f"[{batch_dir(split).name}/README.md]({batch_dir(split).name}/README.md). "
                                   "Complete contexts before viewing answers; fill worksheets, not reading files. "
                                   "Private system mappings and original PDFs are excluded. PDF links resolve in the repository; "
                                   "attach relevant original PDFs separately if full-page verification is needed.\n").encode())
            files=[HANDOFF/"review_guide.md",HANDOFF/"questions_40.txt",*sorted(batch_dir(split).rglob("*.md"))]
            for path in files:
                info=zipfile.ZipInfo(path.relative_to(HANDOFF).as_posix(),date_time=(1980,1,1,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                archive.writestr(info,path.read_bytes())
    check_protected(preserved)
    write_json(HANDOFF/"preparation_validation.json",{"schema":"exploratory_review_preparation_v1","status":"prepared",
                 "input_files_sha256":preserved,"frozen_inputs_unchanged":True,"new_generations":0,
                 "labels_adjudicated":0,"questions":40,"responses":160,"contexts":96,"relevance_passages":568,
                 "all_reference_and_supplied_spans_checked":True,"original_fact_ids_preserved":True,
                 "source_pdfs_and_adjusted_text_hashes_checked":len(gold.docs),
                 "working_labels_separate_from_native_templates":True,"private_mappings_excluded_from_handoff_zips":True})
    write_json(HANDOFF/"readiness.json",readiness())
    print(f"Prepared 40 questions, 160 answers, 96 contexts and 568 relevance grades in {HANDOFF.relative_to(ROOT)}")


if __name__=="__main__":
    main()
