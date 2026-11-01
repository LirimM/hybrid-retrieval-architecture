"""Freeze the final 40 author-approved records and pin the 120-item inventory."""
from __future__ import annotations

import argparse
import copy
import json
import re
from collections import Counter

import apply_pilot_development_gold_review as reviewed
import freeze_final_test_gold as final_test
from freeze_final_test_gold import (ROOT, BENCH, canonical, csv_bytes, digest,
                                    json_bytes, read_json, text_bytes, write_immutable)
from pipeline import TOKEN


INPUT = BENCH / "review_inputs/pilot_development_gold_author_2026-11-01"
CONFIRMATION = INPUT / "final_revision_confirmation.json"
GOLD = BENCH / "pilot_development_gold.json"
FREEZE = BENCH / "pilot_development_gold_freeze.json"
LEDGER = BENCH / "pilot_development_gold_final_author_decisions.csv"
RUBRIC = BENCH / "pilot_development_scoring_rubric_v1.md"
REPORT = BENCH / "pilot_development_gold_status.md"
INVENTORY = BENCH / "benchmark_gold_120_manifest.json"


def confirm_records(payload: dict, confirmation: dict) -> list[dict]:
    if (confirmation.get("review_hash") != payload["review_hash"] or
            set(confirmation.get("decisions", {})) != reviewed.REVISED or
            any(row.get("decision") != "accept" or not row.get("reason") or not row.get("pdf_verification")
                for row in confirmation["decisions"].values())):
        raise ValueError("Final author confirmation must accept the two exact reviewed revisions")
    records = copy.deepcopy(payload["records"])
    if Counter(row["author_gold_decision"] for row in records) != {"accept": 38, "revise": 2}:
        raise ValueError("Expected the reviewed 38-accept/two-revision baseline")
    for row in records:
        qid = row["question_id"]
        if qid in reviewed.REVISED:
            accepted = confirmation["decisions"][qid]
            if not accepted.get("atomic_facts") or not accepted.get("required_qualifications"):
                raise ValueError(f"Final confirmation lacks facts or scope: {qid}")
            row["atomic_facts"] = copy.deepcopy(accepted["atomic_facts"])
            row["required_qualifications"] = list(accepted["required_qualifications"])
            row["author_gold_reason"] = accepted["reason"]
            row["author_gold_decision"] = "accept"
        elif row["author_gold_decision"] != "accept":
            raise ValueError(f"An unrelated record remains unresolved: {qid}")
    by_id = {row["question_id"]: row for row in records}
    trademark, property_case = by_id["dev_kosovo_003"], by_id["dev_kosovo_005"]
    if (len(trademark["atomic_facts"]) != 1 or
            not all(term in " ".join(trademark["required_qualifications"]).casefold()
                    for term in ("neither revoked", "nor cancelled")) or
            len(property_case["atomic_facts"]) != 3 or
            "which constitutional rights" not in property_case["question"] or
            not all(term in " ".join(atom["text"] for atom in property_case["atomic_facts"])
                    for term in ("KPCC/D/R/123/2011", "7 September 2011", "Article 31", "Article 46"))):
        raise ValueError("Final confirmation does not preserve the approved two-record substance")
    return records


