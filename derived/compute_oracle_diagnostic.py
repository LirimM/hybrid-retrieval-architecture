"""Score the closed gold-context control in its own diagnostic namespace.

The frozen A-D evaluator is unchanged. This explicitly validated control-schema
implementation uses its exact answerable metric definitions and aggregation,
with parity tests against the already-adjudicated native B-D responses.
"""
from __future__ import annotations

import copy
import csv
import io
from statistics import mean

from diagnostic_review import main_inputs, research_inputs, sealed_inputs
from evaluation_core import BENCH, ROOT, aggregate, canonical, evidence_score, harmonic, qualifications, require_labels, sha
from exploratory_review import check_protected, load, write_json
from import_oracle_batch01 import STATE
from oracle_review_history import artifact_at_hash, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE, record_packet
from review_exploratory_outputs import table

OUT = BENCH / "oracle_diagnostic_v1"
PROGRESS = {"derived/benchmark/oracle_review_v1/current_status_v1.json", "derived/benchmark/oracle_review_v1/current_status_v1.md"}
METRICS = ("all_evidence_at_3000", "context_sufficient", "strict_answer_success", "grounded_answer_success",
           "fact_f1", "fact_recall", "factual_precision", "faithfulness", "incorrect_claim_rate",
           "unsupported_claim_rate", "context_unsupported_claim_rate", "citation_precision", "citation_coverage", "false_abstention")


