"""Prepare blinded annotations and score saved benchmark responses; never generates answers."""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from evaluation_core import (BENCH, ROOT, VERSION, Gold, aggregate, binding, canonical,
                             emitted_citations, evidence_score, load, mechanical, ndcg_at_10, paired_bootstrap,
                             qualifications, semantic, sha, validate_run, verify_hash)
from evaluation_traces import capture

SUPPLEMENT = BENCH / "evaluation_supplement_v1.md"


def write_json(path, value, protect=False):
    path = Path(path)
    data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if protect and path.exists() and path.read_text(encoding="utf-8") != data:
        raise ValueError(f"Refusing to overwrite edited inputs: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8", newline="\n")


def validate_bundle(gold, bundle, lock=None):
    if bundle["schema"] != "benchmark_runs_v1" or bundle["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Run bundle uses another benchmark")
    records = bundle["records"]
    keys = [(r["question_id"], r["run"]["system"]) for r in records]
    if not keys or len(keys) != len(set(keys)):
        raise ValueError("Empty or duplicate question/system rows; repeats need separate run bundles")
    for record in records:
        validate_run(gold, record)
    if lock:
        verify_hash(lock, "lock_hash")
        if (lock.get("status") != "frozen" or lock["inventory_hash"] != bundle["inventory_hash"] or
                lock["supplement_sha256"] != sha(SUPPLEMENT.read_text(encoding="utf-8").encode())):
            raise ValueError("Experiment lock differs from gold or scoring supplement")
        for name, digest in lock["evaluator_files_sha256"].items():
            if digest != sha((ROOT / "derived" / name).read_bytes()):
                raise ValueError("Experiment code changed after lock")
        for record in records:
            run = record["run"]
            if ({k: run[k] for k in ("model_digest", "generator_options", "runtime_fingerprint", "corpus_hash")}
                    != lock["configuration"]):
                raise ValueError("Run configuration differs from experiment lock")
            if lock.get("schema") == "benchmark_experiment_lock_v1":
                if (record.get("experiment_id") != lock["experiment_id"] or
                        record.get("lock_hash") != lock["lock_hash"] or
                        record.get("provenance") != "native_trace" or
                        run.get("generation_settings") != lock["generation_settings"] or
                        run.get("request_filters") != lock["request_filters"] or
                        run.get("query_cache_policy") != lock["query_cache_policy"]):
                    raise ValueError("Response is not from the locked fresh experiment")
    if bundle["purpose"] == "development_validation":
        if any(gold.questions[r["question_id"]]["split"] == "final_test" for r in records):
            raise ValueError("Development validation must not consume final-test outputs")
    elif bundle["purpose"] == "final_evaluation":
        if not lock:
            raise ValueError("Final evaluation requires a separately frozen experiment configuration")
        verify_hash(lock, "lock_hash")
        if (lock.get("status") != "frozen" or lock["inventory_hash"] != bundle["inventory_hash"] or
                lock["supplement_sha256"] != sha(SUPPLEMENT.read_text(encoding="utf-8").encode())):
            raise ValueError("Experiment lock differs from gold or scoring supplement")
        needed_units = {qid for qid, q in gold.questions.items() if q["split"] == "final_test" and q["answerable"]}
        if (not gold.units_hash or lock.get("scoring_units_hash") != gold.units_hash or
                set(gold.units) != needed_units):
            raise ValueError("Final evaluation requires all 64 approved fact-unit records pinned in the experiment lock")
        for name in ("evaluation_core.py", "evaluate_benchmark.py", "evaluation_traces.py"):
            if lock["evaluator_files_sha256"][name] != sha((ROOT / "derived" / name).read_bytes()):
                raise ValueError("Evaluator changed after experiment lock")
        for record in records:
            run = record["run"]
            if record.get("provenance", "native_trace") != "native_trace":
                raise ValueError("Historical reconstruction cannot enter the final comparison")
            actual = {k: run[k] for k in ("model_digest", "generator_options", "runtime_fingerprint", "corpus_hash")}
            if actual != lock["configuration"]:
                raise ValueError("Run configuration differs from experiment lock")
            if run["system"] in "CD" and (not run.get("reranker") or "unavailable" in run["reranker"]):
                raise ValueError("C/D ran without their configured reranker")
            if run["system"] == "D" and (run["graph_hash"] != gold.manifest["graph_freeze_hash"] or
                                         run.get("graph_status") != "author_reviewed"):
                raise ValueError("D uses a different graph")
    else:
        raise ValueError("Unknown experiment purpose")