def prepare() -> tuple[dict, dict]:
    # Validate both source chains before creating new frozen artifacts.
    final_outputs, _ = final_test.prepare()
    write_immutable(final_outputs, check=True)
    review_outputs, _ = reviewed.prepare()
    write_immutable(review_outputs, check=True)
    review_path = reviewed.OUT / "pilot_development_gold_reviewed_40.json"
    prior = json.loads(review_outputs[review_path])
    confirmation = read_json(CONFIRMATION)
    accepted = confirm_records(prior, confirmation)
    final_gold = json.loads(final_outputs[final_test.GOLD])
    docs = {doc["id"]: doc for doc in final_gold["source_documents"]}
    texts = {doc_id: (ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")
             for doc_id, doc in docs.items()}
    span_counts = Counter()

    def freeze_span(span: dict, kind: str) -> dict:
        doc = docs[span["doc_id"]]
        text, start, end = texts[doc["id"]], span["start"], span["end"]
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(text):
            raise ValueError(f"Approved source interval is invalid: {doc['id']}")
        pages = list(range(text.count("\f", 0, start) + 1, text.count("\f", 0, end - 1) + 2))
        if (span["source_path"] != doc["path"] or
                span["source_sha256"] != doc["sha256"] or
                span["adjusted_text_path"] != doc["canonical_text_path"] or
                span["adjusted_text_file_sha256"] != doc["canonical_text_sha256"] or
                span["normalized_text_sha256"] != doc["normalized_text_sha256"] or
                digest(text[start:end].encode()) != span["quote_sha256"] or
                pages != span["pdf_pages"]):
            raise ValueError(f"Approved gold source span differs: {doc['id']} [{start},{end})")
        span_counts[kind] += 1
        return {key: span[key] for key in ("doc_id", "source_path", "source_sha256",
                "adjusted_text_path", "adjusted_text_file_sha256", "normalized_text_sha256",
                "start", "end", "pdf_pages", "quote_sha256")}

    questions, ledger, set_sizes = [], [], []
    for row in accepted:
        qid = row["question_id"]
        question = {key: row[key] for key in ("question_id", "split", "category", "query_style",
                    "question", "answerable", "source_document_ids", "primary_case_families",
                    "atomic_facts", "required_qualifications")}
        question.update({"author_decision": "accept", "ambiguity_status": "accepted_with_required_qualifications",
                         "expected_answer_facts": "; ".join(atom["text"] for atom in row["atomic_facts"])
                         if row["answerable"] else None,
                         "precisely_missing_fact": row.get("precisely_missing_fact"),
                         "complete_evidence_sets": []})
        for evidence in row["complete_evidence_sets"]:
            spans = [freeze_span(span, "answerable") for span in evidence["spans"]]
            tokens = sum(len(TOKEN.findall(texts[span["doc_id"]][span["start"]:span["end"]])) for span in spans)
            if not spans or len(spans) > 8 or tokens > 3000:
                raise ValueError(f"Frozen complete set exceeds common packing limits: {qid}")
            set_sizes.append((len(spans), tokens))
            question["complete_evidence_sets"].append({"set_id": evidence["set_id"],
                                                       "packing_token_estimate": tokens, "spans": spans})
        if row["answerable"]:
            if not row["atomic_facts"] or not question["complete_evidence_sets"]:
                raise ValueError(f"Answerable record lacks approved facts/evidence: {qid}")
        else:
            if row["atomic_facts"] or question["complete_evidence_sets"]:
                raise ValueError(f"Negative record has answer-fact atoms: {qid}")
            question["negative_provenance_spans"] = [freeze_span(span, "negative_premise")
                                                       for span in row["negative_provenance_spans"]]
            audit = row["negative_adjudication"]
            if audit["semantic_gold_approval"] != "accepted_corpus_relative_only":
                raise ValueError(f"Negative scope is not approved: {qid}")
            searches = []
            for search in audit["lexical_queries"]:
                regex = re.compile(search["pattern"], re.IGNORECASE)
                hits = {doc_id: len(regex.findall(text)) for doc_id, text in texts.items() if regex.search(text)}
                if hits != search["occurrences_by_doc_id"]:
                    raise ValueError(f"Negative query hit sets differ: {qid}")
                searches.append(copy.deepcopy(search))
            question["negative_adjudication"] = {
                "scope": "requested fact not established by the frozen 66-document corpus",
                "expected_response": "State that the precise requested fact is not established by the indexed sources.",
                "provenance_role": "premise only; no claim of real-world nonexistence",
                "source_based_reason": row["author_gold_reason"],
                "documents_searched": 66, "lexical_searches": searches,
            }
        questions.append(question)
        ledger.append({"question_id": qid, "split": row["split"], "decision": "accept",
                       "reason": row["author_gold_reason"],
                       "scope": "source_qualified_answerable" if row["answerable"] else "frozen_66_corpus_only"})
    if (len(questions) != 40 or Counter(q["split"] for q in questions) != {"pilot": 20, "development": 20} or
            sum(q["answerable"] for q in questions) != 32 or len(set_sizes) != 32 or
            span_counts != {"answerable": 87, "negative_premise": 8} or
            sum(len(q["atomic_facts"]) for q in questions) != 78):
        raise ValueError("Final pilot/development gold inventory differs from reviewed counts")
    old_rubric = review_outputs[reviewed.OUT / "scoring_rubric.md"].decode("utf-8")
    rubric = "\n".join(
        "Status: approved and frozen with the 40 pilot/development gold records."
        if line.startswith("Status:") else line for line in old_rubric.split("\n"))
    ledger_bytes = csv_bytes(ledger)
    payload = {
        "schema": "pilot_development_gold_v1", "status": "frozen_author_accepted",
        "scope": "question_text_atomic_facts_qualifications_evidence_and_corpus_relative_answerability",
        "corpus_hash": final_gold["corpus_hash"], "source_corpus_freeze_hash": final_gold["source_corpus_freeze_hash"],
        "vector_content_freeze_hash": final_gold["vector_content_freeze_hash"],
        "graph_freeze_hash": final_gold["graph_freeze_hash"],
        "evaluation_protocol_text_sha256": final_gold["evaluation_protocol_text_sha256"],
        "author_decision_ledger_text_sha256": digest(ledger_bytes), "scoring_rubric_text_sha256": digest(rubric.encode()),
        "offset_semantics": final_gold["offset_semantics"],
        "evidence_set_semantics": final_gold["evidence_set_semantics"],
        "packing_budget": final_gold["packing_budget"],
        "counts": {"questions": 40, "pilot": 20, "development": 20, "answerable": 32,
                   "corpus_relative_negatives": 8, "complete_evidence_sets": 32,
                   "answerable_spans": 87, "negative_provenance_spans": 8, "mandatory_fact_atoms": 78},
        "source_documents": final_gold["source_documents"], "questions": questions,
    }
    payload["gold_hash"] = digest(canonical(payload))
    gold_bytes = json_bytes(payload)
    freeze = {
        "schema": "pilot_development_gold_freeze_v1", "status": "frozen",
        "gold_file": GOLD.name, "gold_hash": payload["gold_hash"], "gold_file_text_sha256": digest(gold_bytes),
        "text_hash_semantics": "UTF-8 after universal newline normalization",
        "author_decision_ledger_text_sha256": digest(ledger_bytes),
        "scoring_rubric_text_sha256": digest(rubric.encode()), "review_hash": prior["review_hash"],
        "final_test_gold_hash": final_gold["gold_hash"], "counts": payload["counts"],
        "inputs_text_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): digest(text_bytes(path))
                               for path in (CONFIRMATION, review_path, reviewed.INPUT / "import_manifest.json",
                                            reviewed.OUT / "span_review_checks.csv", BENCH / "final_test_gold_freeze.json")},
    }
    freeze["freeze_hash"] = digest(canonical(freeze))
    all_questions = final_gold["questions"] + questions
    if len(all_questions) != 120 or len({q["question_id"] for q in all_questions}) != 120:
        raise ValueError("Combined gold must contain exactly 120 unique question IDs")
    inventory = {
        "schema": "benchmark_gold_inventory_v1", "status": "120_author_accepted_reference_evidence_records_frozen",
        "corpus_hash": payload["corpus_hash"], "graph_freeze_hash": payload["graph_freeze_hash"],
        "source_corpus_freeze_hash": payload["source_corpus_freeze_hash"],
        "evaluation_protocol_text_sha256": payload["evaluation_protocol_text_sha256"],
        "gold_artifacts": [
            {"file": final_test.GOLD.name, "freeze_file": final_test.FREEZE.name, "gold_hash": final_gold["gold_hash"]},
            {"file": GOLD.name, "freeze_file": FREEZE.name, "gold_hash": payload["gold_hash"]},
        ],
        "counts": {"questions": 120, "pilot": 20, "development": 20, "final_test": 80,
                   "answerable": 96, "corpus_relative_negatives": 24,
                   "complete_evidence_sets": 108, "answerable_spans": 242, "negative_provenance_spans": 35},
        "question_ids_by_split": {split: [q["question_id"] for q in all_questions if q["split"] == split]
                                  for split in ("pilot", "development", "final_test")},
    }
    inventory["inventory_hash"] = digest(canonical(inventory))
    report = f"""# Pilot/development gold status

**40/40 author accepted and frozen. The combined benchmark now has 120/120 frozen reference/evidence records.** The pilot/development snapshot contains 32 answerable questions, eight corpus-relative negatives, 32 complete E1 sets, 87 answerable spans, eight negative premise spans, and 78 approved fact atoms.

Gold hash: `{payload['gold_hash']}`

The final author confirmation resolves dev_kosovo_003 to one Article 46 outcome, retaining that the registration was neither revoked nor cancelled. It accepts dev_kosovo_005's plural rights question, the dated KPCC decision, Articles 31 and 46, final/binding status, named implementing institutions, and the distinction between an order and actual compliance. All other 38 records preserve their accepted question/fact/qualification content.

Use `pilot_development_gold_final_author_decisions.csv`, `pilot_development_gold.json`, and `pilot_development_gold_freeze.json` for current status. The earlier 38-accept/two-revise ledger and confirmation template remain historical source-review snapshots. The approved 40-item rubric is in `pilot_development_scoring_rubric_v1.md`.

The 80 final-test gold records retain hash `{final_gold['gold_hash']}`. `benchmark_gold_120_manifest.json` pins both gold artifacts and the 20/20/80 split membership: 96 answerable questions and 24 corpus-relative negatives. All complete sets remain within the common packing budget (pilot/development max {max(spans for spans, _ in set_sizes)} spans and {max(tokens for _, tokens in set_sizes)} estimated tokens).

Verify with `derived/.venv/Scripts/python.exe derived/freeze_pilot_development_gold.py check`. A differing freeze is never overwritten. Reference/evidence gold is complete; evaluator implementation, final-test atomic scoring units/rubric, configuration lock, and common A–D runs remain. This freeze does not generate model answers or final accuracy results.
"""
    return {LEDGER: ledger_bytes, GOLD: gold_bytes, FREEZE: json_bytes(freeze), RUBRIC: rubric.encode(),
            INVENTORY: json_bytes(inventory), REPORT: report.encode()}, {
        **payload["counts"], "combined_questions": 120, "gold_hash": payload["gold_hash"],
        "freeze_hash": freeze["freeze_hash"], "inventory_hash": inventory["inventory_hash"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("status", "freeze", "check"))
    args = parser.parse_args()
    outputs, summary = prepare()
    if args.command != "status":
        write_immutable(outputs, check=args.command == "check")
    print(json.dumps({"command": args.command, **summary}, indent=2))


if __name__ == "__main__":
    main()
