"""Verify the full candidate index without treating it as a final corpus."""
from __future__ import annotations

import json
import sqlite3

import chromadb
import numpy as np

from candidate_pipeline import ART, ROOT, TOKEN, sha

info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
records = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
assert len(records) == info["documents"] == 66
assert sum(r["kind"] == "judgment" for r in records) == info["judgments"] == 46
assert sum(r["kind"] == "constitution" for r in records) == info["constitutions"] == 20
paths = {r["path"] for r in records}
assert "resources/constitutional_court_decisions/KI185-23.pdf" not in paths
assert "resources/constitutions/Italy.pdf" not in paths
assert "derived/adjusted_sources/Italy_2020_constitute.xml" in paths
joined = next(r for r in records if r["path"].endswith("KI184-23.pdf"))
assert {"KI184/23", "KI185/23"}.issubset(set(joined["case_ids"]))
for rec in records:
    assert sha((ROOT / rec["path"]).read_bytes()) == rec["sha256"], rec["path"]
    assert sha((ROOT / rec["canonical_text_path"]).read_bytes()) == rec["canonical_text_sha256"], rec["path"]
    assert rec["chunks"] > 0, rec["path"]
    assert rec["extracted_chars"] > 100, rec["path"]

db = sqlite3.connect(ART / "lookup.sqlite3")
documents = {r["id"]: r for r in records}
canonical = {r["id"]: (ROOT / r["canonical_text_path"]).read_text(encoding="utf-8") for r in records}
lengths = []
for chunk_id, doc_id, page, start, end, label, text in db.execute(
    "SELECT id,doc_id,page,start,end,label,text FROM chunks"):
    rec = documents[doc_id]
    assert rec["indexed_pages"][0] <= page <= rec["indexed_pages"][1], chunk_id
    assert canonical[doc_id][start:end] == text, chunk_id
    assert "\x00" not in text and "PDF generated:" not in text, chunk_id
    assert "Topic index" not in text and "Table of contents" not in text, chunk_id
    token_length = len(TOKEN.findall(text))
    assert 0 < token_length <= 768, (chunk_id, token_length)
    lengths.append(token_length)
count = len(lengths)
assert count == info["chunks"] == db.execute("SELECT count(*) FROM chunks").fetchone()[0]
assert db.execute("SELECT count(*) FROM documents").fetchone()[0] == 66
assert db.execute("SELECT count(*) FROM units").fetchone()[0] > count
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
                  "sample_queries": len(sample),
                  "mean_recall_at_10": round(float(np.mean(recalls)), 4),
                  "min_recall_at_10": min(recalls)}, indent=2))