def score_adjudicated(gold, packet, answer, context):
    """Answerable RAG metric math, without constructing a fake A-D response."""
    q = gold.questions[packet["question_id"]]
    if not q["answerable"] or packet["question"] != q["question"]:
        raise ValueError("Oracle semantic metrics require an answerable frozen question")
    atoms = gold.atoms(q)
    if packet["atomic_facts"] != atoms or packet["qualifications"] != qualifications(q):
        raise ValueError("Scoring units or qualifiers differ from the frozen record")
    for annotation in (answer, context):
        if annotation.get("status") != "complete" or annotation.get("origin") != "human" or annotation.get("binding") != packet["binding"]:
            raise ValueError("Incomplete, unadjudicated or differently bound oracle label")
    require_labels(answer["facts"], [x["fact_id"] for x in atoms], {"correct", "missing", "contradicted"})
    require_labels(context["facts"], [x["fact_id"] for x in atoms], {"supported", "unsupported"})
    require_labels(answer["qualifications"], qualifications(q), {"satisfied", "violated"})
    require_labels(context["qualifications"], qualifications(q), {"supported", "unsupported", "not_required"})
    evidence = {x["label"]: x for x in packet["supplied_evidence"]}
    for e in evidence.values():
        gold.span(e, require_text=True)
    for item in [*context["facts"].values(), *context["qualifications"].values()]:
        witnesses = item.get("evidence_labels", [])
        if set(witnesses) - evidence.keys() or (item["label"] == "supported" and not witnesses):
            raise ValueError("Context judgment needs actual supplied E witnesses")
    if answer.get("claim_inventory_complete") is not True:
        raise ValueError("Material claim inventory is not adjudicated complete")
    claims = answer["claims"]
    if len({c["claim_id"] for c in claims}) != len(claims):
        raise ValueError("Duplicate material claim")
    correct = unsupported = grounded = cited_claims = supported_citations = citation_count = 0
    emitted = set(packet["emitted_citations"])
    accounted = set()
    for c in claims:
        if not c.get("answer_quote") or c["answer_quote"] not in packet["answer"] or not c.get("text") or not c.get("reason"):
            raise ValueError("Claim quotation is not literal or its rationale is missing")
        if c["correctness"] not in {"correct", "incorrect", "not_established"}:
            raise ValueError("Unresolved source correctness")
        sources = c.get("source_spans", [])
        if c["correctness"] == "correct" and not sources:
            raise ValueError("Source-correct claim lacks frozen source evidence")
        for source in sources:
            gold.span(source)
        if c["grounding"] not in {"supported", "unsupported"}:
            raise ValueError("Unresolved grounding")
        witnesses = c.get("evidence_labels", [])
        if set(witnesses) - evidence.keys() or (c["grounding"] == "supported" and not witnesses):
            raise ValueError("Grounding witness is absent from the supplied context")
        correct += c["correctness"] == "correct"
        unsupported += c["correctness"] == "not_established"
        grounded += c["grounding"] == "supported"
        seen, has_support = set(), False
        for group in c.get("citation_groups", []):
            labels = group["labels"]
            if (not labels or any(not isinstance(x, str) for x in labels) or len(labels) != len(set(labels)) or
                    set(labels) - emitted or group["support"] not in {"supported", "unsupported"} or not group.get("reason")):
                raise ValueError("Invalid or unadjudicated emitted citation group")
            key = tuple(sorted(labels))
            if key in seen:
                raise ValueError("Duplicate claim-citation group")
            seen.add(key)
            valid_support = group["support"] == "supported"
            if valid_support and set(labels) - evidence.keys():
                raise ValueError("Invalid citation identifier cannot support a claim")
            accounted.update(labels)
            citation_count += 1
            supported_citations += valid_support
            has_support |= valid_support
        cited_claims += has_support
    for group in answer.get("unassigned_citations", []):
        label = group["label"]
        if not isinstance(label, str) or label not in emitted or label in accounted or not group.get("reason"):
            raise ValueError("Invalid unassigned citation")
        accounted.add(label)
        citation_count += 1
    if accounted != emitted:
        raise ValueError("Every emitted citation must be assessed")
    behavior = answer["answer_behavior"]
    if behavior not in {"answered", "abstained", "mixed"}:
        raise ValueError("Unresolved answer behavior")
    fact_correct = sum(x["label"] == "correct" for x in answer["facts"].values())
    if fact_correct and not correct:
        raise ValueError("Correct facts need at least one correct prose claim")
    n = len(claims)
    precision = correct / n if n else 0.0
    recall = fact_correct / len(atoms)
    strict = int(fact_correct == len(atoms) and all(x["label"] == "satisfied" for x in answer["qualifications"].values())
                 and bool(claims) and correct == n and behavior == "answered" and not packet.get("parse_error", False))
    return {"answer_review_status": "complete", "context_review_status": "complete",
        "context_sufficient": int(all(x["label"] != "unsupported" for x in [*context["facts"].values(), *context["qualifications"].values()])),
        "strict_answer_success": strict, "fact_recall": recall, "factual_precision": precision, "fact_f1": harmonic(precision, recall),
        "correct_abstention": None, "false_abstention": int(behavior != "answered"),
        "faithfulness": grounded / n if n else None, "unsupported_claim_rate": unsupported / n if n else None,
        "context_unsupported_claim_rate": 1 - grounded / n if n else None, "answer_has_unsupported_claim": int(unsupported > 0),
        "incorrect_claim_rate": (n - correct - unsupported) / n if n else None,
        "citation_precision": supported_citations / citation_count if citation_count else None,
        "citation_coverage": cited_claims / n if n else None, "grounded_answer_success": int(strict and grounded == n),
        "counts": {"required_facts": len(atoms), "correct_facts": fact_correct, "claims": n, "correct_claims": correct,
            "unsupported_claims": unsupported, "grounded_claims": grounded, "incorrect_claims": n - correct - unsupported,
            "citation_groups": citation_count, "supported_citation_groups": supported_citations, "claims_with_supported_citation": cited_claims}}


def domain(q):
    return "kosovo_judgments" if any(x.startswith("case_") for x in q["source_document_ids"]) else "constitutions"


def scoped_aggregate(rows, scope):
    # Only aggregation copies carry a descriptive scope name; saved per-question
    # rows always retain their true pilot/development/final split.
    values = aggregate([{**r, "split": scope} for r in rows])
    return {r["system"]: values[f"{scope}/{r['system']}/answerable"] for r in rows}


