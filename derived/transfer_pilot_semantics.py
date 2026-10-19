"""Relocate reviewed pilot assessment anchors into the full candidate index.

This preserves pilot review provenance; it does not review the other judgments or
admit these records to a final full-corpus semantic graph.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3

from pypdf import PdfReader

from candidate_pipeline import ART, HERE, ROOT, sha

ANNOTATIONS = HERE / "graph_annotations.json"
PILOT = HERE / "pilot_freeze.json"
OUTPUT = HERE / "review" / "candidate_semantic_seed.json"


def generate() -> bytes:
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in manifest}
    pilot = {row["path"]: row for row in json.loads(PILOT.read_text(encoding="utf-8"))["records"]}
    annotations = json.loads(ANNOTATIONS.read_text(encoding="utf-8"))
    if annotations.get("scope") != "source_checked_development_pilot_v1":
        raise RuntimeError("Unexpected pilot annotation scope")
    enriched = []
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in annotations["assessments"]:
            if row.get("review_status") != "source_checked" or row.get("attribution") != "court_finding":
                raise RuntimeError(f"Pilot assessment is not source checked: {row.get('id')}")
            rec = by_id.get(row["case_id"])
            if not rec or rec["kind"] != "judgment" or rec["path"] not in pilot or \
               rec["sha256"] != pilot[rec["path"]]["sha256"] or \
               sha((ROOT / rec["path"]).read_bytes()) != rec["sha256"]:
                raise RuntimeError(f"Pilot and candidate source identity differs: {row['id']}")
            canonical = (ROOT / rec["canonical_text_path"]).read_text(encoding="utf-8")
            if sha((ROOT / rec["canonical_text_path"]).read_bytes()) != rec["canonical_text_sha256"]:
                raise RuntimeError(f"Candidate adjusted text differs: {row['id']}")
            pattern = re.compile(r"\s+".join(map(re.escape, row["anchor"].split())), re.I)
            rows = db.execute("SELECT id,start,end,text FROM chunks WHERE doc_id=? AND page=?",
                              (rec["id"], row["page"])).fetchall()
            matched = [chunk for chunk in rows if pattern.search(chunk[3])]
            if len(matched) != 1:
                raise RuntimeError(f"Expected one candidate support chunk for {row['id']}; got {len(matched)}")
            chunk_id, start, end, text = matched[0]
            if canonical[start:end] != text or canonical.count("\f", 0, start) + 1 != row["page"]:
                raise RuntimeError(f"Candidate chunk offset or page differs: {row['id']}")
            original_page = PdfReader(str(ROOT / rec["path"])).pages[row["page"] - 1].extract_text() or ""
            if not pattern.search(original_page):
                raise RuntimeError(f"Pilot anchor absent from original PDF page: {row['id']}")
            enriched.append({**row, "source_path": rec["path"], "source_sha256": rec["sha256"],
                             "candidate_support": {"chunk_id": chunk_id, "doc_id": rec["id"],
                                                   "page": row["page"], "start": start, "end": end}})
    finally:
        db.close()
    if len(enriched) != 8 or len({row["id"] for row in enriched}) != 8:
        raise RuntimeError("Expected eight distinct reviewed pilot assessments")
    result = {"scope": "candidate_semantic_development_seed_v1",
              "status": "pilot_review_relocated_not_final_full_cohort_graph",
              "corpus_hash": info["corpus_hash"], "collection": info["collection"],
              "source_manifest_sha256": sha(manifest_path.read_bytes()),
              "pilot_freeze_sha256": sha(PILOT.read_bytes()),
              "pilot_annotations_sha256": sha(ANNOTATIONS.read_bytes()),
              "assessments": enriched}
    return (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if OUTPUT.read_bytes() != payload:
            raise RuntimeError("Candidate semantic seed differs from current pilot and index")
        print("Eight pilot assessments match current candidate source spans")
    else:
        OUTPUT.write_bytes(payload)
        print(json.dumps({"assessments": 8, "output": str(OUTPUT)}, indent=2))