def import_smoke(gold, path):
    """Legacy data are strictly diagnostic; unknown stages remain unknown."""
    source = load(path)
    db_path = ROOT / "derived/artifacts/candidate/lookup.sqlite3"
    with sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True) as db:
        items = {r[0]: dict(zip(("id", "doc_id", "page", "start", "end", "text"), r))
                 for r in db.execute("SELECT id,doc_id,page,start,end,text FROM chunks")}
    records, exclusions = [], []
    for qid, entry in source["results"].items():
        q = gold.questions.get(qid)
        if not q or q["split"] == "final_test" or q["question"] != entry["question"]:
            exclusions.append({"question_id": qid, "reason": "Question wording differs from current pilot/development gold"})
            continue
        for system, answer in entry["answers"].items():
            if answer["question"] != q["question"]:
                raise ValueError("Historical answer question differs from entry")
            run = dict(answer)
            ids = [p["id"] for p in run["evidence"]]
            for citation in run.get("cited_passages", []):
                if citation["quote"] != items[citation["span_id"]]["text"]:
                    raise ValueError("Historical cited quote differs from indexed text")
            run["evidence_trace"] = capture({"final_context": ids}, items)
            record = {"question_id": qid, "provenance": "historical_reconstruction", "run": run}
            validate_run(gold, record)
            records.append(record)
    return {"schema": "benchmark_runs_v1", "purpose": "development_validation",
            "inventory_hash": gold.manifest["inventory_hash"],
            "source_file_sha256": sha(path.read_bytes()), "source_file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
            "limitations": ["Earlier prompts and graph versions; not a common final experiment",
                            "Only final context reconstructed; intermediate stages and raw invalid citations unavailable",
                            "No semantic accuracy labels inferred from source-offset matches"],
            "exclusions": exclusions, "records": records}


def assessment_template(gold, record, context=False):
    q = gold.questions[record["question_id"]]
    atoms = gold.atoms(q)
    base = {"binding": binding(gold, record), "status": "pending", "origin": "human",
            "facts": {a["fact_id"]: {"label": "pending", "reason": ""} for a in atoms or []},
            "qualifications": {k: {"label": "pending", "reason": ""} for k in qualifications(q)}}
    if context:
        if not q["answerable"] or record["run"]["system"] == "A":
            base["status"] = "not_applicable"
        for row in list(base["facts"].values()) + list(base["qualifications"].values()):
            row["evidence_labels"] = []
    else:
        base.update(claim_inventory_complete=False, claims=[], unassigned_citations=[], answer_behavior="pending",
                    negative_scope="pending" if not q["answerable"] else "not_applicable")
    if atoms is None:
        base["status"] = "awaiting_approved_fact_units"
    return base


