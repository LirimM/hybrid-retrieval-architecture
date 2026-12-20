"""Rebuildable pilot corpus and explicit-embedding Chroma index.

All output stays under derived/artifacts. No source PDF is modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import socket
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
from pypdf import PdfReader
import pdfplumber
from local_http import json_request

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
ART = HERE / "artifacts"
MODEL = "nomic-embed-text:latest"
def ollama_url(value: str) -> str:
    parsed = urlsplit(value)
    if (parsed.scheme != "http" or not parsed.hostname or parsed.port is None or
            parsed.username or parsed.password or parsed.path not in ("", "/") or
            parsed.query or parsed.fragment):
        raise ValueError("Ollama URL must be an HTTP origin with a host and port")
    return value.rstrip("/")


# Legacy local runs use one server. A two-node run can place embeddings beside
# Chroma and the CPU reranker while the generator lives on the model laptop.
OLLAMA = ollama_url(os.environ.get("THESIS_OLLAMA_URL", "http://127.0.0.1:11434"))
EMBED_OLLAMA = ollama_url(os.environ.get("THESIS_EMBED_OLLAMA_URL", OLLAMA))
OLLAMA_TIMEOUT = int(os.environ.get("THESIS_OLLAMA_TIMEOUT", "180"))
if OLLAMA_TIMEOUT <= 0:
    raise ValueError("THESIS_OLLAMA_TIMEOUT must be positive")
LOW_MEMORY = os.environ.get("THESIS_LOW_MEMORY", "0") == "1"
EXTRACTION = "constitution-body-crop-article-carry-v4"
TOKEN = re.compile(r"\w+|[^\w\s]", re.UNICODE)
ARTICLE = re.compile(r"(?im)^\s*Article\s+(\d+[A-Za-z]?)\b")
PARA = re.compile(r"(?m)^\s*(\d{1,3})\.\s+(?=\S)")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def api(path: str, data: dict | None = None) -> dict:
    body = None if data is None else json.dumps(data).encode()
    return json_request(EMBED_OLLAMA + path, body, timeout=OLLAMA_TIMEOUT)


def generator_api(path: str, data: dict | None = None) -> dict:
    body = None if data is None else json.dumps(data).encode()
    return json_request(OLLAMA + path, body, timeout=OLLAMA_TIMEOUT)


def model_digest() -> str:
    models = api("/api/tags")["models"]
    match = next((m for m in models if m["name"] == MODEL), None)
    if match is None:
        raise RuntimeError(f"Ollama model missing: {MODEL}")
    return match["digest"]


def embed(texts: list[str]) -> np.ndarray:
    # Nomic's documented retrieval prefixes distinguish documents and questions.
    result = api("/api/embed", {"model": MODEL, "input": texts, "truncate": False,
                                "keep_alive": 0 if LOW_MEMORY else "10m"})
    vectors = np.asarray(result["embeddings"], dtype=np.float32)
    if len(vectors) != len(texts) or not np.isfinite(vectors).all():
        raise RuntimeError("Embedding count or values invalid")
    return vectors


def source_records() -> list[dict]:
    selected = json.loads((HERE / "pilot_freeze.json").read_text(encoding="utf-8"))["records"]
    records = []
    for reviewed in selected:
        rel = reviewed["path"]
        path = ROOT / rel
        raw = path.read_bytes()
        if sha(raw) != reviewed["sha256"]:
            raise RuntimeError(f"Frozen source hash mismatch: {rel}")
        kind = "judgment" if "court_decisions" in rel else "constitution"
        jurisdiction = "Kosovo" if kind == "judgment" else path.stem
        doc_id = ("case_" if kind == "judgment" else "constitution_") + path.stem.lower().replace("-", "_")
        records.append({"id": doc_id, "path": rel.replace("\\", "/"), "sha256": sha(raw),
                        "kind": kind, "jurisdiction": jurisdiction,
                        "translation_status": reviewed["translation_status"],
                        "selection_status": "frozen_development_pilot", "version": sha(raw)[:12],
                        "source_url": reviewed.get("source_url"),
                        "decision_date": reviewed.get("decision_date"),
                        "publication_date": reviewed.get("publication_date"),
                        "effective_date": reviewed.get("effective_date"),
                        "amendments_through": reviewed.get("amendments_through"),
                        "selection_reason": reviewed["selection_reason"],
                        "quality_note": reviewed["quality_note"],
                        "rights_reviewed": False})
    return records


def spans(text: str, kind: str, carried_article: str = "") -> tuple[list[tuple[int, int, str]], str]:
    regex = ARTICLE if kind == "constitution" else PARA
    matches = list(regex.finditer(text))
    # A page preamble stays a separate unit. Never infer court attribution from it.
    cuts = [0] + [m.start() for m in matches if m.start() > 0] + [len(text)]
    cuts = sorted(set(cuts))
    out = []
    current_article = carried_article
    for start, end in zip(cuts, cuts[1:]):
        fragment = text[start:end]
        m = ARTICLE.match(fragment)
        if m:
            current_article = m.group(1)
        label = ("article_" + current_article) if kind == "constitution" and current_article else "unclassified"
        if kind == "judgment":
            p = PARA.match(fragment)
            label = "paragraph_" + p.group(1) if p else "unclassified"
        if fragment.strip():
            out.append((start, end, label))
    return out, current_article


def chunk_units(units: list[dict]) -> list[dict]:
    chunks = []
    current = []
    count = 0
    def flush():
        nonlocal current, count
        if current:
            first, last = current[0], current[-1]
            chunks.append({"doc_id": first["doc_id"], "page": first["page"],
                           "start": first["start"], "end": last["end"],
                           "label": first["label"], "unit_ids": [u["id"] for u in current],
                           "text": "\n".join(u["text"].strip() for u in current)})
        current, count = [], 0
    for unit in units:
        words = len(TOKEN.findall(unit["text"]))
        # Long structural units are split without crossing their source identity.
        if words > 768:
            flush()
            offsets = [m.start() for m in TOKEN.finditer(unit["text"])]
            for index in range(0, len(offsets), 600):
                a = offsets[index]
                b = offsets[min(index + 600, len(offsets))] if index + 600 < len(offsets) else len(unit["text"])
                piece = dict(unit, start=unit["start"] + a, end=unit["start"] + b, text=unit["text"][a:b])
                current = [piece]
                flush()
            continue
        if current and (count + words > 512 or unit["page"] != current[0]["page"] or
                        unit["doc_id"] != current[0]["doc_id"] or
                        (unit["label"].startswith("article_") and unit["label"] != current[0]["label"])):
            flush()
        current.append(unit)
        count += words
    flush()
    for c in chunks:
        c["id"] = sha(f'{c["doc_id"]}:{c["start"]}:{c["end"]}:{EXTRACTION}'.encode())[:24]
    return chunks


def prepare() -> tuple[list[dict], list[dict]]:
    ART.mkdir(exist_ok=True)
    canon = ART / "canonical"
    canon.mkdir(exist_ok=True)
    records = source_records()
    all_units = []
    for rec in records:
        reader = PdfReader(str(ROOT / rec["path"]))
        raw_pages = [(page.extract_text() or "").replace("\r\n", "\n") for page in reader.pages]
        pages = raw_pages
        if rec["kind"] == "constitution":
            # Constitute places topic vocabulary in a left margin. Cropping the
            # main column prevents those labels from becoming article evidence.
            with pdfplumber.open(ROOT / rec["path"]) as pdf:
                pages = [(page.crop((180, 0, page.width, page.height)).extract_text() or "")
                         for page in pdf.pages]
            pages = [re.sub(r"(?m)^Page \d+\s*$", "",
                    re.sub(r"(?m)^PDF generated:.*\n?", "", page)).rstrip()
                     for page in pages]
        rec["pages"] = len(pages)
        rec["empty_pages"] = [i + 1 for i, page in enumerate(pages) if len(page.strip()) < 30]
        rec["extracted_chars"] = sum(map(len, pages))
        if rec["kind"] == "constitution":
            starts = [i for i, page in enumerate(raw_pages) if re.search(r"(?im)^Preamble\s*$", page)]
            ends = [i for i, page in enumerate(raw_pages) if re.search(r"(?im)^Topic index\s*$", page)]
            if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
                raise RuntimeError(f'Cannot identify constitution body pages: {rec["path"]}')
            rec["indexed_pages"] = [starts[0] + 1, ends[0]]
        else:
            rec["indexed_pages"] = [1, len(pages)]
        text = "\f".join(pages)
        (canon / f'{rec["id"]}.txt').write_text(text, encoding="utf-8")
        base = 0
        units = []
        carried_article = ""
        for page_num, page in enumerate(pages, 1):
            if not (rec["indexed_pages"][0] <= page_num <= rec["indexed_pages"][1]):
                base += len(page) + 1
                continue
            page_spans, carried_article = spans(page, rec["kind"], carried_article)
            for a, b, label in page_spans:
                fragment = page[a:b]
                if len(fragment.strip()) < 25:
                    continue
                start, end = base + a, base + b
                units.append({"id": sha(f'{rec["id"]}:{start}:{end}'.encode())[:24],
                              "doc_id": rec["id"], "page": page_num, "start": start,
                              "end": end, "label": label, "text": fragment})
            base += len(page) + 1
        all_units.extend(units)
    chunks = chunk_units(all_units)
    for chunk in chunks:
        canonical = (canon / f'{chunk["doc_id"]}.txt').read_text(encoding="utf-8")
        chunk["text"] = canonical[chunk["start"]:chunk["end"]]
    for rec in records:
        rec["units"] = sum(u["doc_id"] == rec["id"] for u in all_units)
        rec["chunks"] = sum(c["doc_id"] == rec["id"] for c in chunks)
    (ART / "source_manifest.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    db = sqlite3.connect(ART / "lookup.sqlite3")
    db.executescript("DROP TABLE IF EXISTS documents; DROP TABLE IF EXISTS units; DROP TABLE IF EXISTS chunks; DROP TABLE IF EXISTS chunk_units;"
                     "CREATE TABLE documents(id TEXT PRIMARY KEY,path TEXT,sha256 TEXT,kind TEXT,jurisdiction TEXT,version TEXT);"
                     "CREATE TABLE units(id TEXT PRIMARY KEY,doc_id TEXT,page INTEGER,start INTEGER,end INTEGER,label TEXT,text TEXT);"
                     "CREATE TABLE chunks(id TEXT PRIMARY KEY,doc_id TEXT,page INTEGER,start INTEGER,end INTEGER,label TEXT,text TEXT);"
                     "CREATE TABLE chunk_units(chunk_id TEXT,unit_id TEXT,PRIMARY KEY(chunk_id,unit_id));")
    db.executemany("INSERT INTO documents VALUES(?,?,?,?,?,?)", [tuple(r[k] for k in ("id","path","sha256","kind","jurisdiction","version")) for r in records])
    db.executemany("INSERT INTO units VALUES(?,?,?,?,?,?,?)", [tuple(u[k] for k in ("id","doc_id","page","start","end","label","text")) for u in all_units])
    db.executemany("INSERT INTO chunks VALUES(?,?,?,?,?,?,?)", [tuple(c[k] for k in ("id","doc_id","page","start","end","label","text")) for c in chunks])
    db.executemany("INSERT INTO chunk_units VALUES(?,?)", [(c["id"], u) for c in chunks for u in c["unit_ids"]])
    db.commit(); db.close()
    return records, chunks


def build() -> None:
    import chromadb
    for port in (8000, 8001):
        with socket.socket() as connection:
            connection.settimeout(0.3)
            if connection.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Stop the local services before rebuilding (port {port} is open)")
    digest = model_digest()
    records, chunks = prepare()
    corpus_hash = sha(json.dumps([(r["path"], r["sha256"]) for r in records], sort_keys=True).encode())
    name = "pilot_nomic_" + corpus_hash[:8] + "_" + sha(EXTRACTION.encode())[:4]
    client = chromadb.PersistentClient(path=str(ART / "chroma"))
    try:
        collection = client.get_collection(name)
        if collection.metadata.get("model_digest") != digest or collection.metadata.get("extraction") != EXTRACTION:
            raise RuntimeError("Collection fingerprint mismatch; use a new collection")
    except chromadb.errors.NotFoundError:
        collection = client.create_collection(name=name, metadata={"corpus_hash": corpus_hash,
            "model_digest": digest, "extraction": EXTRACTION},
            configuration={"hnsw": {"space": "cosine", "max_neighbors": 16,
                                     "ef_construction": 200, "ef_search": 100}})
    existing = set(collection.get(include=[], limit=collection.count())["ids"]) if collection.count() else set()
    remaining = [c for c in chunks if c["id"] not in existing]
    for i in range(0, len(remaining), 12):
        batch = remaining[i:i+12]
        vectors = embed(["search_document: " + c["text"] for c in batch])
        collection.add(ids=[c["id"] for c in batch], embeddings=vectors.tolist(),
            documents=[c["text"] for c in batch],
            metadatas=[{"doc_id": c["doc_id"], "page": c["page"],
                        "jurisdiction": next(r["jurisdiction"] for r in records if r["id"] == c["doc_id"]),
                        "version": next(r["version"] for r in records if r["id"] == c["doc_id"]),
                        "start": c["start"], "end": c["end"]} for c in batch])
        print(f"embedded {min(i+12,len(remaining))}/{len(remaining)}", flush=True)
    if collection.count() != len(chunks):
        raise RuntimeError(f"Chroma count {collection.count()} != chunk count {len(chunks)}")
    # Exact-search reference: same vectors and IDs, saved separately from Chroma.
    ids, vectors = [], []
    for i in range(0, len(chunks), 500):
        data = collection.get(ids=[c["id"] for c in chunks[i:i+500]], include=["embeddings"])
        ids.extend(data["ids"]); vectors.extend(data["embeddings"])
    np.savez_compressed(ART / "exact_vectors.npz", ids=np.asarray(ids), vectors=np.asarray(vectors, dtype=np.float32))
    info = {"collection": name, "corpus_hash": corpus_hash, "model": MODEL,
            "model_digest": digest, "extraction": EXTRACTION, "documents": len(records),
            "chunks": len(chunks), "dimension": len(vectors[0]), "status": "frozen_development_pilot"}
    (ART / "build.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["build"])
    args = parser.parse_args()
    build()
