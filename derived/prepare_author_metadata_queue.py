"""Generate a source-focused author review queue without changing decisions."""
from __future__ import annotations

import argparse
import csv
import io
import json

from candidate_pipeline import ART, HERE

CANDIDATES = HERE / "review" / "candidates.json"
PILOT = HERE / "benchmark" / "pilot_question_drafts.json"
DEVELOPMENT = HERE / "benchmark" / "development_question_drafts.json"
OUTPUT = HERE / "review" / "author_metadata_queue.csv"


def generate() -> bytes:
    records = json.loads(CANDIDATES.read_text(encoding="utf-8"))["records"]
    manifest = {row["id"]: row for row in json.loads(
        (ART / "source_manifest.json").read_text(encoding="utf-8"))}
    question_uses = {}
    for split, path in (("pilot", PILOT), ("development", DEVELOPMENT)):
        for q in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            doc_ids = q.get("source_doc_ids") or ([q["case_id"]] if q.get("case_id") else [])
            for doc_id in doc_ids:
                question_uses.setdefault(manifest[doc_id]["path"], set()).add(split)
    rows = []
    for rec in records:
        review = rec["review"]
        if review["decision"] != "include":
            continue
        path = rec["path"]
        uses = question_uses.get(path, set())
        notes = " | ".join(filter(None, (
            review["source"].get("note", ""), review["dates"].get("evidence", ""),
            review["translation"].get("evidence", ""),
            review["text_quality"].get("note", ""),
            review["legal_content"].get("note", ""))))
        rows.append({
            "priority": ("question_source" if uses else "remaining_source"),
            "path": path,
            "kind": rec["kind"],
            "question_splits": "+".join(sorted(uses)),
            "identifiers_checked": str(bool(review["identifiers_checked"])).lower(),
            "source_provenance_method": review["source"].get("provenance_method", "pending"),
            "source_provenance_checked": str(bool(review["source"]["checked"])).lower(),
            "decision_date_recorded": review["dates"].get("decision_date") or "",
            "publication_date_recorded": review["dates"].get("publication_date") or "",
            "publication_unknown_reason": review["dates"].get("publication_unknown_reason") or "",
            "first_page_header_status": (review["dates"].get("source_date_evidence") or {}).get("header_status") or "",
            "constitution_revision_label": review["dates"].get("revision_label") or "",
            "amendments_through": review["dates"].get("amendments_through") or "",
            "amendments_unknown_reason": review["dates"].get("amendments_unknown_reason") or "",
            "effective_date_recorded": review["dates"].get("effective_date") or "",
            "effective_unknown_reason": review["dates"].get("effective_unknown_reason") or "",
            "pdf_generated_as_printed": (review["dates"].get("front_matter_evidence") or {}).get("pdf_generated_as_printed") or "",
            "dates_or_version_checked": str(bool(review["dates"]["checked"])).lower(),
            "translation_checked": str(bool(review["translation"]["checked"])).lower(),
            "text_quality_checked": str(bool(review["text_quality"]["checked"])).lower(),
            "legal_content_checked": str(bool(review["legal_content"]["checked"])).lower(),
            "existing_review_notes": notes,
        })
    if len(rows) != 66:
        raise RuntimeError("Author queue must cover all 66 included sources")
    rows.sort(key=lambda row: (row["priority"] != "question_source", row["kind"], row["path"]))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != payload:
            raise SystemExit("Author metadata queue differs; regenerate before review")
    else:
        OUTPUT.write_bytes(payload)
    print(json.dumps({"included_sources": 66, "checked": args.check,
                      "path": str(OUTPUT)}))
