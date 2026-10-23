"""Validate manually entered candidate findings against indexed and PDF text.

This proves source identity and quotation location, not legal interpretation.
The empty durable intake never generates findings automatically.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import date

from pypdf import PdfReader

from candidate_pipeline import ART, HERE, ROOT, sha

INTAKE = HERE / "review" / "candidate_semantic_annotations.json"
SEED = HERE / "review" / "candidate_semantic_seed.json"
FIELDS = {"id", "case_id", "source_path", "source_sha256", "page",
          "support_chunk_id", "quote_start", "quote_end", "quote",
          "article", "right", "issue", "outcome", "qualification",
          "attribution", "review_status", "reviewer", "reviewed_on",
          "review_method", "evidence_role", "context_supports"}
# This intake feeds meritsOutcome in the development graph. Procedural
# admissibility and no-separate-examination need distinct relations later.
OUTCOMES = {"violation", "no_violation"}


def compact(value: str) -> str:
    return "".join(value.split()).casefold()


def validate(data: dict) -> list[dict]:
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in manifest if row["kind"] == "judgment"}
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    if (data.get("scope") != "candidate_manual_semantic_development_v1" or
            data.get("corpus_hash") != build["corpus_hash"] or
            data.get("collection") != build["collection"] or
            data.get("source_manifest_sha256") != sha(manifest_path.read_bytes()) or
            not isinstance(data.get("assessments"), list)):
        raise RuntimeError("Semantic intake does not match current candidate corpus")
    used = {row["id"] for row in seed["assessments"]}
    seen = set()
    canonical_cache = {}
    pdf_cache = {}
    accepted = []
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in data["assessments"]:
            if not isinstance(row, dict) or set(row) != FIELDS:
                raise RuntimeError("Semantic intake fields are incomplete or unexpected")
            name = row["id"]
            if (not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{3,80}", name) or
                    name in seen or name in used):
                raise RuntimeError(f"Semantic assessment ID is invalid or repeated: {name}")
            seen.add(name)
            rec = by_id.get(row["case_id"])
            if rec is None or rec["path"] != row["source_path"] or rec["sha256"] != row["source_sha256"]:
                raise RuntimeError(f"Semantic source identity differs: {name}")
            if row["attribution"] != "court_finding" or row["review_status"] != "source_checked" or \
               row["review_method"] != "manual_original_pdf_and_adjusted_span" or \
               row["evidence_role"] not in {"court_assessment", "operative_clause"}:
                raise RuntimeError(f"Semantic review declaration is invalid: {name}")
            if (row["outcome"] not in OUTCOMES or
                    not all(isinstance(row[field], str) and row[field].strip()
                            for field in ("article", "right", "issue", "qualification", "reviewer", "quote")) or
                    not re.fullmatch(r"\d+[A-Za-z]?", row["article"]) or
                    not re.fullmatch(r"[a-z][a-z0-9_]*", row["right"]) or
                    not re.fullmatch(r"[a-z][a-z0-9_]*", row["issue"])):
                raise RuntimeError(f"Semantic classification is incomplete: {name}")
            try:
                date.fromisoformat(row["reviewed_on"])
            except (TypeError, ValueError):
                raise RuntimeError(f"Semantic review date is invalid: {name}") from None
            source_path = ROOT / rec["path"]
            text_path = ROOT / rec["canonical_text_path"]
            if rec["id"] not in canonical_cache:
                if sha(source_path.read_bytes()) != rec["sha256"] or \
                   sha(text_path.read_bytes()) != rec["canonical_text_sha256"]:
                    raise RuntimeError(f"Semantic source hash changed: {name}")
                canonical_cache[rec["id"]] = text_path.read_text(encoding="utf-8")
                pdf_cache[rec["id"]] = PdfReader(str(source_path))
            canonical = canonical_cache[rec["id"]]
            pdf = pdf_cache[rec["id"]]
            def check_support(item: dict) -> dict:
                page, start, end = item["page"], item["quote_start"], item["quote_end"]
                if (not all(type(value) is int for value in (page, start, end)) or
                        not 0 <= start < end or page < 1 or page > len(pdf.pages) or
                        end > len(canonical) or canonical[start:end] != item["quote"] or
                        canonical.count("\f", 0, start) + 1 != page or
                        canonical.count("\f", 0, end - 1) + 1 != page):
                    raise RuntimeError(f"Semantic quote location differs: {name}")
                chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                                   (item["support_chunk_id"],)).fetchone()
                if (chunk is None or chunk[0] != rec["id"] or chunk[1] != page or
                        not chunk[2] <= start < end <= chunk[3] or
                        canonical[chunk[2]:chunk[3]] != chunk[4]):
                    raise RuntimeError(f"Semantic support chunk differs: {name}")
                original_page = pdf.pages[page - 1].extract_text() or ""
                if compact(item["quote"]) not in compact(original_page):
                    raise RuntimeError(f"Semantic quote absent from original PDF page: {name}")
                return {"chunk_id": item["support_chunk_id"], "doc_id": rec["id"],
                        "page": page, "start": chunk[2], "end": chunk[3]}

            primary = check_support(row)
            contexts = row["context_supports"]
            if not isinstance(contexts, list) or len(contexts) > 2:
                raise RuntimeError(f"Semantic context support count is invalid: {name}")
            additional = []
            for index, item in enumerate(contexts):
                if (not isinstance(item, dict) or
                        set(item) != {"role", "page", "support_chunk_id", "quote_start", "quote_end", "quote"} or
                        item["role"] != ("article_and_outcome" if index == 0 else "proportionality_reason")):
                    raise RuntimeError(f"Semantic context support is invalid: {name}")
                support = check_support(item)
                if (support["chunk_id"] == primary["chunk_id"] or
                        any(support["chunk_id"] == prior["chunk_id"] for prior in additional)):
                    raise RuntimeError(f"Semantic context duplicates another support: {name}")
                additional.append({**support, "role": item["role"]})
            accepted.append({**row, "candidate_support": primary, "additional_supports": additional})
    finally:
        db.close()
    return accepted


def load() -> tuple[list[dict], str]:
    payload = INTAKE.read_bytes()
    return validate(json.loads(payload)), sha(payload)


if __name__ == "__main__":
    rows, digest = load()
    print(json.dumps({"admitted_development_assessments": len(rows),
                      "intake_sha256": digest,
                      "legal_interpretation_automatically_verified": False}, indent=2))
