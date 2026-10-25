"""Verify the full candidate index without treating it as a final corpus."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import chromadb
import numpy as np

from candidate_pipeline import ART, LABEL_POLICY, ROOT, TEXT_CLEANUP_POLICY, TOKEN, sha
from font_map_repair import RULE_BYTES

STRUCTURAL_HEADING = re.compile(r"(?m)^[ \t]*(?:PART|CHAPTER|TITLE|BOOK)\s+[A-Z0-9]")

info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
records = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
baseline = json.loads((ROOT / "derived/review/font_map_baseline.json").read_text(encoding="utf-8"))
before = {entry["path"]: entry for entry in baseline["sources"]}
assert len(records) == info["documents"] == 66
assert info["label_policy"] == LABEL_POLICY
assert info["text_cleanup_policy"] == TEXT_CLEANUP_POLICY
assert info["font_map_rules_sha256"] == sha(RULE_BYTES)
assert sum(r["kind"] == "judgment" for r in records) == info["judgments"] == 46
assert sum(r["kind"] == "constitution" for r in records) == info["constitutions"] == 20
paths = {r["path"] for r in records}
assert "resources/constitutional_court_decisions/KI185-23.pdf" not in paths
assert "resources/constitutions/Italy.pdf" in paths
assert "derived/adjusted_sources/Italy_2020_constitute.xml" not in paths
joined = next(r for r in records if r["path"].endswith("KI184-23.pdf"))
assert {"KI184/23", "KI185/23"}.issubset(set(joined["case_ids"]))
for rec in records:
    assert sha((ROOT / rec["path"]).read_bytes()) == rec["sha256"], rec["path"]
    assert sha((ROOT / rec["canonical_text_path"]).read_bytes()) == rec["canonical_text_sha256"], rec["path"]
    assert rec["chunks"] > 0, rec["path"]
    assert rec["extracted_chars"] > 100, rec["path"]
    if rec["kind"] == "judgment":
        match = re.fullmatch(r"KI(\d+)-(\d{2})", Path(rec["path"]).stem, re.I)
        assert match is not None, rec["path"]
        primary = f"KI{int(match.group(1)):02d}/{match.group(2)}"
        expected_ids = {primary, "KI185/23"} if rec["path"].endswith("KI184-23.pdf") else {primary}
        assert set(rec["case_ids"]) == expected_ids, rec["path"]
    if rec["kind"] == "constitution" and rec["jurisdiction"] != "Italy":
        assert rec["path"] in before and before[rec["path"]]["source_sha256"] == rec["sha256"]
        assert before[rec["path"]]["null_glyphs"] > 0
        assert rec["font_map_rules_sha256"] == sha(RULE_BYTES)
        assert sum(rec["font_map_patches"].values()) > 0
        assert rec["replacement_glyphs"] == 0, rec["path"]
    if rec["jurisdiction"] == "Italy":
        assert rec["indexed_pages"] == [4, 51] and rec["pages"] == 51
        assert rec["extraction_method"] == "pypdf_official_court_pdf_v1"

db = sqlite3.connect(ART / "lookup.sqlite3")
documents = {r["id"]: r for r in records}
canonical = {r["id"]: (ROOT / r["canonical_text_path"]).read_text(encoding="utf-8") for r in records}
albania_pages = canonical["constitution_albania"].split("\f")
assert "influence state policies" in albania_pages[6]
assert "national flag is red" in albania_pages[7]
assert "\nre\n" not in albania_pages[16]
assert all(f") Page {p}" not in canonical["constitution_austria"].split("\f")[p - 1]
           for p in range(4, 84))
assert "\nre Article 50" not in canonical["constitution_belgium"].split("\f")[14]
assert not canonical["constitution_bulgaria"].split("\f")[16].endswith("\nre")
assert "\nre ARTICLE 23" not in canonical["constitution_france"].split("\f")[10]
assert not canonical["constitution_kosovo"].split("\f")[20].endswith("\nre")
assert "\nre people" not in canonical["constitution_kosovo"].split("\f")[28]
lengths = []
for chunk_id, doc_id, page, start, end, label, text in db.execute(
    "SELECT id,doc_id,page,start,end,label,text FROM chunks"):
    rec = documents[doc_id]
    assert rec["indexed_pages"][0] <= page <= rec["indexed_pages"][1], chunk_id
    assert canonical[doc_id][start:end] == text, chunk_id
    assert "\x00" not in text and "PDF generated:" not in text, chunk_id
    assert "Topic index" not in text and "Table of contents" not in text, chunk_id
    if rec["kind"] == "judgment":
        assert label == "unclassified" or label.startswith("numbered_"), (chunk_id, label)
    if rec["kind"] == "constitution" and label.startswith(("article_", "art_", "section_")):
        assert not STRUCTURAL_HEADING.search(text), (chunk_id, label)
    token_length = len(TOKEN.findall(text))
    assert 0 < token_length <= 768, (chunk_id, token_length)
    lengths.append(token_length)
count = len(lengths)
assert count == info["chunks"] == db.execute("SELECT count(*) FROM chunks").fetchone()[0]
assert db.execute("SELECT count(*) FROM documents").fetchone()[0] == 66
assert db.execute("SELECT count(*) FROM units").fetchone()[0] > count
assert baseline["total_null_glyphs"] == sum(entry["null_glyphs"] for entry in before.values())
assert baseline["total_other_replacement_glyphs"] == 0
db.close()

client = chromadb.PersistentClient(path=str(ART / "chroma"))
collection = client.get_collection(info["collection"])
assert collection.count() == count
data = np.load(ART / "exact_vectors.npz")
ids, matrix = data["ids"], data["vectors"]
assert len(ids) == count and matrix.shape == (count, info["dimension"])
norms = np.linalg.norm(matrix, axis=1)
assert np.isfinite(matrix).all() and (norms > 0).all()
normalized = matrix / norms[:, None]
sample = np.random.default_rng(19).choice(count, min(20, count), replace=False)
recalls = []
for index in sample:
    exact = set(ids[np.argsort(-(normalized @ normalized[index]))[:10]])
    approximate = set(collection.query(query_embeddings=[matrix[index].tolist()], n_results=10)["ids"][0])
    recalls.append(len(exact & approximate) / 10)

print(json.dumps({"documents": len(records), "judgments": info["judgments"],
                  "constitutions": info["constitutions"], "chunks": count,
                  "offsets_verified": count,
                  "median_tokens_per_chunk": int(np.median(lengths)),
                  "sources_with_replacement_glyphs": sum(r["replacement_glyphs"] > 0 for r in records),
                  "original_constitution_null_glyphs": baseline["total_null_glyphs"],
                  "sample_queries": len(sample),
                  "mean_recall_at_10": round(float(np.mean(recalls)), 4),
                  "min_recall_at_10": min(recalls)}, indent=2))