def prepare_reviews(gold, bundle, folder):
    records = list(bundle["records"])
    random.Random(20261031).shuffle(records)
    answers, contexts, answer_labels, context_labels, mapping = [], [], {}, {}, {}
    pools = defaultdict(dict)
    for record in records:
        q, run = validate_run(gold, record)
        sample_id = "S" + binding(gold, record)[:16]
        mapping[sample_id] = {"question_id": q["question_id"], "system": run["system"],
                              "binding": binding(gold, record)}
        trace = run["evidence_trace"]
        evidence = [{"label": f"E{i}", **trace["passages"][key]}
                    for i, key in enumerate(trace["stages"]["final_context"], 1)]
        refs = q["complete_evidence_sets"] if q["answerable"] else [{"set_id": "premise_only", "spans": q["negative_provenance_spans"]}]
        refs = [{"set_id": group["set_id"], "spans": [{**s, "text": gold.span(s)} for s in group["spans"]]}
                for group in refs]
        packet = {"sample_id": sample_id, "question": q["question"], "answerable": q["answerable"],
                  "atomic_facts": gold.atoms(q), "approved_reference": q["expected_answer_facts"],
                  "qualifications": qualifications(q), "precisely_missing_fact": q.get("precisely_missing_fact"),
                  "source_reference_sets": refs, "supplied_evidence": evidence}
        answers.append({**packet, "answer": run["answer"], "emitted_citations": emitted_citations(run)})
        if q["answerable"] and run["system"] != "A":
            contexts.append(packet)  # No generated answer or system identity in this packet.
        answer_labels[sample_id] = assessment_template(gold, record)
        context_labels[sample_id] = assessment_template(gold, record, context=True)
        if run["system"] != "A" and q["answerable"]:
            for key in trace["stages"].get("reranked_candidates", [])[:10]:
                pools[q["question_id"]][key] = trace["passages"][key]
    pool_labels, pool_packets = {}, []
    for qid, passages in sorted(pools.items()):
        pool_hash = sha(canonical(passages))
        pool_labels[qid] = {"pool_hash": pool_hash, "origin": "human",
                            "grades": {key: {"grade": None, "reason": ""} for key in sorted(passages)}}
        pool_packets.append({"question_id": qid, "question": gold.questions[qid]["question"],
                             "passages": [passages[key] for key in sorted(passages)]})
    manifest = {"schema": "blinded_benchmark_review_v1", "bundle_hash": sha(canonical(bundle)),
                "inventory_hash": gold.manifest["inventory_hash"], "samples": mapping,
                "pooled_passages": {qid: sorted(p) for qid, p in pools.items()},
                "pool_hashes": {qid: sha(canonical(p)) for qid, p in pools.items()}}
    for name, value in (("mapping_private.json", manifest), ("answer_packets.json", answers),
                        ("context_packets.json", contexts), ("answer_labels.json", answer_labels),
                        ("context_labels.json", context_labels), ("relevance_packets.json", pool_packets),
                        ("relevance_labels.json", pool_labels)):
        write_json(folder / name, value, protect=True)
    instructions = """# Blinded response review

Read context_packets.json and fill context_labels.json first, before viewing
generated answers. Judge whether every approved fact is supported by the supplied
E passages; label facts supported/unsupported and qualifications
supported/not_required/unsupported, with evidence_labels and reasons. This is a
secondary judgment; it does not edit the frozen complete evidence sets.

Then read answer_packets.json and fill answer_labels.json. Facts use
correct/missing/contradicted; qualifications use satisfied/violated. Decompose
material claims from the actual answer prose (the model's separate claims array
is not the scoring target). For every claim record claim_id, text, answer_quote,
correctness (correct/incorrect/not_established against frozen sources), grounding
(supported/unsupported against supplied E passages, or not_applicable for A),
source_spans ([{doc_id,start,end}]), evidence_labels, citation_groups, and reason.
Each citation group is {labels:[E1,...],support:supported|unsupported,reason:...}.
Groups attach emitted citations to claims; global citations require an explicit
association judgment. Invalid emitted IDs count as unsupported citation groups.
Record any emitted label without a claim association in unassigned_citations as
{label:E1,reason:...}; it counts as an unsupported citation group. All emitted
labels must be accounted for before a response can be marked complete.
Do not infer attribution from an evidence ID alone. Deduplicate repeated claims
and score all material prose, including claims accompanying an abstention.

Set claim_inventory_complete=true only after accounting for every material claim.
Set answer_behavior to answered/abstained/mixed after reading the prose. For
negative questions set negative_scope to correct/incorrect. Scope statements of
uncertainty alone are not material factual claims. A negative can correctly
abstain with an empty claims list. Mark status complete only when all labels are
resolved. Add reasons for each fact/qualification and each claim. Leave uncertain
records pending. Never set origin=human for unadjudicated automated suggestions.

For relevance_packets.json, independently grade each pooled passage 0 irrelevant,
1 partially relevant, or 2 directly supporting, with a reason. Missing grades
leave nDCG unscored; the pool covers observed B-D top tens, not exhaustive corpus
relevance. Historical runs have no recoverable ranked pool.

mapping_private.json contains system identities and must be hidden during review.
No reviewer name or review date is requested. See evaluation_supplement_v1.md for
definitions and examples. The CLI rejects annotation bindings for changed runs.
"""
    path = folder / "README.md"
    if path.exists() and path.read_text(encoding="utf-8") != instructions:
        raise ValueError("Refusing to overwrite edited review instructions")
    path.write_text(instructions, encoding="utf-8", newline="\n")
    return manifest