def input_data():
    preserved = sealed_inputs()
    for folder in (ORACLE, BENCH / "repeat_label_reuse_v1"):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.relative_to(ROOT).as_posix() not in PROGRESS:
                preserved[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    for name in ("evaluation_core.py", "prepare_oracle_review.py", "compute_oracle_diagnostic.py"):
        path = ROOT / "derived" / name
        preserved[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    for name in ("evaluation_supplement_v1.md", "evaluation_supplement_v2.md", "evaluation_controls_supplement_v1.md"):
        path = BENCH / name
        preserved[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    state = load(STATE)
    expected = {qid for qid, q in gold.questions.items() if q["answerable"]}
    saved = {p["question_id"]: p for p in load(ORACLE / "_private/packets.json")}
    if set(saved) != expected or len(saved) != 96 or set(state["closed_batches"]) != {"batch_01", "batch_02", "batch_03"}:
        raise ValueError("Gold-context diagnostic needs all 96 adjudicated answerable questions")
    if any(x["status"] != "complete" for phase in ("answer_labels", "context_labels") for x in state[phase].values()):
        raise ValueError("Pending labels are not zero scores; close review first")
    if set(state["answer_labels"]) != {p["oracle_id"] for p in saved.values()} or set(state["context_labels"]) != set(state["answer_labels"]):
        raise ValueError("Oracle label membership differs")
    for batch, receipt in state["closed_batches"].items():
        path = ORACLE / "closed_batches_v1" / batch
        if load(path / "closure.json") != receipt or load(path / "author_approval.json") != receipt["approval"]:
            raise ValueError("Author approval or closure identity differs")
        for name, digest in receipt["approval"]["approved_files_sha256"].items():
            proposal = ORACLE / f"reconciliation_{batch}_v1" / name
            if sha(proposal.read_bytes()) != digest:
                raise ValueError("Approved source worksheet changed")
        for entry in receipt["entries"]:
            for phase, key in (("answer_labels", "answer_label_sha256"), ("context_labels", "context_label_sha256")):
                if sha(canonical(state[phase][entry["oracle_id"]])) != entry[key]:
                    raise ValueError("Accepted label changed after closure")
    rows, failures = [], []
    packets = []
    negatives = 0
    for record in controls["records"]:
        if record["request"]["control"] != "gold_context":
            continue
        q = gold.questions[record["request"]["question_id"]]
        if not record["response"].get("generation"):
            if q["answerable"] or record["response"]["oracle_status"] != "not_applicable_negative":
                raise ValueError("Unexplained missing oracle generation")
            negatives += 1
            continue
        fresh = record_packet(gold, record)
        p = saved[fresh["question_id"]]
        if any(p[k] != v for k, v in fresh.items()):
            raise ValueError("Oracle packet differs from the original saved generation")
        gen = record["response"]["generation"]
        if any(gen[k] != lock["configuration"][k] for k in ("model_digest", "generator_options")) or gen["generation_settings"] != lock["generation_settings"]:
            raise ValueError("Oracle generator differs from the locked experiment")
        oid = p["oracle_id"]
        a, c = state["answer_labels"][oid], state["context_labels"][oid]
        measured = score_adjudicated(gold, p, a, c)
        exact = evidence_score(q, p["supplied_evidence"])
        row = {"question_id": p["question_id"], "oracle_id": oid, "binding": p["binding"], "split": p["split"],
            "system": "ORACLE", "condition": "gold_context", "answerable": True, "category": q["category"], "domain": domain(q),
            "reuse": p["reuse"], "all_evidence_at_3000": exact["all_evidence"], "final_span_recall": exact["span_recall"],
            "recall_at_5": None, "recall_at_10": None, "recall_at_20": None, "ndcg_at_10": None, **measured}
        valid = {e["label"] for e in p["supplied_evidence"]}
        invalid = [x for x in p["emitted_citations"] if x not in valid]
        row["invalid_emitted_ids"] = invalid
        row["sufficient_context_answer_failure"] = int(row["context_sufficient"] and not row["strict_answer_success"])
        row["exact_semantic_context_disagreement"] = int(bool(row["all_evidence_at_3000"]) != bool(row["context_sufficient"]))
        rows.append(row)
        failures.append({"question_id": p["question_id"], "split": p["split"], "domain": row["domain"],
            "missing_facts": [k for k, x in a["facts"].items() if x["label"] == "missing"],
            "contradicted_facts": [k for k, x in a["facts"].items() if x["label"] == "contradicted"],
            "violated_qualifications": [k for k, x in a["qualifications"].items() if x["label"] == "violated"],
            "incorrect_claims": [x["claim_id"] for x in a["claims"] if x["correctness"] == "incorrect"],
            "unestablished_claims": [x["claim_id"] for x in a["claims"] if x["correctness"] == "not_established"],
            "unsupported_context_units": {k: x for k, x in [*c["facts"].items(), *c["qualifications"].items()] if x["label"] == "unsupported"},
            "invalid_emitted_ids": invalid})
        packets.append(p)
    if len(rows) != 96 or {r["question_id"] for r in rows} != expected or negatives != 24:
        raise ValueError("Oracle population differs from the saved schedule")
    rows.sort(key=lambda r: (("pilot", "development", "final_test").index(r["split"]), r["question_id"]))
    return gold, state, rows, sorted(packets, key=lambda p: (("pilot", "development", "final_test").index(p["split"]), p["question_id"])), failures, preserved


def populations(rows):
    return {"pilot": [r for r in rows if r["split"] == "pilot"],
        "development": [r for r in rows if r["split"] == "development"],
        "final_test": [r for r in rows if r["split"] == "final_test"],
        "final_test_kosovo": [r for r in rows if r["split"] == "final_test" and r["domain"] == "kosovo_judgments"],
        "final_test_constitutions": [r for r in rows if r["split"] == "final_test" and r["domain"] == "constitutions"],
        "pilot_development_exploratory": [r for r in rows if r["split"] != "final_test"],
        "all_96_diagnostic_descriptive": rows}


def rate(group, metric):
    cell = group[metric]
    if cell["macro"] is None:
        return "N/A"
    return f"{100 * cell['macro']:.1f}% (n={cell['n_scored']})"


def run():
    if (OUT / "validation.json").exists():
        prior = load(OUT / "validation.json")
        check_protected(prior["input_files_sha256"])
        for name, digest in prior["output_files_sha256"].items():
            if sha((OUT / name).read_bytes()) != digest:
                raise ValueError("Preserve edited published diagnostic version")
        print("Verified published gold-context diagnostic; no files changed")
        return
    gold, state, rows, packets, failures, preserved = input_data()
    scopes = populations(rows)
    expected = {"pilot": 16, "development": 16, "final_test": 64, "final_test_kosovo": 52, "final_test_constitutions": 12,
                "pilot_development_exploratory": 32, "all_96_diagnostic_descriptive": 96}
    if {k: len(v) for k, v in scopes.items()} != expected:
        raise ValueError("Split/domain denominators changed")
    summaries = {scope: scoped_aggregate(part, scope)["ORACLE"] for scope, part in scopes.items()}
    main = load(BENCH / "supplementary_120_results_v1/per_response.json")
    main = [{**r, "domain": domain(gold.questions[r["question_id"]])} for r in main if r["answerable"]]
    comparisons = {}
    for scope, part in scopes.items():
        ids = {r["question_id"] for r in part}
        selected = [r for r in main if r["question_id"] in ids and r["system"] in {"C", "D"}]
        if len(selected) != 2 * len(part):
            raise ValueError("Main/oracle comparison is not matched on the same questions")
        comparisons[scope] = scoped_aggregate([*selected, *part], scope)
    diagnostics = {"context_answer_cells": {scope: {f"context_{c}_strict_{s}": sum(r["context_sufficient"] == c and r["strict_answer_success"] == s for r in part)
        for c in (0, 1) for s in (0, 1)} for scope, part in scopes.items()},
        "invalid_citation_responses": {scope: sum(bool(r["invalid_emitted_ids"]) for r in part) for scope, part in scopes.items()},
        "semantic_context_limitations": [x for x in failures if x["unsupported_context_units"]]}
    result = {"schema": "gold_context_diagnostic_v1", "condition": "gold_context", "role": "separate_answer_synthesis_diagnostic",
        "inventory_hash": gold.manifest["inventory_hash"], "scoring_units_hash": gold.units_hash,
        "oracle_state_sha256": sha(STATE.read_bytes()), "answers": 96, "negative_requests_not_applicable": 24,
        "reuse_counts": dict(__import__("collections").Counter(p["reuse"] for p in packets)),
        "groups": summaries, "matched_main_comparisons_descriptive": comparisons, "diagnostics": diagnostics,
        "primary_main_results_changed": False, "new_independent_questions": 0, "new_generations": 0}
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "per_response.json", rows, protect=True)
    write_json(OUT / "metrics.json", result, protect=True)
    write_json(OUT / "failure_analysis.json", failures, protect=True)
    fields = ["question_id", "split", "domain", "condition", "reuse", *METRICS, "sufficient_context_answer_failure"]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader(); writer.writerows(rows)
    (OUT / "per_response.csv").write_text(stream.getvalue(), encoding="utf-8", newline="\n")
    titles = {"all_evidence_at_3000": "Complete annotated context", "context_sufficient": "Semantic context sufficient",
        "strict_answer_success": "Strict answer success", "grounded_answer_success": "Grounded answer success", "fact_f1": "Macro fact F1",
        "fact_recall": "Macro fact recall", "factual_precision": "Macro source-correct claim precision", "faithfulness": "Macro claim grounding",
        "incorrect_claim_rate": "Macro source-incorrect claim rate", "unsupported_claim_rate": "Macro source-unestablished claim rate",
        "context_unsupported_claim_rate": "Macro context-unsupported claim rate", "citation_precision": "Macro citation precision",
        "citation_coverage": "Macro citation coverage", "false_abstention": "False abstention"}
    report = ["# Adjudicated gold-context diagnostic", "",
        "All 96 saved oracle answers and corresponding contexts are adjudicated: 16 pilot, 16 development and 64 final-test. "
        "The 24 negative gold-context requests were N/A and have no generated oracle answer. This is a separate control condition, not a fifth production system, a new test set, or a replacement for any A-D response.", "",
        table(["Metric", "Pilot (16)", "Development (16)", "Final test (64)", "All 96 descriptive"],
              [[title, *(rate(summaries[s], metric) for s in ("pilot", "development", "final_test", "all_96_diagnostic_descriptive"))] for metric, title in titles.items()]), "",
        "## Final-test domain breakdown", "",
        table(["Metric", "Kosovo judgments (52)", "Constitutions (12)"],
              [[titles[m], rate(summaries["final_test_kosovo"], m), rate(summaries["final_test_constitutions"], m)] for m in
               ("all_evidence_at_3000", "context_sufficient", "strict_answer_success", "fact_f1", "faithfulness", "citation_precision")]), "",
        "## Macro versus micro", "", "Macro averages per-question scores equally. Micro pools the declared fact/claim/group counts; the two Fact F1 numerators are intentionally different. All denominators remain explicit in metrics.json.", "",
        table(["Population", "Correct/required facts", "Correct/material claims", "Micro fact F1", "Micro grounding", "Supported/assessed citation groups"],
              [[s, f"{v['micro_answer']['counts']['correct_facts']}/{v['micro_answer']['counts']['required_facts']}",
                f"{v['micro_answer']['counts']['correct_claims']}/{v['micro_answer']['counts']['claims']}", f"{100*v['micro_answer']['f1']:.1f}%",
                f"{100*v['micro_claims']['faithfulness']:.1f}%", f"{v['micro_answer']['counts']['supported_citation_groups']}/{v['micro_answer']['counts']['citation_groups']}" ] for s, v in summaries.items()]), "",
        "## Interpretation", "",
        "Exact gold-set coverage is guaranteed by the saved control construction; semantic sufficiency is independently adjudicated. The approved context limitations below are retained without changing gold or the primary AllEvidence endpoint. Sufficient context also does not guarantee that the generator conveys every fact/qualification or avoids extra errors.", "",
        table(["Population", "Sufficient context but failed strict answer", "Responses with malformed emitted IDs"],
              [[s, f"{v['context_1_strict_0']}/{v['context_1_strict_0']+v['context_1_strict_1']} sufficient contexts", f"{diagnostics['invalid_citation_responses'][s]}/{len(scopes[s])}"] for s, v in diagnostics["context_answer_cells"].items()]), "",
        "Source correctness, context grounding and citation validity are distinct. Raw span/case IDs are preserved and invalid under the frozen E-identifier rule; low citation scores do not by themselves imply false prose. No citation normalization, system tuning or new generation was performed.", "",
        "The gold-context condition is a reference-fed diagnostic with the same locked RAG prompt/model/options and first eligible approved evidence set. It is not a guaranteed accuracy ceiling: sets can omit semantically required detail, generations differ, and hand-coded required units are strict. The same questions already occur in the main experiment, so oracle responses add no independent observations. Pilot/development and mixed-96 results remain exploratory/descriptive.", "",
        "[Matched C/D comparisons](comparison_main_vs_oracle.md) are descriptive diagnostic tables only. The original held-out 80-question report, 52-question primary D-C endpoint and paired uncertainty remain unchanged. Oracle ranking/nDCG and negative-answer accuracy are N/A; the 96 answers have no retrieval ranking or negative-generation population.", ""]
    (OUT / "README.md").write_text("\n".join(report), encoding="utf-8", newline="\n")
    comp = ["# Matched main C/D versus gold context — diagnostic only", "",
        "Each row compares the same saved questions. Main C/D metrics are read from the completed certified supplementary export; no main labels or scores are recomputed/replaced. Oracle metrics are separate accepted labels. Differences are descriptive and introduce no new hypothesis test, confidence interval or independent test sample.", ""]
    for scope in ("final_test_kosovo", "final_test", "final_test_constitutions", "pilot_development_exploratory", "all_96_diagnostic_descriptive"):
        comp += [f"## {scope} (n={len(scopes[scope])})", "", table(["Metric", "C — main", "D — main", "Gold-context control"],
            [[titles[m], *(rate(comparisons[scope][s], m) for s in ("C", "D", "ORACLE"))] for m in
             ("all_evidence_at_3000", "context_sufficient", "fact_f1", "strict_answer_success", "faithfulness", "citation_precision")]), ""]
    (OUT / "comparison_main_vs_oracle.md").write_text("\n".join(comp), encoding="utf-8", newline="\n")
    notes = ["# Approved oracle context limitations", "", "These source-coverage judgments are approved and preserved. Complete annotated coverage and semantic sufficiency are different measures. No source span, question or primary metric was amended.", ""]
    for item in diagnostics["semantic_context_limitations"]:
        notes += [f"## {item['question_id']} ({item['split']})", ""]
        for unit, label in item["unsupported_context_units"].items():
            notes += [f"- {unit}: {label['reason']}"]
        notes += [""]
    (OUT / "context_limitations.md").write_text("\n".join(notes), encoding="utf-8", newline="\n")
    readable = ["# Saved gold-context answers with adjudicated scores", "", "Prose and emitted IDs are copied unchanged from the saved control archive. These are not new generations. Read [method.md](method.md) for labels and denominators.", ""]
    by_id = {r["oracle_id"]: r for r in rows}
    for p in packets:
        r = by_id[p["oracle_id"]]
        readable += [f"## {p['question_id']} ({p['split']})", "", p["question"], "",
            f"Context sufficient: {r['context_sufficient']}; strict answer: {r['strict_answer_success']}; fact F1: {100*r['fact_f1']:.1f}%; claim grounding: {100*r['faithfulness']:.1f}%.", "",
            *("> " + line if line else ">" for line in p["answer"].splitlines()), "",
            "Emitted citations: " + ", ".join(f"`{x}`" for x in p["emitted_citations"]), ""]
    (OUT / "answers_with_scores.md").write_text("\n".join(readable), encoding="utf-8", newline="\n")
    (OUT / "method.md").write_text("\n".join([
        "# Oracle diagnostic method v1", "",
        "The control uses the original 96 saved gold-context generations, not new model execution. Source/model/prompt settings and all source intervals are reverified against the locked control archive. Exact labels are bound by oracle_binding to the full raw control record, frozen inventory and approved 239-unit final sidecar plus 78 pilot/development units.", "",
        "This control-specific scorer implements the frozen evaluator's answerable fact/qualification/claim/citation definitions and reuses its harmonic/label validation/aggregate functions. It accepts the oracle schema directly; it does not fabricate a D run, retrieval stages or main-run binding. Compatibility is tested against all 288 adjudicated main B-D answerable responses. The frozen evaluation_core.py is unchanged and its hash is recorded.", "",
        "Strict success requires all mandatory facts correct, every qualification satisfied, every material claim source-correct, an answered response and valid generated JSON. Grounded success also requires every claim supported by the supplied E passages. Context sufficiency checks all fact/qualification units, independently of prose. Only correct earns atomic credit. No partial label or automatic semantic judge is used.", "",
        "Fact F1 combines source-correct material-claim precision with required-fact recall. Macro is a mean of question F1; micro pools claims/facts before combining. Incorrect, not_established and context-unsupported claims are separate. Citation groups are AND witnesses; separate groups are alternatives. Every emitted ID, including malformed ones and E labels in prose, is assessed. Invalid IDs cannot support a claim; they are never silently normalized.", "",
        "All three newly reviewed batches are source-based proposals accepted by the thesis author, not an independent annotation pass. One answer/context pair transfers exact approved prose/source witnesses, and four inherit source judgments with separately reviewed oracle-context fields. Proofs and original source reasons remain in the label state. The 24 negative requests are N/A; rank metrics and negative accuracy are not zero.", "",
        "Main C/D comparisons use the same question IDs and fixed completed exports. They are descriptive diagnostics, not new primary tests or independent replications. Oracle performance is not a guaranteed maximum; approved evidence coverage, semantic sufficiency and successful answer synthesis differ. Any later system improvement needs a separately declared experiment.", "",
        "Reproduce: `derived/.venv/Scripts/python.exe derived/compute_oracle_diagnostic.py`. The script refuses to replace changed published artifacts. All original main/final/repeat artifacts and frozen inputs are checked before and after publication.", "",
    ]), encoding="utf-8", newline="\n")
    check_protected(preserved)
    for name in sorted(PROGRESS):
        path = ROOT / name
        target = OUT / "input_snapshots" / path.name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(path.read_bytes())
    status = load(ORACLE / "current_status_v1.json")
    status.update(oracle_aggregate_published=True, remaining_batch_sizes={}, next="integrate_thesis_results_and_archive_reproducibility",
                  diagnostic_results="derived/benchmark/oracle_diagnostic_v1/README.md")
    write_json(ORACLE / "current_status_v1.json", status)
    (ORACLE / "current_status_v1.md").write_text("\n".join([
        "# Current oracle review status", "", "**All 96/96 oracle answer/context pairs are adjudicated and scored.** Batches 01, 02 and 03 are closed. No oracle review batch or generation remains.", "",
        "The [separate gold-context diagnostic](../oracle_diagnostic_v1/README.md) reports pilot (16), development (16), final-test (64), Kosovo (52) and constitution (12) populations, plus descriptive combined results. [Saved answers with scores](../oracle_diagnostic_v1/answers_with_scores.md) and [matched C/D diagnostic comparisons](../oracle_diagnostic_v1/comparison_main_vs_oracle.md) are available.", "",
        "All main-120, final-test and repeat results, raw generations, source texts, gold and system locks are unchanged. The remaining project work is thesis integration and the final reproducibility/archive handoff, not further question labeling or model execution.", "",
    ]), encoding="utf-8", newline="\n")
    outputs = {p.relative_to(OUT).as_posix(): sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "validation.json"}
    validation = {"status": "complete", "adjudicated_answers": 96, "adjudicated_contexts": 96, "negative_requests_not_applicable": 24,
        "scope_counts": expected, "new_generations": 0, "main_results_changed": False, "new_independent_questions": 0,
        "input_files_sha256": preserved, "output_files_sha256": outputs, "oracle_state_sha256": sha(STATE.read_bytes()),
        "frozen_evaluator_sha256": sha((ROOT / "derived/evaluation_core.py").read_bytes())}
    write_json(OUT / "validation.json", validation)
    print({"answers": 96, "context_sufficient": sum(r["context_sufficient"] for r in rows), "strict_success": sum(r["strict_answer_success"] for r in rows),
           "final_test_fact_f1": summaries["final_test"]["fact_f1"], "context_limitations": len(diagnostics["semantic_context_limitations"]), "new_generations": 0})


if __name__ == "__main__":
    run()
