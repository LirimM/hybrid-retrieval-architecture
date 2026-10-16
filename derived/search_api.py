"""Local retrieval process; Chroma and Ollama run as separate services."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import bm25s
import chromadb
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from pipeline import ART, embed, model_digest

app = FastAPI(title="Pilot hybrid retrieval", version="0.1")
state = {}


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    mode: str = Field(default="hybrid", pattern="^(dense|bm25|hybrid|exact)$")
    jurisdiction: str | None = None
    version: str | None = None
    top_k: int = Field(default=8, ge=1, le=50)
    corpus_hash: str | None = None


@app.on_event("startup")
def startup():
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    if model_digest() != info["model_digest"]:
        raise RuntimeError("Ollama embedding model digest differs from built index")
    client = chromadb.HttpClient(host="127.0.0.1", port=8000)
    collection = client.get_collection(info["collection"])
    if collection.count() != info["chunks"]:
        raise RuntimeError("Chroma index count differs from build manifest")
    db = sqlite3.connect(ART / "lookup.sqlite3", check_same_thread=False)
    rows = db.execute("SELECT c.id,c.doc_id,c.page,c.start,c.end,c.text,d.jurisdiction,d.version,d.path "
                      "FROM chunks c JOIN documents d ON d.id=c.doc_id ORDER BY c.id").fetchall()
    items = [dict(zip(("id","doc_id","page","start","end","text","jurisdiction","version","path"), row)) for row in rows]
    retriever = bm25s.BM25()
    retriever.index(bm25s.tokenize([x["text"] for x in items], show_progress=False))
    vectors = np.load(ART / "exact_vectors.npz")
    state.update(info=info, client=client, collection=collection, db=db,
                 items=items, by_id={x["id"]: x for x in items}, bm25=retriever,
                 exact_ids=vectors["ids"], exact_vectors=vectors["vectors"])


@app.get("/health")
def health():
    return {"status": "ready", "corpus_hash": state["info"]["corpus_hash"],
            "chunks": state["info"]["chunks"], "chroma_heartbeat": state["client"].heartbeat()}


@app.post("/search")
def search(req: SearchRequest):
    if req.corpus_hash and req.corpus_hash != state["info"]["corpus_hash"]:
        raise HTTPException(409, "Corpus fingerprint mismatch")
    eligible = {x["id"] for x in state["items"] if
                (not req.jurisdiction or x["jurisdiction"] == req.jurisdiction) and
                (not req.version or x["version"] == req.version)}
    if not eligible:
        return {"results": [], "corpus_hash": state["info"]["corpus_hash"]}
    dense = []
    lexical = []
    if req.mode in ("dense", "hybrid", "exact"):
        vector = embed(["search_query: " + req.query])[0]
        if req.mode == "exact":
            matrix = state["exact_vectors"]
            score = matrix @ vector / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(vector) + 1e-12)
            dense = [str(state["exact_ids"][i]) for i in np.argsort(-score) if str(state["exact_ids"][i]) in eligible][:50]
        else:
            filters = []
            if req.jurisdiction: filters.append({"jurisdiction": req.jurisdiction})
            if req.version: filters.append({"version": req.version})
            where = {"$and": filters} if len(filters) > 1 else (filters[0] if filters else None)
            result = state["collection"].query(query_embeddings=[vector.tolist()],
                n_results=min(50, len(eligible)), where=where, include=["distances"])
            dense = result["ids"][0]
    if req.mode in ("bm25", "hybrid"):
        indices, _ = state["bm25"].retrieve(bm25s.tokenize([req.query], show_progress=False),
                                              k=min(len(state["items"]), 100))
        lexical = [state["items"][int(i)]["id"] for i in indices[0]
                   if state["items"][int(i)]["id"] in eligible][:50]
    ranks = {}
    for method, ids in (("dense", dense), ("bm25", lexical)):
        for rank, chunk_id in enumerate(ids, 1):
            record = ranks.setdefault(chunk_id, {"score": 0.0, "methods": []})
            record["score"] += 1 / (60 + rank)
            record["methods"].append(method)
    ordered = sorted(ranks, key=lambda i: (-ranks[i]["score"], i))[:req.top_k]
    return {"corpus_hash": state["info"]["corpus_hash"],
            "results": [{**state["by_id"][i], **ranks[i]} for i in ordered]}
