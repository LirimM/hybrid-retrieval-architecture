"""Freeze the reviewed source/text inputs and completed candidate vector index.

This content freeze is deliberately separate from final legal-content, graph,
date/version, and benchmark adjudication. It never changes source PDFs or DBs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import chromadb
import numpy as np

from candidate_pipeline import ART, CANON, HERE, ROOT, load_prepared
from review_workflow import REVIEW, canonical, sources

OUT = HERE / "review" / "vector_corpus_content_manifest.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot() -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    audit = sources()
    review = json.loads(REVIEW.read_text(encoding="utf-8"))["records"]
    by_path = {rec["path"]: rec for rec in review}
    if set(by_path) != set(audit) or len(review) != len(audit):
        errors.append("Review and audited source sets differ")
    selected_paths = set()
    excluded = []
    for rel, rec in by_path.items():
        if rel in audit and (rec["source_sha256"] != audit[rel]["sha256"] or
                             sha(ROOT / rel) != audit[rel]["sha256"]):
            errors.append(f"Reviewed source bytes differ from inventory: {rel}")
        decision = rec["review"]["decision"]
        if decision == "exclude":
            other = rec.get("duplicate_of")
            if other not in audit or audit[other]["sha256"] != rec["source_sha256"]:
                errors.append(f"Excluded duplicate lacks matching retained source: {rel}")
            excluded.append({"path": rel, "source_sha256": rec["source_sha256"],
                             "duplicate_of": rec.get("duplicate_of")})
            continue
        if decision != "include":
            errors.append(f"Selection not reviewed: {rel}")
            continue
        selected_paths.add(rel)
        fields = rec["review"]
        source = fields["source"]
        translation = fields["translation"]
        quality = fields["text_quality"]
        if fields.get("identifiers_checked") is not True or not fields.get("reason") or not fields.get("decision_evidence"):
            errors.append(f"Source identity/selection review incomplete: {rel}")
        if source.get("checked") is not True or source.get("matched_identifiers") is not True or \
           source.get("provenance_method") not in {
               "thesis_author_collection_download_and_filename_check",
               "downloaded_official_pdf_exact_sha256_and_first_page",
               "verified_source_record", "author_named_direct_pdf_and_document_match"}:
            errors.append(f"Source provenance review incomplete: {rel}")
        if translation.get("checked") is not True or not translation.get("status") or not translation.get("evidence"):
            errors.append(f"Translation policy review incomplete: {rel}")
        if quality.get("checked") is not True or not quality.get("sample_pages") or not quality.get("note"):
            errors.append(f"Text-quality review incomplete: {rel}")
    if len(selected_paths) != 66 or len(excluded) != 1 or excluded[0]["path"] != \
       "resources/constitutional_court_decisions/KI185-23.pdf":
        errors.append("Expected 66 included sources and one joined-case duplicate exclusion")

    try:
        prepared, chunks = load_prepared()
    except (OSError, KeyError, ValueError, RuntimeError) as exc:
        errors.append(f"Prepared vector inputs invalid: {exc}")
        prepared, chunks = [], []
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    prepared_paths = {row["path"] for row in prepared}
    if prepared_paths != selected_paths or len(prepared) != len(selected_paths):
        errors.append("Reviewed selection differs from built vector corpus")
    if len(chunks) != info["chunks"] or info["documents"] != 66 or \
       info["judgments"] != 46 or info["constitutions"] != 20:
        errors.append("Built document/chunk counts differ from prepared inputs")
    if len({row["sha256"] for row in prepared}) != len(prepared):
        errors.append("Duplicate source bytes were included in vector corpus")
    documents = []
    for row in prepared:
        rel = row["path"]
        rec = by_path.get(rel)
        if rec is None or rel not in audit:
            errors.append(f"Prepared source absent from review: {rel}")
            continue
        source_file = ROOT / rel
        canonical_file = ROOT / row["canonical_text_path"]
        if not source_file.resolve().is_relative_to((ROOT / "resources").resolve()) or \
           not canonical_file.resolve().is_relative_to(CANON.resolve()):
            errors.append(f"Source or adjusted text is outside expected folders: {rel}")
            continue
        if sha(source_file) != row["sha256"] or row["sha256"] != rec["source_sha256"] or \
           row["sha256"] != audit[rel]["sha256"] or sha(canonical_file) != row["canonical_text_sha256"]:
            errors.append(f"Source or adjusted text hash mismatch: {rel}")
        documents.append({key: row[key] for key in
                          ("id", "path", "kind", "sha256", "canonical_text_path",
                           "canonical_text_sha256", "indexed_pages", "chunks")})
    if sum(row["chunks"] for row in documents) != len(chunks):
        errors.append("Per-document chunk totals differ from built chunks")
    try:
        collection = chromadb.PersistentClient(path=str(ART / "chroma")).get_collection(info["collection"])
        if collection.count() != len(chunks):
            errors.append("Chroma collection count differs from built chunks")
        with np.load(ART / "exact_vectors.npz") as vectors:
            ids, matrix = vectors["ids"], vectors["vectors"]
            if len(ids) != len(chunks) or matrix.shape != (len(chunks), info["dimension"]):
                errors.append("Exact-vector matrix differs from built dimensions")
    except (OSError, KeyError, ValueError) as exc:
        errors.append(f"Built vector artifacts inaccessible: {exc}")
    if errors:
        return None, errors
    selected = sorted(documents, key=lambda row: row["path"])
    manifest = {
        "scope": "vector_corpus_content_v1",
        "status": "content_and_vectors_frozen_date_legal_and_graph_reviews_separate",
        "corpus_hash": info["corpus_hash"],
        "collection": info["collection"],
        "documents": len(selected),
        "judgments": info["judgments"],
        "constitutions": info["constitutions"],
        "chunks": len(chunks),
        "dimension": info["dimension"],
        "embedding_model": info["model"],
        "embedding_model_digest": info["model_digest"],
        "extraction": info["extraction"],
        "text_cleanup_policy": info["text_cleanup_policy"],
        "label_policy": info["label_policy"],
        "source_manifest_sha256": sha(ART / "source_manifest.json"),
        "selection_rubric_sha256": sha(HERE / "selection_rubric.md"),
        "source_inventory_sha256": sha(HERE / "audit" / "inventory.json"),
        "source_documents": selected,
        "excluded": excluded,
    }
    manifest["freeze_hash"] = hashlib.sha256(canonical(manifest)).hexdigest()
    return manifest, []


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("status", "freeze", "check"))
    args = parser.parse_args()
    manifest, problems = snapshot()
    if args.command == "status":
        print(json.dumps({"ready": not problems, "blockers": problems,
                          "corpus_hash": manifest["corpus_hash"] if manifest else None}, indent=2))
    elif problems:
        raise SystemExit("Vector corpus content freeze blocked: " + "; ".join(problems[:5]))
    elif args.command == "freeze":
        if OUT.exists():
            existing = json.loads(OUT.read_text(encoding="utf-8"))
            if existing != manifest:
                raise SystemExit("Refusing to overwrite a different vector corpus content freeze")
        else:
            OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"manifest": str(OUT), "freeze_hash": manifest["freeze_hash"],
                          "documents": manifest["documents"], "chunks": manifest["chunks"]}))
    else:
        if not OUT.exists() or json.loads(OUT.read_text(encoding="utf-8")) != manifest:
            raise SystemExit("Vector corpus content manifest differs from current source/index")
        print(json.dumps({"matches": True, "freeze_hash": manifest["freeze_hash"]}))
