"""Check source links and development-only status of pilot question drafts."""
from __future__ import annotations

import json
import argparse
import re
import sqlite3
from hashlib import sha256

import transfer_pilot_semantics as transfer
import validate_candidate_semantics as manual_semantics
from candidate_pipeline import ART, HERE, extract_pages
from pipeline import ROOT

QUESTIONS = HERE / "benchmark" / "pilot_question_drafts.json"


def validate(data: dict, check_original_pdfs: bool = False) -> dict:
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    if (data.get("scope") != "pilot_question_drafts_v1" or
            data.get("status") != "development_drafts_not_frozen_gold" or
            data.get("corpus_hash") != build["corpus_hash"] or
            data.get("collection") != build["collection"] or
            data.get("planned_pilot") != {"kosovo": 16, "comparative": 4, "unanswerable": 4}):
        raise RuntimeError("Pilot question set is not tied to the candidate development corpus")
    seed_payload = transfer.generate()
    if transfer.OUTPUT.read_bytes() != seed_payload:
        raise RuntimeError("Pilot source anchors changed")
    manual_rows, _ = manual_semantics.load()
    assessments = {row["id"]: row for row in
                   [*json.loads(seed_payload)["assessments"], *manual_rows]}
    documents = {row["id"]: row for row in json.loads(
        (ART / "source_manifest.json").read_text(encoding="utf-8"))}
    original_pages = {}
    questions = data.get("questions")
    if not isinstance(questions, list) or len(questions) > 20:
        raise RuntimeError("Pilot draft count is invalid")
    ids = set()
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in questions:
            qid = row.get("id")
            if (not isinstance(qid, str) or qid in ids or
                    row.get("track") not in {"kosovo", "comparative"} or
                    row.get("category") not in {"direct_factual", "linked_case_provision",
                                                "cross_case", "cross_document", "attribution_and_outcome"} or
                    not isinstance(row.get("question"), str) or not row["question"].endswith("?") or
                    not isinstance(row.get("required_qualifications"), list) or
                    not row["required_qualifications"]):
                raise RuntimeError(f"Pilot question metadata incomplete: {qid}")
            ids.add(qid)
            if row.get("answerable") is False:
                review = row.get("unanswerability_review", {})
                if (row["track"] != "kosovo" or
                        row.get("review_status") != "draft_corpus_relative_negative_reviewed_not_gold" or
                        row.get("expected_atomic_facts") != [] or
                        row.get("source_assessment_ids") != [] or
                        row.get("acceptable_evidence_sets") != [] or
                        review.get("status") != "corpus_relative_reviewed_not_gold" or
                        not review.get("audit_reference") or
                        not review.get("search_queries") or
                        not review.get("source_anchor_chunks") or
                        not review.get("reason")):
                    raise RuntimeError(f"Negative draft review metadata differs: {qid}")
                if row.get("case_id") not in documents or documents[row["case_id"]]["kind"] != "judgment":
                    raise RuntimeError(f"Unanswerable draft case is absent: {qid}")
                for chunk_id in review["source_anchor_chunks"]:
                    found = db.execute("SELECT doc_id FROM chunks WHERE id=?", (chunk_id,)).fetchone()
                    if found is None or found[0] != row["case_id"]:
                        raise RuntimeError(f"Unanswerable source anchor differs: {qid}")
                continue
            if (row.get("answerable") is not True or not row.get("expected_atomic_facts") or
                    not row.get("acceptable_evidence_sets")):
                raise RuntimeError(f"Answerable draft metadata incomplete: {qid}")
            if row["track"] == "comparative":
                if (row.get("review_status") != "draft_pdf_page_checked" or
                        row.get("case_id") is not None or row.get("source_assessment_ids") != [] or
                        not row.get("source_evidence") or not row.get("source_doc_ids")):
                    raise RuntimeError(f"Comparative source metadata incomplete: {qid}")
                evidence_ids = set()
                evidence_docs = set()
                for support in row["source_evidence"]:
                    doc = documents.get(support.get("doc_id"))
                    if doc is None or doc["kind"] != "constitution":
                        raise RuntimeError(f"Comparative source is not a constitution: {qid}")
                    if sha256((ROOT / doc["path"]).read_bytes()).hexdigest() != support.get("source_sha256") or support["source_sha256"] != doc["sha256"]:
                        raise RuntimeError(f"Comparative source hash differs: {qid}")
                    canonical = (ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")
                    if sha256((ROOT / doc["canonical_text_path"]).read_bytes()).hexdigest() != doc["canonical_text_sha256"]:
                        raise RuntimeError(f"Comparative adjusted text hash differs: {qid}")
                    quote = support.get("quote")
                    start, end = support.get("quote_start"), support.get("quote_end")
                    chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                                       (support.get("chunk_id"),)).fetchone()
                    if (not isinstance(quote, str) or not quote or not isinstance(start, int) or
                            not isinstance(end, int) or canonical[start:end] != quote or
                            chunk is None or chunk[0] != doc["id"] or chunk[1] != support.get("page") or
                            not chunk[2] <= start < end <= chunk[3] or quote not in chunk[4]):
                        raise RuntimeError(f"Comparative source span differs: {qid}")
                    if check_original_pdfs:
                        if doc["id"] not in original_pages:
                            original_pages[doc["id"]] = extract_pages(doc.copy())
                        page_text = original_pages[doc["id"]][support["page"] - 1]
                        compact = lambda value: re.sub(r"\s+", " ", value).strip()
                        if compact(quote) not in compact(page_text):
                            raise RuntimeError(f"Comparative original PDF page differs: {qid}")
                    evidence_ids.add(support["chunk_id"])
                    evidence_docs.add(doc["id"])
                if set(row["source_doc_ids"]) != evidence_docs:
                    raise RuntimeError(f"Comparative document scope differs: {qid}")
                if any(not evidence_set or set(evidence_set) != evidence_ids or
                       len(evidence_set) != len(set(evidence_set)) for evidence_set in row["acceptable_evidence_sets"]):
                    raise RuntimeError(f"Comparative evidence set is incomplete: {qid}")
                continue
            if row.get("review_status") != "draft_source_anchor_checked" or not row.get("source_assessment_ids"):
                raise RuntimeError(f"Kosovo source metadata incomplete: {qid}")
            refs = [assessments.get(assessment_id) for assessment_id in row["source_assessment_ids"]]
            if any(ref is None or ref["case_id"] != row["case_id"] for ref in refs):
                raise RuntimeError(f"Pilot question references a different assessment: {qid}")
            supports = {support["chunk_id"]: support for ref in refs
                        for support in [ref["candidate_support"], *ref.get("additional_supports", [])]}
            required = set(supports)
            for evidence_set in row["acceptable_evidence_sets"]:
                if (not evidence_set or not isinstance(evidence_set, list) or
                        len(evidence_set) != len(set(evidence_set)) or
                        set(evidence_set) != required):
                    raise RuntimeError(f"Pilot evidence set is unsupported: {qid}")
                for chunk_id in evidence_set:
                    chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                                       (chunk_id,)).fetchone()
                    support = supports[chunk_id]
                    if chunk is None or chunk[:4] != (
                        row["case_id"], support["page"], support["start"], support["end"]):
                        raise RuntimeError(f"Pilot evidence span differs: {qid}")
    finally:
        db.close()
    counts = {"draft_questions": len(questions),
              "kosovo": sum(row["track"] == "kosovo" for row in questions),
              "comparative": sum(row["track"] == "comparative" for row in questions),
              "corpus_relative_negative_reviewed": sum(row["answerable"] is False for row in questions),
              "frozen_gold": False}
    if (counts["kosovo"] > 16 or counts["comparative"] > 4 or
            counts["corpus_relative_negative_reviewed"] > 4 or
            (len(questions) == 20 and (counts["kosovo"], counts["comparative"],
                                       counts["corpus_relative_negative_reviewed"]) != (16, 4, 4))):
        raise RuntimeError("Pilot draft quotas differ from the plan")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-original-pdfs", action="store_true")
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(QUESTIONS.read_text(encoding="utf-8")),
                              check_original_pdfs=args.check_original_pdfs), indent=2))
