"""Reproducible technical audit of the 40 pilot/development question drafts.

This audit does not adjudicate legal completeness, ambiguity, or negatives.
"""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import io
import json

from candidate_pipeline import ART, HERE, ROOT
import prepare_question_review
import screen_pilot_unanswerable
import verify_development_questions
import verify_pilot_questions
import verify_question_cues
import verify_question_review_decisions

FOLDER = HERE / "benchmark"
OUTPUT = FOLDER / "draft_question_technical_audit.csv"
NEGATIVE_OUTPUT = FOLDER / "draft_negative_alias_screen.json"
PILOT = FOLDER / "pilot_question_drafts.json"
DEVELOPMENT = FOLDER / "development_question_drafts.json"

# Source-specific names and proceeding IDs, intentionally independent of the KG.
# Hits are inspection leads, never proof of answerability or unanswerability.
NEGATIVE_ALIASES = {
    "pilot_kosovo_013": ["AC-I-19-0213"],
    "pilot_kosovo_014": ["Jahir Gashi", "Rev. no. 232/2022"],
    "pilot_kosovo_015": ["Isa Gashi"],
    "pilot_kosovo_016": ["AC-I-23-0613-A0001"],
    "dev_kosovo_013": ["Bukurije Haxhimurati", "Beauty Haxhimurati"],
    "dev_kosovo_014": ["CO COLINA"],
    "dev_kosovo_015": ["KPCC/D/R/123/2011", "Afërdita Nura"],
    "dev_kosovo_016": ["Skënderbeu"],
}


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def prepare() -> tuple[bytes, bytes]:
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))
    development = json.loads(DEVELOPMENT.read_text(encoding="utf-8"))
    verify_pilot_questions.validate(pilot)
    verify_development_questions.validate(development)
    verify_question_cues.check()
    ledger = verify_question_review_decisions.check()
    if ledger["questions"] != 40 or prepare_question_review.OUTPUT.read_bytes() != prepare_question_review.generate():
        raise RuntimeError("Draft review sheet or formal author ledger differs")
    screens = {}
    for split in ("pilot", "development"):
        generated = screen_pilot_unanswerable.generate(split)
        if screen_pilot_unanswerable.FILES[split][1].read_bytes() != generated:
            raise RuntimeError(f"{split} case-reference screen is stale")
        screens.update({row["question_id"]: row for row in json.loads(generated)["questions"]})
    if set(screens) != set(NEGATIVE_ALIASES):
        raise RuntimeError("Negative question inventory differs")

    documents = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
    texts = {}
    for doc in documents:
        path = ROOT / doc["canonical_text_path"]
        data = path.read_bytes()
        if sha256(data).hexdigest() != doc["canonical_text_sha256"]:
            raise RuntimeError(f"Adjusted source hash differs: {doc['id']}")
        texts[doc["id"]] = data.decode("utf-8")

    negatives = []
    for split, payload in (("pilot", pilot), ("development", development)):
        for question in payload["questions"]:
            if question["answerable"]:
                continue
            qid = question["id"]
            target = question.get("case_id") or question["source_case_ids"][0]
            hits = []
            for term in NEGATIVE_ALIASES[qid]:
                needle = term.casefold()
                for doc in documents:
                    if doc["id"] == target:
                        continue
                    content = texts[doc["id"]]
                    position = content.casefold().find(needle)
                    if position < 0:
                        continue
                    snippet = " ".join(content[max(0, position - 100):
                                                position + len(term) + 120].split())
                    hits.append({"doc_id": doc["id"], "term": term,
                                 "page": content.count("\f", 0, position) + 1,
                                 "snippet": snippet})
            negatives.append({"question_id": qid, "split": split, "target_case_id": target,
                              "aliases_searched": NEGATIVE_ALIASES[qid],
                              "other_document_case_reference_hits": screens[qid]["other_document_hits"],
                              "other_document_alias_hits": hits,
                              "adjudication": question["unanswerability_review"]["status"]})
    negative_payload = {"scope": "draft_negative_alias_screen_v1",
                        "status": "inspection_leads_not_unanswerability_certification",
                        "corpus_hash": pilot["corpus_hash"],
                        "documents_scanned": len(documents),
                        "pilot_draft_sha256": sha256(PILOT.read_bytes()).hexdigest(),
                        "development_draft_sha256": sha256(DEVELOPMENT.read_bytes()).hexdigest(),
                        "questions": negatives}

    fieldnames = ["question_id", "split", "track", "category", "query_style",
                  "answerable", "source_pages", "evidence_spans", "technical_result",
                  "review_priority", "next_action", "other_doc_case_refs", "other_doc_alias_hits"]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    negative_by_id = {row["question_id"]: row for row in negatives}
    refs = [*json.loads((HERE / "review/candidate_semantic_seed.json").read_text(encoding="utf-8"))["assessments"],
            *json.loads((HERE / "review/candidate_semantic_annotations.json").read_text(encoding="utf-8"))["assessments"]]
    assessments = {row["id"]: row for row in refs}
    for split, payload in (("pilot", pilot), ("development", development)):
        for question in payload["questions"]:
            qid = question["id"]
            negative = negative_by_id.get(qid)
            if negative:
                result, priority, action = ("corpus_relative_negative_reviewed_not_gold", "medium",
                                            "validate_negative_scoring_and_gold_scope")
            elif qid == "dev_kosovo_004":
                if any("August 2019" in fact for fact in question["expected_atomic_facts"]):
                    result, priority, action = ("source_spans_valid_conflicting_expiry_dates", "critical",
                                                "revise_or_exclude_before_gold")
                else:
                    result, priority, action = ("source_spans_valid_compensation_route", "medium",
                                                "confirm_revised_compensation_facts_without_expiry_date")
            elif question["query_style"] == "fact_described":
                result, priority, action = ("source_spans_valid_uniqueness_unconfirmed", "medium",
                                            "confirm_unique_case_and_gold_facts")
            else:
                result, priority, action = ("source_spans_valid_gold_unconfirmed", "standard",
                                            "confirm_wording_gold_facts_and_qualifications")
            evidence = question.get("source_evidence", [])
            if evidence:
                count = len({item["chunk_id"] for item in evidence})
            else:
                count = len({chunk for group in question.get("acceptable_evidence_sets", []) for chunk in group})
            writer.writerow({"question_id": qid, "split": split, "track": question["track"],
                             "category": question["category"], "query_style": question["query_style"],
                             "answerable": str(question["answerable"]).lower(),
                             "source_pages": prepare_question_review.source_pages(question, assessments),
                             "evidence_spans": count, "technical_result": result,
                             "review_priority": priority, "next_action": action,
                             "other_doc_case_refs": len(negative["other_document_case_reference_hits"]) if negative else "",
                             "other_doc_alias_hits": len(negative["other_document_alias_hits"]) if negative else ""})
    return stream.getvalue().encode("utf-8"), json_bytes(negative_payload)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    audit, negative = prepare()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != audit or \
                not NEGATIVE_OUTPUT.exists() or NEGATIVE_OUTPUT.read_bytes() != negative:
            raise RuntimeError("Question technical audit differs from saved files")
    else:
        OUTPUT.write_bytes(audit)
        NEGATIVE_OUTPUT.write_bytes(negative)
    print(json.dumps({"questions": 40, "negative_questions": 8, "documents_scanned": 66,
                      "checked": args.check}, indent=2))


if __name__ == "__main__":
    main()
