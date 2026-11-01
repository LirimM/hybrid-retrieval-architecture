"""Validate draft development questions against the candidate source texts.

This checks provenance and planned split, not answer quality or unanswerability.
The draft file is outside the searchable index and is not frozen gold.
"""
from __future__ import annotations

import json
import re
import sqlite3
from hashlib import sha256

from pypdf import PdfReader

from candidate_pipeline import ART, HERE, ROOT, extract_pages

QUESTIONS = HERE / "benchmark" / "development_question_drafts.json"
PILOT = HERE / "benchmark" / "pilot_question_drafts.json"


def compact(value: str) -> str:
    return "".join(value.split()).casefold()


def validate(payload: dict) -> dict:
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
    documents = {row["id"]: row for row in manifest}
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))["questions"]
    pilot_cases = {row["case_id"] for row in pilot if row["case_id"]}
    pilot_comparative_docs = {doc for row in pilot if row["track"] == "comparative"
                              for doc in row["source_doc_ids"]}
    if (payload.get("scope") != "development_question_drafts_v1" or
            payload.get("status") != "drafts_not_frozen_gold" or
            payload.get("corpus_hash") != build["corpus_hash"] or
            payload.get("collection") != build["collection"] or
            payload.get("planned_development") !=
            {"kosovo": 16, "comparative": 4, "unanswerable": 4} or
            not isinstance(payload.get("questions"), list) or
            len(payload["questions"]) != 20):
        raise RuntimeError("Development draft split or corpus identity differs")
    if any("benchmark/" in row["path"].replace("\\", "/") for row in manifest):
        raise RuntimeError("Benchmark file appeared in the searchable manifest")

    ids = set()
    original_pages = {}
    canonical_cache = {}
    counts = {"kosovo": 0, "comparative": 0, "corpus_relative_negative_reviewed": 0,
              "evidence_spans_checked": 0}
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in payload["questions"]:
            qid = row.get("id")
            track = row.get("track")
            if (not isinstance(qid, str) or qid in ids or
                    not re.fullmatch(r"dev_(kosovo_\d{3}|comparative_\d{3})", qid) or
                    track not in {"kosovo", "comparative"} or
                    not qid.startswith("dev_" + track + "_") or
                    row.get("category") not in {"direct_factual", "linked_case_provision",
                                                "cross_case", "cross_document",
                                                "attribution_and_outcome",
                                                "corpus_relative_unanswerable"} or
                    not isinstance(row.get("question"), str) or
                    not row["question"].endswith("?") or
                    not isinstance(row.get("required_qualifications"), list) or
                    not row["required_qualifications"] or
                    not isinstance(row.get("source_case_ids"), list) or
                    not isinstance(row.get("source_doc_ids"), list) or
                    len(row["source_doc_ids"]) != len(set(row["source_doc_ids"])) or
                    len(row["source_case_ids"]) != len(set(row["source_case_ids"]))):
                raise RuntimeError(f"Question metadata incomplete: {qid}")
            ids.add(qid)
            counts[track] += 1
            if row["answerable"] is False:
                review = row.get("unanswerability_review", {})
                case_ids = row["source_case_ids"]
                if (track != "kosovo" or row["category"] != "corpus_relative_unanswerable" or
                        row.get("review_status") != "draft_corpus_relative_negative_reviewed_not_gold" or
                        row.get("expected_atomic_facts") != [] or
                        row.get("source_evidence") != [] or
                        row.get("acceptable_evidence_sets") != [] or
                        len(case_ids) != 1 or row["source_doc_ids"] != case_ids or
                        case_ids[0] in pilot_cases or
                        review.get("status") != "corpus_relative_reviewed_not_gold" or
                        not review.get("audit_reference") or
                        not review.get("search_queries") or
                        not review.get("source_anchor_chunks") or
                        not review.get("reason")):
                    raise RuntimeError(f"Negative draft review metadata differs: {qid}")
                for chunk_id in review["source_anchor_chunks"]:
                    found = db.execute("SELECT doc_id FROM chunks WHERE id=?", (chunk_id,)).fetchone()
                    if found is None or found[0] != case_ids[0]:
                        raise RuntimeError(f"Negative draft anchor differs: {qid}")
                counts["corpus_relative_negative_reviewed"] += 1
                continue

            evidence = row.get("source_evidence")
            if (row.get("answerable") is not True or
                    row.get("review_status") != "draft_source_span_checked_not_gold" or
                    not isinstance(row.get("expected_atomic_facts"), list) or
                    not row["expected_atomic_facts"] or
                    not isinstance(evidence, list) or not evidence or
                    not isinstance(row.get("acceptable_evidence_sets"), list) or
                    len(row["acceptable_evidence_sets"]) != 1):
                raise RuntimeError(f"Answerable draft incomplete: {qid}")
            evidence_doc_ids = set()
            evidence_chunk_ids = set()
            for item in evidence:
                doc = documents.get(item.get("doc_id"))
                if (doc is None or doc["kind"] !=
                        ("judgment" if track == "kosovo" else "constitution") or
                        doc["sha256"] != item.get("source_sha256")):
                    raise RuntimeError(f"Source identity differs: {qid}")
                doc_id = doc["id"]
                if doc_id not in canonical_cache:
                    source_path = ROOT / doc["path"]
                    text_path = ROOT / doc["canonical_text_path"]
                    if (sha256(source_path.read_bytes()).hexdigest() != doc["sha256"] or
                            sha256(text_path.read_bytes()).hexdigest() !=
                            doc["canonical_text_sha256"]):
                        raise RuntimeError(f"Source hash differs: {qid}")
                    canonical_cache[doc_id] = text_path.read_text(encoding="utf-8")
                    if doc["kind"] == "judgment":
                        original_pages[doc_id] = [page.extract_text() or "" for page in
                                                  PdfReader(str(source_path)).pages]
                    else:
                        original_pages[doc_id] = extract_pages(doc.copy())
                canonical = canonical_cache[doc_id]
                page, start, end = item.get("page"), item.get("quote_start"), item.get("quote_end")
                quote = item.get("quote")
                if (not all(type(n) is int for n in (page, start, end)) or
                        not isinstance(quote, str) or not quote or
                        not 1 <= page <= len(original_pages[doc_id]) or
                        not 0 <= start < end <= len(canonical) or
                        canonical[start:end] != quote or
                        canonical.count("\f", 0, start) + 1 != page or
                        canonical.count("\f", 0, end - 1) + 1 != page):
                    raise RuntimeError(f"Source quote location differs: {qid}")
                chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                                   (item.get("chunk_id"),)).fetchone()
                if (chunk is None or chunk[0] != doc_id or chunk[1] != page or
                        not chunk[2] <= start < end <= chunk[3] or
                        canonical[chunk[2]:chunk[3]] != chunk[4] or
                        compact(quote) not in compact(original_pages[doc_id][page - 1])):
                    raise RuntimeError(f"Source evidence differs: {qid}")
                evidence_doc_ids.add(doc_id)
                evidence_chunk_ids.add(item["chunk_id"])
                counts["evidence_spans_checked"] += 1
            if (set(row["source_doc_ids"]) != evidence_doc_ids or
                    set(row["source_case_ids"]) !=
                    {doc for doc in evidence_doc_ids if doc.startswith("case_")} or
                    set(row["acceptable_evidence_sets"][0]) != evidence_chunk_ids or
                    len(row["acceptable_evidence_sets"][0]) != len(evidence_chunk_ids) or
                    (track == "kosovo" and set(row["source_case_ids"]) & pilot_cases) or
                    (track == "comparative" and evidence_doc_ids & pilot_comparative_docs)):
                raise RuntimeError(f"Evidence set or split differs: {qid}")
    finally:
        db.close()
    if (counts["kosovo"], counts["comparative"], counts["corpus_relative_negative_reviewed"]) != (16, 4, 4):
        raise RuntimeError("Development draft quotas differ")
    return {"draft_questions": 20, **counts, "frozen_gold": False}


if __name__ == "__main__":
    print(json.dumps(validate(json.loads(QUESTIONS.read_text(encoding="utf-8"))), indent=2))
