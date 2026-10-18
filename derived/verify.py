"""Check source integrity, offsets, and approximate versus exact neighbours."""
import hashlib
import json
import sqlite3
from pathlib import Path

import chromadb
import numpy as np

from pipeline import ART, ROOT

info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
records = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
for rec in records:
    assert hashlib.sha256((ROOT / rec["path"]).read_bytes()).hexdigest() == rec["sha256"]
db = sqlite3.connect(ART / "lookup.sqlite3")
for doc_id, start, end, content in db.execute("SELECT doc_id,start,end,text FROM chunks"):
    canonical = (ART / "canonical" / f"{doc_id}.txt").read_text(encoding="utf-8")
    assert canonical[start:end] == content, (doc_id, start, end)
count = db.execute("SELECT count(*) FROM chunks").fetchone()[0]
assert count == info["chunks"]
article_40 = db.execute("SELECT page,text FROM chunks WHERE doc_id='constitution_kosovo' "
                        "AND label='article_40' ORDER BY page").fetchall()
assert [page for page, _ in article_40] == [13, 14]
assert "freedom of expression is guaranteed" in article_40[0][1].lower()
assert "freedom of expression can be limited by law" in article_40[1][1].lower()
assert all("PDF generated:" not in text and "Extradition procedure" not in text
           for _, text in article_40)
client = chromadb.PersistentClient(path=str(ART / "chroma"))
collection = client.get_collection(info["collection"])
assert collection.count() == count
data = np.load(ART / "exact_vectors.npz")
ids, matrix = data["ids"], data["vectors"]
assert len(ids) == count and matrix.shape[1] == info["dimension"]
matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
sample = np.random.default_rng(7).choice(len(ids), min(20, len(ids)), replace=False)
recalls = []
for i in sample:
    exact = set(ids[np.argsort(-(matrix @ matrix[i]))[:10]])
    approximate = set(collection.query(query_embeddings=[data["vectors"][i].tolist()], n_results=10)["ids"][0])
    recalls.append(len(exact & approximate) / 10)
print(json.dumps({"documents": len(records), "chunks": count, "offsets_verified": count,
                  "sample_queries": len(sample), "mean_recall_at_10": round(float(np.mean(recalls)), 4),
                  "min_recall_at_10": min(recalls)}, indent=2))
