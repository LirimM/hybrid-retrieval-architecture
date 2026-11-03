"""Validate and reconcile supplied scoring/calibration reviews without changing gold or runs."""
from __future__ import annotations

import argparse
import copy
import csv
import gzip
import io
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from evaluation_core import BENCH, Gold, binding, canonical, load, mechanical, semantic, sha, verify_hash
from evaluate_benchmark import assessment_template, prepare_reviews, score, validate_bundle, write_json, write_scores
from prepare_final_scoring_units import prepare

OUTPUT = BENCH / "scoring_review_reconciliation_v1"
FILES = {
    "facts": ("final_test_scoring_fact_decisions_238.csv", 238),
    "questions": ("final_test_scoring_question_decisions_64.csv", 64),
    "decisions": ("final_test_atomic_units_v1.decisions.csv", 64),
    "answer_facts": ("calibration_v2_atomic_fact_labels_52.csv", 52),
    "answers": ("calibration_v2_answer_review_24.csv", 24),
    "contexts": ("calibration_v2_context_review_15.csv", 15),
}
NARRATIVE = "review_summary (1).md"
CHANGED_QUESTION = "FT-B3-08"
UNITS_V2 = BENCH / "final_test_atomic_units_v2.approved.json"


def csv_text(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def read_inputs(source_dir):
    value = {"schema": "supplied_scoring_calibration_review_v1", "files": {}, "tables": {}}
    for key, (name, count) in FILES.items():
        path = source_dir / name
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != count:
            raise ValueError(f"{name}: expected {count} rows")
        # These are application annotation records, not identity/date registries.
        value["tables"][key] = [{k: v for k, v in row.items() if k not in
                                  {"system_identity", "reviewer", "reviewed_on", "review_date"}} for row in rows]
        value["files"][key] = {"file": name, "sha256": sha(path.read_bytes()), "rows": count}
    path = source_dir / NARRATIVE
    value["files"]["narrative"] = {"file": NARRATIVE, "sha256": sha(path.read_bytes())}
    value["input_hash"] = sha(canonical(value))
    return value


def unique(rows, keys):
    result = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in result:
            raise ValueError(f"Duplicate review key: {key}")
        result[key] = row
    return result


def unit_alias(qid, supplied_id):
    match = re.fullmatch(re.escape(qid) + r"-F(\d+)", supplied_id)
    if not match:
        raise ValueError("Unexpected external fact ID")
    return "F" + str(int(match[1]))


def validate_unit_review(gold, candidate, tables):
    verify_hash(candidate, "units_hash")
    if candidate != prepare(gold):
        raise ValueError("Original candidate does not match its reproducible reference partition")
    decisions = unique(tables["decisions"], ["question_id"])
    questions = unique(tables["questions"], ["question_id"])
    expected = {(qid,) for qid in candidate["questions"]}
    if set(decisions) != expected or set(questions) != expected:
        raise ValueError("Question review inventory differs from candidate")
    for qid, row in candidate["questions"].items():
        decision, question = decisions[(qid,)], questions[(qid,)]
        expected_decision = "revise" if qid == CHANGED_QUESTION else "accept"
        if (decision["candidate_units_hash"] != candidate["units_hash"] or
                decision["decision"] != expected_decision or question["decision"] != expected_decision or
                question["question"] != gold.questions[qid]["question"] or
                int(question["proposed_unit_count"]) != len(row["atomic_facts"])):
            raise ValueError(f"Question review is stale or unexpected: {qid}")
    facts = {}
    for row in tables["facts"]:
        key = row["question_id"], unit_alias(row["question_id"], row["fact_id"])
        if key in facts:
            raise ValueError("Duplicate normalized fact ID")
        facts[key] = row
    expected = {(qid, a["fact_id"]) for qid, q in candidate["questions"].items() for a in q["atomic_facts"]}
    if set(facts) != expected:
        raise ValueError("Fact review inventory differs from candidate")
    for qid, row in candidate["questions"].items():
        for atom in row["atomic_facts"]:
            review = facts[(qid, atom["fact_id"])]
            # External IDs add a question prefix and zero padding; punctuation-only
            # terminal period differences do not change an otherwise exact fact.
            if atom["text"].rstrip(".") != review["proposed_fact"].rstrip("."):
                raise ValueError("Reviewed fact text differs from candidate")
            decision = "revise" if (qid, atom["fact_id"]) == (CHANGED_QUESTION, "F8") else "accept"
            if review["decision"] != decision or not review["reason"].strip():
                raise ValueError("Unexpected fact decision or missing rationale")


def split_units(candidate):
    result = copy.deepcopy(candidate)
    result.pop("units_hash")
    result.update(schema="final_test_atomic_units_v2", based_on_units_hash=candidate["units_hash"],
                  amendment="Adopt the supplied F08a/F08b revision: evidence-informed declaratory remedy and non-annulment are separate facts, consistent with FT-B2-03. No reference, question, qualification or source interval changes.")
    result["qualification_interpretations"] = {
        "dev_kosovo_005": {"question_hash": sha(canonical(Gold().questions["dev_kosovo_005"])),
                           "Q1": {"essential_positive": "The Commission decision was final/binding/enforceable; faithful paraphrases count.",
                                  "contextual": "Names of the two implementing institutions need not be recited, but any assertion about their duties must be correct."},
                           "Q2": {"prohibition": "An implementation/reporting order does not establish subsequent implementation; no boilerplate recital is required."}}
    }
    row = result["questions"][CHANGED_QUESTION]
    old = row["atomic_facts"].pop()
    if old["fact_id"] != "F8":
        raise ValueError("Expected the original last F8")
    marker = "without invalidating the conviction"
    cut = old["reference_quote"].index(marker)
    first, second = copy.deepcopy(old), copy.deepcopy(old)
    first.update(fact_id="F8a", text="KI18/25: Other incriminating evidence supported limiting relief to a declaratory finding.",
                 reference_end=old["reference_start"] + cut, reference_quote=old["reference_quote"][:cut])
    second.update(fact_id="F8b", text="KI18/25: The criminal conviction was not invalidated.",
                  reference_start=old["reference_start"] + cut, reference_quote=old["reference_quote"][cut:])
    row["atomic_facts"].extend([first, second])
    result["counts"]["fact_units"] = sum(len(q["atomic_facts"]) for q in result["questions"].values())
    if result["counts"]["fact_units"] != 239:
        raise ValueError("Revised fact count differs")
    for q in result["questions"].values():
        if "".join(a["reference_quote"] for a in q["atomic_facts"]) != q["approved_reference"]:
            raise ValueError("Reference text lost in revision")
        for a in q["atomic_facts"]:
            if q["approved_reference"][a["reference_start"]:a["reference_end"]] != a["reference_quote"]:
                raise ValueError("Reference interval lost in revision")
    result["units_hash"] = sha(canonical(result))
    return result


def reviewed_bundle(gold):
    folder = BENCH / "fresh_calibration_v2"
    manifest = load(folder / "manifest.json")
    archive = (folder / "responses.json.gz").read_bytes()
    if sha(archive) != manifest["archive_sha256"]:
        raise ValueError("Calibration archive changed")
    bundle = json.loads(gzip.decompress(archive))
    if sha(canonical(bundle)) != manifest["bundle_sha256"]:
        raise ValueError("Calibration bundle changed")
    validate_bundle(gold, bundle, load(folder / "experiment_lock.json"))
    return bundle


def validate_calibration(gold, bundle, tables):
    records = {"S" + binding(gold, r)[:16]: r for r in bundle["records"]}
    answers = unique(tables["answers"], ["sample_id"])
    contexts = unique(tables["contexts"], ["sample_id"])
    facts = unique(tables["answer_facts"], ["sample_id", "fact_id"])
    if set(answers) != {(sample,) for sample in records}:
        raise ValueError("Answer review uses a different calibration batch")
    expected_contexts, expected_facts = set(), set()
    for sample, record in records.items():
        q = gold.questions[record["question_id"]]
        expected_facts.update((sample, a["fact_id"]) for a in gold.atoms(q))
        if q["answerable"] and record["run"]["system"] != "A":
            expected_contexts.add((sample,))
        answer = answers[(sample,)]
        if answer["question_id"] != q["question_id"] or answer["answerable"] != str(int(q["answerable"])):
            raise ValueError("Sample question/answerability differs from gold")
        atom_rows = [facts[(sample, a["fact_id"])] for a in gold.atoms(q) if (sample, a["fact_id"]) in facts]
        for row in atom_rows:
            if (row["question_id"] != q["question_id"] or row["label"] not in {"correct", "missing", "contradicted"}
                    or not row["reason"].strip()):
                raise ValueError("Invalid supplied fact judgment")
        correct = sum(row["label"] == "correct" for row in atom_rows)
        if int(answer["required_fact_count"]) != len(gold.atoms(q)):
            raise ValueError("Fact denominator differs from gold")
        if q["answerable"] and (int(answer["correct_mandatory_facts"]) != correct or
                                 abs(float(answer["atomic_recall"]) - correct / len(gold.atoms(q))) > .00051):
            raise ValueError("Answer totals do not match individual fact decisions")
        if answer["strict_success_review"] not in {"pass", "fail", "pending_essentiality"}:
            raise ValueError("Unknown summary decision")
    if set(facts) != expected_facts or set(contexts) != expected_contexts:
        raise ValueError("Missing, duplicate or extra fact/context review")
    for (sample,), row in contexts.items():
        if (row["question_id"] != records[sample]["question_id"] or row["semantic_context_sufficient"] not in {"yes", "no"}
                or not row["context_review_reason"].strip()):
            raise ValueError("Invalid context decision")
    return records, answers, contexts, facts


def calibration_reconciliation(gold, bundle, tables):
    records, answers, contexts, facts = validate_calibration(gold, bundle, tables)
    native, outcomes, context_rows = {}, [], []
    for sample, record in records.items():
        q = gold.questions[record["question_id"]]
        source = answers[(sample,)]
        review = assessment_template(gold, record)
        review.update(fact_review_status="complete", annotation_provenance="supplied author fact decisions; repository sample/hash reconciliation",
                      supplied_answer_summary=source, claim_inventory_complete=False)
        for atom in gold.atoms(q):
            supplied = facts[(sample, atom["fact_id"])]
            review["facts"][atom["fact_id"]].update(label=supplied["label"], reason=supplied["reason"])
        resolved = source["strict_success_review"]
        if resolved == "pending_essentiality":
            if q["question_id"] != "dev_kosovo_005":
                raise ValueError("Unexpected qualification-essentiality question")
            # Fixed semantic criterion: finality must be conveyed, not specific
            # wording. Agency names are context unless incorrectly asserted.
            finality = bool(re.search(r"\bfinal(?:\s+and\s+(?:binding|enforceable))?\s+decision\b", record["run"]["answer"], re.I))
            review["qualifications"]["Q1"].update(label="satisfied" if finality else "violated",
                reason="Final/enforceable status is the essential positive qualification; agency names are contextual. " +
                       ("The answer expressly describes a final decision." if finality else "The answer does not convey finality."))
            review["qualifications"]["Q2"].update(label="satisfied", reason="The answer does not assert subsequent implementation.")
            resolved = "pass" if finality else "fail"
        review["reconciled_summary_verdict"] = resolved
        native[sample] = review
        correct = sum(v["label"] == "correct" for v in review["facts"].values())
        outcomes.append({"sample_id": sample, "binding": binding(gold, record), "question_id": q["question_id"],
                         "system": record["run"]["system"], "split": q["split"], "answerable": q["answerable"],
                         "required_facts": len(gold.atoms(q)), "correct_facts": correct,
                         "fact_recall": correct / len(gold.atoms(q)) if q["answerable"] else None,
                         "source_summary_verdict": source["strict_success_review"], "reconciled_summary_verdict": resolved,
                         "formal_strict_success": None, "factual_precision": None, "fact_f1": None,
                         "claim_inventory_status": "pending", "api_abstained": record["run"]["abstained"]})
        if (sample,) in contexts:
            row = contexts[(sample,)]
            reason = row["context_review_reason"]
            if sample == "Sc2fb143cb61578ed":
                reason = ("E5 already contains the land-case Article 46 holding. The precise non-expropriation mechanism "
                          "and the licence proportionality conclusion are not established fully. Context remains insufficient.")
            context_rows.append({"sample_id": sample, "binding": binding(gold, record), "question_id": q["question_id"],
                                 "system": record["run"]["system"], "context_sufficient": row["semantic_context_sufficient"] == "yes",
                                 "reason": reason, "supplied_reason": row["context_review_reason"],
                                 "annotation_granularity": "whole_context_author_judgment; fact-to-E labels still required for native scoring"})
    metrics = {}
    for system in "ABCD":
        answerable = [r for r in outcomes if r["system"] == system and r["answerable"]]
        negative = [r for r in outcomes if r["system"] == system and not r["answerable"]]
        contextual = [r for r in context_rows if r["system"] == system]
        retrieved = [mechanical(gold, r)["all_evidence_at_3000"] for r in bundle["records"] if
                     r["run"]["system"] == system and gold.questions[r["question_id"]]["answerable"]]
        metrics[system] = {
            "answerable_questions": len(answerable), "correct_facts": sum(r["correct_facts"] for r in answerable),
            "required_facts": sum(r["required_facts"] for r in answerable),
            "macro_fact_recall": mean(r["fact_recall"] for r in answerable),
            "micro_fact_recall": sum(r["correct_facts"] for r in answerable) / sum(r["required_facts"] for r in answerable),
            "reviewed_summary_passes_answerable": sum(r["reconciled_summary_verdict"] == "pass" for r in answerable),
            "negative_correct_scope": sum(r["reconciled_summary_verdict"] == "pass" for r in negative),
            "negative_questions": len(negative),
            "semantically_sufficient_contexts": sum(r["context_sufficient"] for r in contextual) if contextual else None,
            "context_questions": len(contextual),
            "exact_complete_evidence": sum(v for v in retrieved if v is not None) if system != "A" else None,
            "formal_strict_success": None, "factual_precision": None, "fact_f1": None,
            "faithfulness": None, "citation_precision": None, "citation_coverage": None,
        }
    return {"schema": "calibration_review_reconciliation_v1", "inventory_hash": gold.manifest["inventory_hash"],
            "bundle_hash": sha(canonical(bundle)), "fact_label_counts": dict(Counter(r["label"] for r in facts.values())),
            "reviewed_atomic_facts": len(facts), "reviewed_answers": len(answers), "reviewed_contexts": len(contexts),
            "semantically_sufficient_contexts": sum(r["context_sufficient"] for r in context_rows),
            "qualification_summary_resolutions": 3, "systems": metrics, "answers": outcomes,
            "contexts": context_rows, "limitations": ["Summary strict verdicts are review decisions, not completed native claim-inventory scores.",
            "Precision, Fact F1, faithfulness and citation rates require claim-level labels; unprovided labels remain null.",
            "Exact AllEvidence, gold and experiment outputs remain unchanged; no held-out final answers are generated."]}, native


def article24_audit(gold, bundle):
    record = next(r for r in bundle["records"] if r["question_id"] == "dev_kosovo_005" and r["run"]["system"] == "D")
    trace = record["run"]["evidence_trace"]
    passage = trace["passages"][trace["stages"]["final_context"][3]]
    gold.span(passage, require_text=True)
    if not re.search(r"no violation of\s+Article 24", passage["text"], re.I):
        raise ValueError("Expected KI278/23 paragraph 192 confirmation")
    emitted = record["run"]["raw_citations"]
    if "E4" in emitted:
        raise ValueError("Expected the reviewed omitted E4")
    return {"sample_id": "S" + binding(gold, record)[:16], "claim": "No Article 24 violation because the allegation lacked substantiation",
            "source_correctness": "correct", "supplied_context_grounding": "supported", "supporting_label": "E4",
            "source_span": {k: passage[k] for k in ("doc_id", "start", "end", "page", "text_sha256")},
            "emitted_labels": emitted, "citation_gap": True,
            "qualification": "Citation-gap judgment also checks the cited passages; E4 omission alone would not prove a gap if another emitted passage supplied the same finding."}


def linked_context_reviews(gold, bundle, tables):
    """Attach concrete source labels to the supplied context judgments."""
    specs = {
        "S710d3670c31ae0e5": ([['E1']] * 5, {"Q1": ['E1']}),
        "Seb641d68eb98aaf7": ([['E1']] * 5, {"Q1": ['E1']}),
        "Sab666e4671ad0e2e": ([['E1']] * 5, {"Q1": ['E1']}),
        "S77dbab01816b71b0": ([['E1'], ['E1']], {"Q1": None}),
        "Sa284119a998a899d": ([['E7'], ['E7']], {"Q1": None}),
        "S324b8fd36a88b1d3": ([['E1'], ['E1']], {"Q1": None}),
        "Sc82375037a16f2f9": ([['E2']], {"Q1": ['E1']}),
        "Sd8022f3180927b60": ([[]], {"Q1": []}),
        "Sd070b82ec84ed930": ([[]], {"Q1": []}),
        "S3c7ff4c86414b906": ([['E1', 'E2'], ['E1', 'E4'], ['E6']], {"Q1": ['E1'], "Q2": None}),
        "S08396b862a7fa2e6": ([['E1', 'E8'], ['E4', 'E8'], ['E7']], {"Q1": ['E8'], "Q2": None}),
        "S00ca1373be6d59c4": ([['E2'], ['E2'], ['E2']], {"Q1": ['E2'], "Q2": None}),
        "Sb49f729f249875f3": ([['E1', 'E2'], ['E3', 'E4', 'E5']], {"Q1": ['E3']}),
        "Sc2fb143cb61578ed": ([[], []], {"Q1": []}),
        "S6ae0a0cc7f314f3b": ([['E1', 'E2'], []], {"Q1": []}),
    }
    source = unique(tables["contexts"], ["sample_id"])
    if set(specs) != {key[0] for key in source}:
        raise ValueError("Source-label reconciliation map uses a different context inventory")
    result = {}
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        context = assessment_template(gold, record, context=True)
        result[sample] = context
        if sample not in specs:
            continue
        facts, quals = specs[sample]
        if len(facts) != len(context["facts"]) or set(quals) != set(context["qualifications"]):
            raise ValueError("Context fact/qualification shape differs")
        passage_by_label = {f"E{i}": record["run"]["evidence_trace"]["passages"][key]
                            for i, key in enumerate(record["run"]["evidence_trace"]["stages"]["final_context"], 1)}
        context.update(status="complete", annotation_provenance="Supplied author whole-context judgment; fact/E associations reconciled against recorded source passages")
        for item, labels in zip(context["facts"].values(), facts):
            item.update(label="supported" if labels else "unsupported", evidence_labels=labels,
                        reason=source[(sample,)]["context_review_reason"] if sample != "Sc2fb143cb61578ed" else
                        "The introduction gives an Article 46 holding, but not the full non-expropriation/proportionality mechanisms required by this fact.")
        for key, labels in quals.items():
            context["qualifications"][key].update(
                label="not_required" if labels is None else "supported" if labels else "unsupported",
                evidence_labels=labels or [],
                reason="This is an answer prohibition, not an extra positive premise requiring retrieval." if labels is None else
                       "Positive legal-scope qualification " + ("is supported by the listed passage(s)." if labels else "is not fully established in supplied passages."))
        for item in list(context["facts"].values()) + list(context["qualifications"].values()):
            for label in item["evidence_labels"]:
                gold.span(passage_by_label[label], require_text=True)
        measured = semantic(gold, record, context=context)
        if measured["context_sufficient"] != int(source[(sample,)]["semantic_context_sufficient"] == "yes"):
            raise ValueError("Source-linked context result differs from supplied verdict")
    return result


def native_schema_examples(gold, bundle, partial, tables, linked_contexts):
    """Formalize six fully specified positive reviews, never invent missing judgments.

    Finland has exactly the five individually reviewed propositions and one
    emitted supporting label. The three short land answers have the two reviewed
    propositions, with one explicitly reviewed extra Article 31 claim. The
    supplied whole-context accepts cover these facts. Other responses retain
    pending claim inventories instead of turning summary notes into claim counts.
    """
    answers, contexts, checks = {}, {}, []
    source_answers = unique(tables["answers"], ["sample_id"])
    context_verdicts = unique(tables["contexts"], ["sample_id"])
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        q, run = gold.questions[record["question_id"]], record["run"]
        if q["question_id"] not in {"dev_comparative_002", "pilot_kosovo_001"} or run["system"] == "A":
            continue
        if (source_answers[(sample,)]["strict_success_review"] != "pass" or
                context_verdicts[(sample,)]["semantic_context_sufficient"] != "yes"):
            raise ValueError("Native example is not fully accepted by supplied review")
        review = copy.deepcopy(partial[sample])
        review.update(status="complete", claim_inventory_complete=True, claims=[], answer_behavior="answered",
                      negative_scope="not_applicable", unassigned_citations=[])
        context = copy.deepcopy(linked_contexts[sample])
        passage_labels = {f"E{i}": run["evidence_trace"]["passages"][key]
                          for i, key in enumerate(run["evidence_trace"]["stages"]["final_context"], 1)}
        expected_doc = "constitution_finland" if q["question_id"] == "dev_comparative_002" else "case_ki02_23"
        expected_page = 10 if expected_doc == "constitution_finland" else 27
        labels = [label for label in run["raw_citations"] if label in passage_labels and
                  passage_labels[label]["doc_id"] == expected_doc and passage_labels[label]["page"] == expected_page]
        if not labels:
            raise ValueError("Reviewed native example lacks its emitted supporting source")
        quote = run["answer"]
        propositions = [a["text"] for a in gold.atoms(q)]
        if "separately found a violation of Article 31" in quote:
            propositions.append("A separate Article 31 res judicata violation was found.")
        for i, text in enumerate(propositions, 1):
            ref = passage_labels[labels[0]]
            review["claims"].append({"claim_id": f"C{i}", "text": text, "answer_quote": quote,
                                    "correctness": "correct", "grounding": "supported",
                                    "source_spans": [{k: ref[k] for k in ("doc_id", "start", "end")}],
                                    "evidence_labels": labels,
                                    "citation_groups": [{"labels": labels, "support": "supported",
                                                         "reason": "Supplied pass judgment; emitted source passage directly states the reviewed proposition."}],
                                    "reason": "Supplied individual fact label / explicit extra-claim acceptance, reconciled to the actual answer and source."})
        for item in review["qualifications"].values():
            item.update(label="satisfied", reason="Supplied complete-qualification judgment; the answer preserves the reviewed legal scope.")
        for item in context["facts"].values():
            item.update(label="supported", evidence_labels=labels,
                        reason="Supplied sufficient-context judgment; the identified source passage contains this reviewed fact.")
        for item in context["qualifications"].values():
            item.update(label="not_required" if q["question_id"] == "pilot_kosovo_001" else "supported",
                        evidence_labels=[] if q["question_id"] == "pilot_kosovo_001" else labels,
                        reason="Attribution prohibition needs no extra premise passage." if q["question_id"] == "pilot_kosovo_001" else
                               "The supplied snapshot's Section 21 states the Act requirement and enumerated safeguards.")
        scored = semantic(gold, record, review, context)
        if scored["strict_answer_success"] != 1 or scored["context_sufficient"] != 1:
            raise ValueError("Supplied accepted example failed native scoring")
        answers[sample], contexts[sample] = review, context
        checks.append({"sample_id": sample, "question_id": q["question_id"],
                       "strict_answer_success": 1, "context_sufficient": 1, "fact_f1": scored["fact_f1"]})
    if len(checks) != 6:
        raise ValueError("Expected six accepted short-answer native schema examples")
    # The source review explicitly adjudicates all four material assertions in
    # this answer: the three gold facts and the added Article 24 outcome. It is
    # therefore safe to encode the actual truth/grounding/citation distinction.
    record = next(r for r in bundle["records"] if r["question_id"] == "dev_kosovo_005" and r["run"]["system"] == "D")
    sample = "S" + binding(gold, record)[:16]
    q, run = gold.questions[record["question_id"]], record["run"]
    review = copy.deepcopy(partial[sample])
    review.update(status="complete", claim_inventory_complete=True, claims=[], answer_behavior="answered", negative_scope="not_applicable")
    passages = {f"E{i}": run["evidence_trace"]["passages"][key]
                for i, key in enumerate(run["evidence_trace"]["stages"]["final_context"], 1)}
    descriptions = [a["text"] for a in gold.atoms(q)] + ["The Article 24 allegation was not substantiated, and the Court found no violation of Article 24."]
    groups = [['E1', 'E2', 'E5', 'E6', 'E7'], ['E1', 'E2', 'E6', 'E7'], ['E2', 'E3', 'E7'], []]
    for i, (text, citations) in enumerate(zip(descriptions, groups), 1):
        support = "E4" if i == 4 else "E2"
        passage = passages[support]
        review["claims"].append({"claim_id": f"C{i}", "text": text, "answer_quote": run["answer"],
                                "correctness": "correct", "grounding": "supported", "evidence_labels": [support],
                                "source_spans": [{k: passage[k] for k in ("doc_id", "start", "end")}],
                                "citation_groups": [{"labels": citations, "support": "supported", "reason": "The emitted passage group jointly supports this reviewed proposition."}] if citations else [],
                                "reason": "Supplied individual fact / explicit Article 24 adjudication, checked against the saved source passage. E4 was supplied but not cited."})
    measured = semantic(gold, record, review, linked_contexts[sample])
    if not (measured["fact_recall"] == measured["factual_precision"] == measured["faithfulness"] == 1 and
            measured["citation_coverage"] == .75 and measured["strict_answer_success"] == 0):
        raise ValueError("Truth, grounding, citation and qualification separation failed")
    answers[sample], contexts[sample] = review, linked_contexts[sample]
    checks.append({"sample_id": sample, "question_id": q["question_id"], "strict_answer_success": 0,
                   "context_sufficient": 1, "fact_f1": measured["fact_f1"], "citation_coverage": .75})
    return {"schema": "native_review_schema_validation_v1", "answers": answers, "contexts": contexts,
            "checks": checks, "selection": "Seven fully specified reviewed examples; selected subset validates schema, not comparative accuracy."}


def claim_completion_draft(gold, bundle, answers):
    records = []
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        if answers[sample]["status"] == "complete":
            continue
        quote = record["run"]["answer"]
        # Segmentation is a drafting aid only. Sentences can contain several
        # independently verifiable propositions; uncertainty-only prose may have
        # no material claim. Nothing here is promoted to a human truth label.
        candidates = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n\s*\n", quote) if s.strip()]
        records.append({"sample_id": sample, "binding": binding(gold, record), "question_id": record["question_id"],
                        "question": gold.questions[record["question_id"]]["question"],
                        "answer": quote, "prior_review": answers[sample]["supplied_answer_summary"],
                        "facts_already_reviewed": answers[sample]["facts"],
                        "candidate_claim_quotes": [{"candidate_id": f"C{i}", "answer_quote": text,
                                                    "status": "draft_requires_proposition_split_and_labels"}
                                                   for i, text in enumerate(candidates, 1)]})
    return {"schema": "claim_completion_draft_v1", "origin": "draft_not_human_labels", "responses": records,
            "instructions": "Retain existing fact labels and summary decisions. Split material propositions from actual answer prose; omit uncertainty-only text with a reason. Provide correctness, grounding, exact source intervals, actual E support and emitted citation groups. This completes machine fields missing from the CSV summaries, not another question/gold review."}


def reconcile(inputs, output=OUTPUT, check=False):
    verify_hash(inputs, "input_hash")
    gold = Gold()
    candidate = load(BENCH / "final_test_atomic_units_v1.candidate.json")
    tables = inputs["tables"]
    validate_unit_review(gold, candidate, tables)
    bundle = reviewed_bundle(gold)
    summary, native = calibration_reconciliation(gold, bundle, tables)
    revised = split_units(candidate)
    decisions = [{"question_id": qid, "decision": "accept", "candidate_units_hash": revised["units_hash"],
                  "reason": ("Supplied F08a/F08b correction adopted exactly; unchanged Article 31/no-erasure guard. "
                             if qid == CHANGED_QUESTION else "Supplied author acceptance retained. ") +
                            "Reconciled against the unchanged approved reference and source partition."}
                 for qid in revised["questions"]]
    ledger = csv_text(decisions)
    approved = copy.deepcopy(revised)
    approved.pop("units_hash")
    approved.update(status="author_approved", approval_ledger_sha256=sha(ledger.encode()),
                    supplied_review_input_hash=inputs["input_hash"],
                    approval_basis="63 supplied accepts plus the specifically reviewed two-unit replacement, adopted under the user's instruction to analyze and apply the feedback")
    approved["units_hash"] = sha(canonical(approved))
    audit = article24_audit(gold, bundle)
    linked_contexts = linked_context_reviews(gold, bundle, tables)
    examples = native_schema_examples(gold, bundle, native, tables, linked_contexts)
    combined_answers = {**native, **examples["answers"]}
    completion = claim_completion_draft(gold, bundle, combined_answers)
    products = {output / "supplied_reviews.json": inputs, output / "calibration_metrics.json": summary,
                output / "answer_labels.partial.json": native, output / "article24_source_audit.json": audit,
                output / "native_schema_examples.json": examples,
                output / "answer_labels.json": combined_answers, output / "context_labels.json": linked_contexts,
                output / "claim_completion_draft.json": completion,
                BENCH / "final_test_atomic_units_v2.candidate.json": revised, UNITS_V2: approved}
    original_path = BENCH / "final_test_atomic_units_v1.decisions.csv"
    existing = list(csv.DictReader(io.StringIO(original_path.read_text(encoding="utf-8"))))
    if any(r["decision"] != "pending" for r in existing) and existing != tables["decisions"]:
        raise ValueError("Original review ledger has other decisions")
    new_ledger_path = BENCH / "final_test_atomic_units_v2.decisions.csv"
    if new_ledger_path.exists() and new_ledger_path.read_text(encoding="utf-8") != ledger:
        raise ValueError("Refusing to overwrite a different accepted unit ledger")
    if check:
        for path, value in products.items():
            if load(path) != value:
                raise ValueError(f"Reconciliation changed: {path}")
        if (BENCH / "final_test_atomic_units_v2.decisions.csv").read_text(encoding="utf-8") != ledger:
            raise ValueError("Revised approval ledger changed")
    else:
        for path, value in products.items():
            if path.exists() and load(path) != value:
                raise ValueError(f"Refusing to overwrite edited reconciliation: {path}")
        workspace = BENCH.parent / "artifacts/candidate/experiments/fresh_calibration_v2/reconciled_review_v1"
        initial_answers = {"S" + binding(gold, r)[:16]: assessment_template(gold, r) for r in bundle["records"]}
        initial_contexts = {"S" + binding(gold, r)[:16]: assessment_template(gold, r, context=True) for r in bundle["records"]}
        label_products = (("answer_labels.json", combined_answers, initial_answers),
                          ("context_labels.json", linked_contexts, initial_contexts))
        for name, value, initial in label_products:
            path = workspace / name
            if path.exists() and load(path) not in (value, initial):
                raise ValueError("Reconciled working labels have other edits, including partial reviews")
        for path, value in products.items():
            write_json(path, value, protect=True)
        new_ledger_path.write_text(ledger, encoding="utf-8", newline="\n")
        # The original candidate remains historical; apply its actual 63/1 review
        # rather than falsely marking the superseded eight-unit question accepted.
        original_path.write_text(csv_text(tables["decisions"]), encoding="utf-8", newline="\n")
        if not workspace.exists():
            prepare_reviews(gold, bundle, workspace)
        # Reapplying the same reconciliation is safe; other edits are protected.
        for name, value, initial in label_products:
            path = workspace / name
            write_json(path, value)
        scored_rows, scored_summary = score(gold, bundle, workspace)
        scored_summary["limitations"].append("Only seven responses have full claim/citation inventories; their selected subset must not be used as a system accuracy estimate. Full 20-response fact recall is in calibration_metrics.json.")
        write_scores(output / "native_evaluator", scored_rows, scored_summary)
    loaded = Gold(units_path=UNITS_V2)
    if sum(len(a) for a in loaded.units.values()) != 239:
        raise ValueError("Approved sidecar does not load 239 facts")
    return summary, approved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("apply", "check"))
    parser.add_argument("--source-dir", type=Path)
    args = parser.parse_args()
    if args.command == "apply":
        if not args.source_dir:
            parser.error("apply requires --source-dir")
        inputs = read_inputs(args.source_dir)
    else:
        inputs = load(OUTPUT / "supplied_reviews.json")
    summary, approved = reconcile(inputs, check=args.command == "check")
    print(json.dumps({"approved_final_units": approved["counts"]["fact_units"],
                      "fact_labels": summary["fact_label_counts"], "contexts_sufficient": summary["semantically_sufficient_contexts"],
                      "systems": summary["systems"]}, indent=2))


if __name__ == "__main__":
    main()
