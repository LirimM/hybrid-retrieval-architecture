"""Freeze PDF-supported source chronology against the frozen vector corpus.

The manifest preserves explicit unknown publication/effective dates. It is a
snapshot of source labels, not an assertion of current law or legal findings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date

from review_workflow import HERE, REVIEW, ROOT, canonical

CONTENT = HERE / "review" / "vector_corpus_content_manifest.json"
OUT = HERE / "review" / "source_chronology_manifest.json"


def iso(value: object) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def snapshot() -> dict:
    content = json.loads(CONTENT.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    pinned = {row["path"]: row for row in content["source_documents"]}
    rows = []
    counts = {"judgments": 0, "judgment_publication_verified": 0,
              "judgment_publication_unknown": 0, "constitutions": 0,
              "constitution_effective_unknown": 0,
              "constitution_amendment_scope_unknown": 0}
    for rec in review["records"]:
        if rec["review"]["decision"] != "include":
            continue
        path = rec["path"]
        if path not in pinned or pinned[path]["sha256"] != rec["source_sha256"]:
            raise RuntimeError(f"Source differs from content freeze: {path}")
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != rec["source_sha256"]:
            raise RuntimeError(f"Source PDF bytes changed: {path}")
        dates = rec["review"]["dates"]
        if dates.get("checked") is not True or not dates.get("evidence"):
            raise RuntimeError(f"Chronology has no reviewed evidence: {path}")
        if rec["kind"] == "judgment":
            counts["judgments"] += 1
            source = dates.get("source_date_evidence") or {}
            if source.get("source_sha256") != rec["source_sha256"] or not iso(dates.get("decision_date")):
                raise RuntimeError(f"Decision date not source pinned: {path}")
            if source.get("operative_date") != dates["decision_date"] and \
               source.get("header_date") != dates["decision_date"]:
                raise RuntimeError(f"Decision date differs from PDF evidence: {path}")
            published = dates.get("publication_date")
            if published:
                if not iso(published) or published < dates["decision_date"]:
                    raise RuntimeError(f"Invalid publication chronology: {path}")
                if not (dates.get("gazette_check") or "Official Gazette act" in dates["evidence"]):
                    raise RuntimeError(f"Publication has no Gazette evidence: {path}")
                counts["judgment_publication_verified"] += 1
            else:
                if not dates.get("publication_unknown_reason"):
                    raise RuntimeError(f"Missing publication needs reason: {path}")
                counts["judgment_publication_unknown"] += 1
        else:
            counts["constitutions"] += 1
            if not dates.get("revision_label") or not (
                    dates.get("amendments_through") or dates.get("amendments_unknown_reason")):
                raise RuntimeError(f"Constitution snapshot version incomplete: {path}")
            if not dates.get("effective_date"):
                if not dates.get("effective_unknown_reason"):
                    raise RuntimeError(f"Constitution effective date lacks reason: {path}")
                counts["constitution_effective_unknown"] += 1
            if dates.get("amendments_unknown_reason"):
                counts["constitution_amendment_scope_unknown"] += 1
            front = dates.get("front_matter_evidence")
            if front and front.get("source_sha256") != rec["source_sha256"]:
                raise RuntimeError(f"First-page version evidence is stale: {path}")
        rows.append({"path": path, "kind": rec["kind"],
                     "source_sha256": rec["source_sha256"], "dates": dates})
    if len(rows) != 66 or {r["path"] for r in rows} != set(pinned) or counts != {
        "judgments": 46, "judgment_publication_verified": 33,
        "judgment_publication_unknown": 13, "constitutions": 20,
        "constitution_effective_unknown": 20,
        "constitution_amendment_scope_unknown": 1,
    }:
        raise RuntimeError(f"Chronology count or document-set mismatch: {counts}")
    manifest = {
        "scope": "source_printed_chronology_v1",
        "status": "source_chronology_frozen_with_explicit_unknowns_legal_currency_unverified",
        "vector_content_freeze_hash": content["freeze_hash"],
        "corpus_hash": content["corpus_hash"],
        "counts": counts,
        "records": sorted(rows, key=lambda row: row["path"]),
    }
    manifest["freeze_hash"] = hashlib.sha256(canonical(manifest)).hexdigest()
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("freeze", "check"))
    args = parser.parse_args()
    manifest = snapshot()
    if args.command == "freeze":
        if OUT.exists() and json.loads(OUT.read_text(encoding="utf-8")) != manifest:
            raise SystemExit("Refusing to overwrite a different chronology freeze")
        OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif not OUT.exists() or json.loads(OUT.read_text(encoding="utf-8")) != manifest:
        raise SystemExit("Chronology freeze differs from current reviewed sources")
    print(json.dumps({"matches": True, "freeze_hash": manifest["freeze_hash"],
                      **manifest["counts"]}))