def primary_comparison(gold, rows, bundle):
    ids = {qid for qid, q in gold.questions.items() if q["split"] == "final_test" and q.get("track") == "Kosovo answerable"}
    if len(ids) != 52:
        raise ValueError("Locked primary denominator is no longer 52")
    by_key = {(r["question_id"], r["system"]): r for r in rows}
    available = {qid for qid in ids if all((qid, s) in by_key for s in "CD")}
    if available != ids:
        return {"status": "not_run", "required_pairs": 52, "available_pairs": len(available)}
    # Shared-case connected components give a sensitivity analysis for multi-case items.
    components = {doc: doc for qid in ids for doc in gold.questions[qid]["source_document_ids"]}
    def find(doc):
        while components[doc] != doc:
            doc = components[doc]
        return doc
    for qid in sorted(ids):
        docs = gold.questions[qid]["source_document_ids"]
        for doc in docs[1:]:
            components[find(doc)] = find(docs[0])
    pairs = []
    for qid in sorted(ids):
        q = gold.questions[qid]
        family = "|".join(sorted(re.findall(r"KI\d+-\d+", q["primary_case_family"])))
        pairs.append({"C": by_key[(qid, "C")]["all_evidence_at_3000"],
                      "D": by_key[(qid, "D")]["all_evidence_at_3000"],
                      "family": family or q["primary_case_family"],
                      "component": find(q["source_document_ids"][0])})
    return {"status": "measured", "population": "52 answerable Kosovo final-test questions",
            "primary_case_family": paired_bootstrap(pairs),
            "shared_case_component_sensitivity": paired_bootstrap(pairs, "component")}


