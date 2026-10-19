"""Reproduce a narrow case-reference screen for unanswerable pilot drafts.

A missing reference cannot establish that a question is unanswerable. Human
adjudication of the frozen corpus is still required.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3

from candidate_pipeline import ART, HERE

QUESTIONS = HERE / "benchmark" / "pilot_question_drafts.json"
OUTPUT = HERE / "benchmark" / "unanswerable_reference_screen.json"


def generate() -> bytes:
    payload = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    if payload["corpus_hash"] != build["corpus_hash"]:
        raise RuntimeError("Question and candidate corpus fingerprints differ")
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        chunks = db.execute("SELECT id,doc_id,page,text FROM chunks").fetchall()
    finally:
        db.close()
    rows = []
    for question in payload["questions"]:
        if question["answerable"] is not False:
            continue
        match = re.fullmatch(r"case_ki0*(\d+)_(\d{2})", question["case_id"])
        if match is None:
            raise RuntimeError("Unanswerable draft has unexpected case ID")
        case_number, year = match.groups()
        pattern = re.compile(r"\bKI\s*0*" + str(int(case_number)) +
                             r"\s*[/\-]\s*" + year + r"\b", re.I)
        hits = [{"doc_id": doc_id, "page": page, "chunk_id": chunk_id}
                for chunk_id, doc_id, page, text in chunks if pattern.search(text)]
        rows.append({"question_id": question["id"], "case_id": question["case_id"],
                     "reference_hits": hits,
                     "other_document_hits": [hit for hit in hits
                                             if hit["doc_id"] != question["case_id"]],
                     "adjudication": "pending_full_corpus_human_review"})
    result = {"scope": "pilot_unanswerable_case_reference_screen_v1",
              "status": "reference_screen_only_not_unanswerability_certification",
              "corpus_hash": build["corpus_hash"], "chunks_scanned": len(chunks),
              "questions": rows}
    return (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != payload:
            raise SystemExit("Reference screen differs; regenerate and review")
    else:
        OUTPUT.write_bytes(payload)
    report = json.loads(payload)
    print(json.dumps({"questions": len(report["questions"]),
                      "chunks_scanned": report["chunks_scanned"],
                      "checked": args.check}))
