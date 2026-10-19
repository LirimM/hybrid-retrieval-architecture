"""Check source links and development-only status of pilot question drafts."""
from __future__ import annotations

import json
import sqlite3

import transfer_pilot_semantics as transfer
import validate_candidate_semantics as manual_semantics
from candidate_pipeline import ART, HERE

QUESTIONS = HERE / "benchmark" / "pilot_question_drafts.json"


def validate(data: dict) -> dict:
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
    questions = data.get("questions")
    if not isinstance(questions, list) or len(questions) > 20:
        raise RuntimeError("Pilot draft count is invalid")
    ids = set()
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in questions:
            qid = row.get("id")
            if (not isinstance(qid, str) or qid in ids or
                    row.get("track") != "kosovo" or row.get("answerable") is not True or
                    row.get("category") not in {"direct_factual", "linked_case_provision",
                                                "cross_case", "attribution_and_outcome"} or
                    row.get("review_status") != "draft_source_anchor_checked" or
                    not isinstance(row.get("question"), str) or not row["question"].endswith("?") or
                    not row.get("expected_atomic_facts") or not row.get("required_qualifications") or
                    not row.get("source_assessment_ids") or not row.get("acceptable_evidence_sets")):
                raise RuntimeError(f"Pilot question metadata incomplete: {qid}")
            ids.add(qid)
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
    return {"draft_questions": len(questions), "kosovo": sum(row["track"] == "kosovo" for row in questions),
            "comparative": 0, "unanswerable": 0, "frozen_gold": False}


if __name__ == "__main__":
    print(json.dumps(validate(json.loads(QUESTIONS.read_text(encoding="utf-8"))), indent=2))