def score(gold, bundle, folder):
    manifest = load(folder / "mapping_private.json")
    if manifest["bundle_hash"] != sha(canonical(bundle)) or manifest["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Review packet no longer matches runs/gold")
    answers, contexts = load(folder / "answer_labels.json"), load(folder / "context_labels.json")
    if set(answers) != set(manifest["samples"]) or set(contexts) != set(answers):
        raise ValueError("Review sample inventory changed")
    relevance = load(folder / "relevance_labels.json")
    rows = []
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        if sample not in manifest["samples"]:
            raise ValueError("Review packet belongs to different approved scoring units")
        result = mechanical(gold, record)
        result.update(semantic(gold, record, answers[sample], contexts[sample]))
        qid, run = record["question_id"], record["run"]
        result["ndcg_at_10"] = None
        if qid in relevance and run["system"] != "A":
            pool = relevance[qid]
            if pool["pool_hash"] != manifest["pool_hashes"][qid] or pool["origin"] != "human":
                raise ValueError("Relevance pool or annotation origin changed")
            if set(pool["grades"]) != set(manifest["pooled_passages"][qid]):
                raise ValueError("Pooled relevance membership differs")
            for item in pool["grades"].values():
                if item["grade"] is not None and not item["reason"].strip():
                    raise ValueError("Relevance judgment needs rationale")
            result["ndcg_at_10"] = ndcg_at_10(run["evidence_trace"]["stages"]["reranked_candidates"],
                manifest["pooled_passages"][qid], {k: v["grade"] for k, v in pool["grades"].items()})
        if result["context_sufficient"] is not None:
            result["exact_semantic_context_disagreement"] = result["all_evidence_at_3000"] != result["context_sufficient"]
        else:
            result["exact_semantic_context_disagreement"] = None
        result["sufficient_context_answer_failure"] = (
            result["strict_answer_success"] == 0 if result["strict_answer_success"] is not None and
            result["context_sufficient"] == 1 else None)
        rows.append(result)
    summary = {"schema": VERSION, "purpose": bundle["purpose"], "inventory_hash": gold.manifest["inventory_hash"],
               "scoring_units_hash": gold.units_hash,
               "bundle_hash": sha(canonical(bundle)), "supplement_sha256": sha(SUPPLEMENT.read_text(encoding="utf-8").encode()),
               "responses": len(rows), "question_count": len({r["question_id"] for r in rows}),
               "groups": aggregate(rows), "primary": primary_comparison(gold, rows, bundle),
               "semantic_review_counts": dict(Counter(r["answer_review_status"] for r in rows)),
               "limitations": bundle.get("limitations", [])}
    summary["stratified"] = {}
    for facet in ("category", "query_style"):
        summary["stratified"][facet] = {value: aggregate([r for r in rows if r[facet] == value])
                                         for value in sorted({r[facet] for r in rows})}
    summary["input_labels_sha256"] = {name: sha((folder / name).read_bytes()) for name in
                                      ("answer_labels.json", "context_labels.json", "relevance_labels.json")}
    return rows, summary


def write_scores(output, rows, summary):
    write_json(output / "metrics.json", summary)
    write_json(output / "per_response.json", rows)
    flat = [{k: v for k, v in row.items() if not isinstance(v, (dict, list))} for row in rows]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(flat[0]), lineterminator="\n")
    writer.writeheader(); writer.writerows(flat)
    (output / "per_response.csv").write_text(stream.getvalue(), encoding="utf-8", newline="\n")
    lines = ["# Evaluation output", "", f"Purpose: {summary['purpose']}. Responses: {len(rows)}.", "",
             "Missing semantic judgments remain null; these are not accuracy zeros.", "",
             "| Split/system/population | n | Complete evidence | Reviewed answers | Macro fact F1 |", "|---|---:|---:|---:|---:|"]
    for key, group in summary["groups"].items():
        format_metric = lambda m: f"{100*m['macro']:.1f}% (n={m['n_scored']})" if m["macro"] is not None else "pending / N/A"
        lines.append(f"| {key} | {group['responses']} | {format_metric(group['all_evidence_at_3000'])} | {group['reviewed_answers']} | {format_metric(group['fact_f1'])} |")
    lines.extend(["", f"Primary final-test comparison: {summary['primary']['status']}.", ""] + summary["limitations"])
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("import-smoke", "prepare", "score"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--units", type=Path)
    parser.add_argument("--experiment-lock", type=Path)
    args = parser.parse_args()
    gold = Gold(units_path=args.units)
    if args.command == "import-smoke":
        bundle = import_smoke(gold, args.input.resolve())
        write_json(args.output, bundle, protect=True)
        print(json.dumps({"records": len(bundle["records"]), "exclusions": bundle["exclusions"]}, indent=2))
        return
    bundle = load(args.input)
    validate_bundle(gold, bundle, load(args.experiment_lock) if args.experiment_lock else None)
    if args.command == "prepare":
        manifest = prepare_reviews(gold, bundle, args.output)
        print(json.dumps({"review_samples": len(manifest["samples"]), "output": str(args.output)}))
    else:
        if not args.reviews:
            parser.error("score requires --reviews")
        rows, summary = score(gold, bundle, args.reviews)
        write_scores(args.output, rows, summary)
        print(json.dumps({"responses": len(rows), "review_counts": summary["semantic_review_counts"],
                          "primary": summary["primary"]}, indent=2))


if __name__ == "__main__":
    main()
