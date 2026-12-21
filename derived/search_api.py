"""Local retrieval process; Chroma and Ollama run as separate services."""
from __future__ import annotations

import json
import hashlib
import os
import re
import sqlite3
import time
import uuid
from functools import lru_cache
from pathlib import Path

import bm25s
import chromadb
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from graph_retrieval import CandidateDevelopmentGraph, CandidateReviewedGraph, PilotGraph
from evidence_packing import POLICY as ASSESSMENT_PACKING_POLICY, pack_assessment_bundles, pack_ranked
from pipeline import HERE, OLLAMA, EMBED_OLLAMA, api, generator_api, embed, model_digest
from local_http import enable_local_tcp_fallback
from reranker import Reranker
from evaluation_traces import capture as capture_trace
from model_selection import load_lock, lock_path

PROFILE = os.environ.get("RETRIEVAL_PROFILE", "pilot")
if PROFILE not in {"pilot", "candidate"}:
    raise RuntimeError(f"Unknown retrieval profile: {PROFILE}")
PRESUPPOSITION_GUARD = "Do not infer that an event occurred solely because the question asks about it. "
GENERATOR_OPTIONS = {"num_ctx": 8192, "num_predict": 768, "temperature": 0}
LOW_MEMORY = os.environ.get("THESIS_LOW_MEMORY", "0") == "1"
GENERATOR_KEEP_ALIVE = 0 if LOW_MEMORY else "30m"
ART = HERE / "artifacts" / ("candidate" if PROFILE == "candidate" else "")
app = FastAPI(title=f"{PROFILE.capitalize()} hybrid retrieval", version="0.2")
state = {}
if os.environ.get("LOCAL_TCP_LOW_PORTS") == "1":
    enable_local_tcp_fallback()


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    mode: str = Field(default="hybrid", pattern="^(dense|bm25|hybrid|exact|graph)$")
    jurisdiction: str | None = None
    version: str | None = None
    top_k: int = Field(default=8, ge=1, le=50)
    corpus_hash: str | None = None
    rerank: bool = False


class AnswerRequest(BaseModel):
    question: str = Field(min_length=2)
    system: str = Field(pattern="^[ABCD]$")
    jurisdiction: str | None = None
    version: str | None = None
    corpus_hash: str | None = None
    reset_query_caches: bool = False


@app.on_event("startup")
def startup():
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    lock = load_lock()
    if model_digest() != info["model_digest"]:
        raise RuntimeError("Ollama embedding model digest differs from built index")
    tags = {x["name"]: x["digest"] for x in generator_api("/api/tags")["models"]}
    if tags.get(lock["generator"]["name"]) != lock["generator"]["digest"]:
        raise RuntimeError("Pinned generator model is unavailable or changed")
    client = chromadb.HttpClient(host="127.0.0.1", port=8000)
    collection = client.get_collection(info["collection"])
    if collection.count() != info["chunks"]:
        raise RuntimeError("Chroma index count differs from build manifest")
    db = sqlite3.connect(ART / "lookup.sqlite3", check_same_thread=False)
    rows = db.execute("SELECT c.id,c.doc_id,c.page,c.start,c.end,c.text,c.label,d.jurisdiction,d.version,d.path,d.kind "
                      "FROM chunks c JOIN documents d ON d.id=c.doc_id ORDER BY c.id").fetchall()
    items = [dict(zip(("id","doc_id","page","start","end","text","label","jurisdiction","version","path","kind"), row)) for row in rows]
    source_records = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
    case_ids_by_doc = {row["id"]: row.get("case_ids", []) for row in source_records}
    for item in items:
        item["case_ids"] = case_ids_by_doc.get(item["doc_id"], [])
        item["source_location"] = (item["label"].replace("art_", "Art ", 1) + " (structured text)"
                                   if item["path"].endswith(".xml") and item["label"].startswith("art_")
                                   else f'p.{item["page"]}')
    retriever = bm25s.BM25()
    retriever.index(bm25s.tokenize([x["text"] for x in items], show_progress=False))
    vectors = np.load(ART / "exact_vectors.npz")
    candidate_graph_dev = PROFILE == "candidate" and os.environ.get("ENABLE_CANDIDATE_GRAPH_DEV") == "1"
    reviewed_available = (ART / "reviewed_graph" / "graph_index.json").exists()
    graph = (CandidateDevelopmentGraph(info["corpus_hash"]) if candidate_graph_dev else
             CandidateReviewedGraph(info["corpus_hash"]) if PROFILE == "candidate" and reviewed_available else
             PilotGraph(info["corpus_hash"]) if PROFILE == "pilot" else None)
    state.update(info=info, lock=lock, client=client, collection=collection, db=db,
                 items=items, by_id={x["id"]: x for x in items}, bm25=retriever,
                 exact_ids=vectors["ids"], exact_vectors=vectors["vectors"],
                 graph=graph, graph_status="provisional_development" if candidate_graph_dev else
                 "author_reviewed" if isinstance(graph, CandidateReviewedGraph) else
                 "pilot_verified" if PROFILE == "pilot" else "disabled",
                 reranker=Reranker())
    state["runtime_fingerprint"] = runtime_fingerprint()


def runtime_fingerprint():
    files = ("search_api.py", "graph_retrieval.py", "evidence_packing.py",
             "reranker.py", "reranker_worker.py", "memory_status.py", "pipeline.py", "local_http.py", "model_lock.json",
             "model_selection.py", "evaluation_traces.py")
    hashes = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    selected = Path(os.path.relpath(lock_path(), HERE)).as_posix()
    hashes[selected] = hashlib.sha256(lock_path().read_bytes()).hexdigest()
    return hashes


@app.get("/health")
def health():
    return {"status": "ready", "corpus_hash": state["info"]["corpus_hash"],
            "evidence_trace_schema": "evidence_trace_v1",
            "runtime_fingerprint": state.get("runtime_fingerprint"),
            "model_digest": state["lock"]["generator"]["digest"],
            "model": state["lock"]["generator"]["name"],
            "embedding_model": state["info"]["model"],
            "embedding_digest": state["info"]["model_digest"],
            "service_endpoints": {"generator_ollama": OLLAMA, "embedding_ollama": EMBED_OLLAMA,
                                  "chroma": "http://127.0.0.1:8000"},
            "generator_options": GENERATOR_OPTIONS,
            "generation_settings": {"think": False, "format": "json", "keep_alive": GENERATOR_KEEP_ALIVE,
                                    **({"memory_mode": "isolated_reranker"} if LOW_MEMORY else {})},
            "profile": PROFILE,
            "graph_hash": state["graph"].index["graph_hash"] if state["graph"] else None,
            "graph_retrieval_policy": getattr(state["graph"], "retrieval_policy", "pilot-two-hop-v1") if state["graph"] else None,
            "graph_answer_evidence_policy": ASSESSMENT_PACKING_POLICY if isinstance(state["graph"], CandidateDevelopmentGraph) else None,
            "graph_status": state["graph_status"],
            "reranker_available": state["reranker"].available,
            "chunks": state["info"]["chunks"], "chroma_heartbeat": state["client"].heartbeat()}


def eligible_ids(jurisdiction: str | None, version: str | None) -> set[str]:
    return {x["id"] for x in state["items"] if
            (not jurisdiction or x["jurisdiction"] == jurisdiction) and
            (not version or x["version"] == version)}


def maybe_rerank(result: dict, query: str, enabled: bool) -> dict:
    if enabled:
        started = time.perf_counter()
        result["results"], result["reranker_status"] = state["reranker"].rerank(query, result["results"])
        result.setdefault("stage_timings_ms", {})["semantic_reranking"] = round(
            (time.perf_counter() - started) * 1000, 3)
    result.setdefault("stage_ids", {})["reranked_candidates"] = [x["id"] for x in result["results"]]
    return result


@lru_cache(maxsize=512)
def query_embedding(query: str) -> np.ndarray:
    """Reuse the pinned model's vector for repeated B/C/D development queries."""
    return embed(["search_query: " + query])[0]


@app.post("/expand")
def expand(req: SearchRequest):
    if state["graph"] is None:
        raise HTTPException(503, "Graph is not built for the candidate corpus")
    if req.corpus_hash and req.corpus_hash != state["info"]["corpus_hash"]:
        raise HTTPException(409, "Corpus fingerprint mismatch")
    baseline = search(req.model_copy(update={"mode": "hybrid", "top_k": 50}))
    seeds = [x["doc_id"] for x in baseline["results"][:10]]
    return state["graph"].expand(req.query, seeds,
        eligible_ids(req.jurisdiction, req.version), state["by_id"], limit=20)


@app.post("/search")
def search(req: SearchRequest):
    if req.corpus_hash and req.corpus_hash != state["info"]["corpus_hash"]:
        raise HTTPException(409, "Corpus fingerprint mismatch")
    eligible = eligible_ids(req.jurisdiction, req.version)
    if not eligible:
        return {"results": [], "corpus_hash": state["info"]["corpus_hash"],
                "stage_ids": {name: [] for name in ("retrieval_pool", "fusion_candidates", "reranked_candidates")}}
    if req.mode == "graph":
        if state["graph"] is None:
            raise HTTPException(503, "Graph is not built for the candidate corpus")
        baseline = search(req.model_copy(update={"mode": "hybrid", "top_k": 50}))
        seeds = [x["doc_id"] for x in baseline["results"][:10]]
        graph_started = time.perf_counter()
        expanded = state["graph"].expand(req.query, seeds, eligible, state["by_id"], limit=20)
        stage_timings = dict(baseline.get("stage_timings_ms", {}))
        stage_timings["graph_retrieval"] = round((time.perf_counter() - graph_started) * 1000, 3)
        ranks = {}
        for method, ids in (("baseline", [x["id"] for x in baseline["results"]]),
                            ("graph", [x["id"] for x in expanded["candidates"]])):
            for rank, chunk_id in enumerate(ids, 1):
                item = ranks.setdefault(chunk_id, {"score": 0.0, "methods": []})
                item["score"] += 1 / (60 + rank)
                item["methods"].append(method)
        ordered = sorted(ranks, key=lambda i: (-ranks[i]["score"], i))[:req.top_k]
        stages = {"baseline_" + key: value for key, value in baseline["stage_ids"].items()}
        stages["graph_expansion"] = [x["id"] for x in expanded["candidates"]]
        stages["bundle_pool"] = list(dict.fromkeys(key for bundle in expanded.get("assessment_bundles", [])
                                                   for key in bundle["support_chunks"]))
        stages["retrieval_pool"] = list(dict.fromkeys(baseline["stage_ids"]["retrieval_pool"] +
                                                       stages["graph_expansion"] + stages["bundle_pool"]))
        stages["fusion_candidates"] = ordered
        return maybe_rerank({"corpus_hash": state["info"]["corpus_hash"],
                "stage_timings_ms": stage_timings,
                "stage_ids": stages,
                "graph_hash": expanded["graph_hash"], "graph_paths": expanded["paths"],
                "assessment_bundles": expanded.get("assessment_bundles", []),
                "graph_retrieval_policy": expanded.get("retrieval_policy", "pilot-two-hop-v1"),
                "results": [{**state["by_id"][i], **ranks[i]} for i in ordered]}, req.query, req.rerank)
    dense = []
    lexical = []
    stage_timings = {}
    if req.mode in ("dense", "hybrid", "exact"):
        stage_started = time.perf_counter()
        vector = query_embedding(req.query)
        stage_timings["embedding"] = round((time.perf_counter() - stage_started) * 1000, 3)
        if req.mode == "exact":
            matrix = state["exact_vectors"]
            score = matrix @ vector / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(vector) + 1e-12)
            dense = [str(state["exact_ids"][i]) for i in np.argsort(-score) if str(state["exact_ids"][i]) in eligible][:50]
        else:
            stage_started = time.perf_counter()
            filters = []
            if req.jurisdiction: filters.append({"jurisdiction": req.jurisdiction})
            if req.version: filters.append({"version": req.version})
            where = {"$and": filters} if len(filters) > 1 else (filters[0] if filters else None)
            result = state["collection"].query(query_embeddings=[vector.tolist()],
                n_results=min(50, len(eligible)), where=where, include=["distances"])
            dense = result["ids"][0]
            stage_timings["vector_retrieval"] = round((time.perf_counter() - stage_started) * 1000, 3)
    if req.mode in ("bm25", "hybrid"):
        stage_started = time.perf_counter()
        indices, _ = state["bm25"].retrieve(bm25s.tokenize([req.query], show_progress=False),
                                              k=min(len(state["items"]), 100))
        lexical = [state["items"][int(i)]["id"] for i in indices[0]
                   if state["items"][int(i)]["id"] in eligible][:50]
        stage_timings["lexical_retrieval"] = round((time.perf_counter() - stage_started) * 1000, 3)
    ranks = {}
    article_ids = {m.group(1).lower() for m in re.finditer(r"\b(?:Article|Art\.?|Section)\s+(\d+[A-Za-z]?)\b", req.query, re.I)}
    structure = [x["id"] for x in state["items"] if x["id"] in eligible and
                 x["kind"] == "constitution" and
                 any(x["label"] == prefix + article for article in article_ids
                     for prefix in ("article_", "art_", "section_"))]
    for method, ids in (("dense", dense), ("bm25", lexical),
                        ("structure", structure if req.mode == "hybrid" else [])):
        for rank, chunk_id in enumerate(ids, 1):
            record = ranks.setdefault(chunk_id, {"score": 0.0, "methods": []})
            record["score"] += (2 if method == "structure" else 1) / (60 + rank)
            record["methods"].append(method)
    ordered = sorted(ranks, key=lambda i: (-ranks[i]["score"], i))[:req.top_k]
    return maybe_rerank({"corpus_hash": state["info"]["corpus_hash"],
            "stage_timings_ms": stage_timings,
            "stage_ids": {"dense_candidates": dense, "bm25_candidates": lexical,
                          "structure_candidates": structure if req.mode == "hybrid" else [],
                          "retrieval_pool": list(ranks), "fusion_candidates": ordered},
            "results": [{**state["by_id"][i], **ranks[i]} for i in ordered]}, req.query, req.rerank)


def named_article_jurisdiction(question, jurisdictions, request_jurisdiction=None):
    """Resolve explicit country scope from the question, never from benchmark gold.

    A single-article shortcut is inappropriate when country scope is absent or
    spans multiple countries. In those cases retain the normal ranked packer.
    """
    mentioned = {country for country in jurisdictions if re.search(
        r"(?<!\w)" + re.escape(country) + r"(?!\w)", question, re.I)}
    if len(mentioned) > 1:
        return None
    if mentioned:
        country = next(iter(mentioned))
        return country if request_jurisdiction in (None, country) else None
    return request_jurisdiction


@app.post("/answer")
def answer(req: AnswerRequest):
    total_started = time.perf_counter()
    if req.corpus_hash and req.corpus_hash != state["info"]["corpus_hash"]:
        raise HTTPException(409, "Corpus fingerprint mismatch")
    if req.reset_query_caches:
        query_embedding.cache_clear()
        state["reranker"].clear_cache()
    modes = {"A": None, "B": "dense", "C": "hybrid", "D": "graph"}
    if req.system == "D" and state["graph"] is None:
        raise HTTPException(503, "System D requires a graph built for this corpus")
    mode = modes[req.system]
    retrieval_started = time.perf_counter()
    retrieved = None if mode is None else search(SearchRequest(query=req.question, mode=mode,
        jurisdiction=req.jurisdiction, version=req.version, top_k=50,
        rerank=req.system in "CD"))
    retrieval_latency = None if mode is None else round(time.perf_counter() - retrieval_started, 6)
    packing_started = time.perf_counter()
    candidates = [] if retrieved is None else retrieved["results"]
    evidence_policy = "ranked"
    named_articles = {m.group(1).lower() for m in re.finditer(r"\b(?:Article|Art\.?|Section)\s+(\d+[A-Za-z]?)\b", req.question, re.I)}
    case_named = bool(re.search(r"\bKI\s*\d{1,3}\s*[/\-]\s*\d{2}\b", req.question, re.I))
    comparative = bool(re.search(r"\b(compare|versus|vs\.?|between|alongside|relation to)\b", req.question, re.I))
    judgment_query = bool(re.search(r"\b(?:court|judgment|case|dispute|applicant|municipality|proceedings|claim|licen[cs]e)\b", req.question, re.I))
    article_jurisdiction = named_article_jurisdiction(
        req.question, {x["jurisdiction"] for x in state["items"]}, req.jurisdiction)
    if (req.system in "CD" and len(named_articles) == 1 and not case_named and
            not comparative and not judgment_query and article_jurisdiction is not None):
        targeted = [x for x in candidates if x["kind"] == "constitution" and
                    x["jurisdiction"] == article_jurisdiction and
                    x["label"] in {prefix + next(iter(named_articles))
                                   for prefix in ("article_", "art_", "section_")}]
        if targeted:
            candidates = sorted(targeted, key=lambda x: (x["doc_id"], x["page"], x["start"]))
            evidence_policy = "single_named_article"
    selected_assessments = []
    if (req.system == "D" and isinstance(state["graph"], CandidateDevelopmentGraph)
            and evidence_policy == "ranked"):
        evidence, used, selected_assessments = pack_assessment_bundles(
            candidates, retrieved.get("assessment_bundles", []), state["by_id"], comparative)
        evidence_policy = ASSESSMENT_PACKING_POLICY if selected_assessments else "ranked"
    else:
        evidence, used = pack_ranked(candidates)
    stages = dict(retrieved["stage_ids"]) if retrieved else {}
    stages["packing_candidates"] = [x["id"] for x in candidates]
    stages["final_context"] = [x["id"] for x in evidence]
    evidence_trace = capture_trace(stages, state["by_id"])
    packing_latency = None if mode is None else round(time.perf_counter() - packing_started, 6)
    parts = [f'[E{i}] {x["path"]} {x["source_location"]} span={x["id"]}\n{x["text"]}'
             for i, x in enumerate(evidence, 1)]
    if req.system == "A":
        prompt = ("Answer the factual research question using only your existing knowledge. "
                  "No documents are supplied. Preserve attribution, qualifications, and distinct outcomes. "
                  + PRESUPPOSITION_GUARD +
                  "If you cannot answer reliably, say you do not know and set abstained to true; "
                  "do not invent a specific judgment or finding. "
                  "Return JSON with keys answer (string), abstained (boolean), claims (array of strings), "
                  "citations (array of E identifiers). Citations must be an empty array.\n\n"
                  f"Question: {req.question}")
    else:
        prompt = ("Answer the factual research question. Preserve attribution, qualifications, and distinct outcomes. "
                  + PRESUPPOSITION_GUARD +
                  "When the question names an exact article, answer from that article's text first; "
                  "do not replace its specific conditions with a general limitation rule from another article. "
                  "State each explicit condition or exception needed to answer the question. "
                  "Return JSON with keys answer (string), abstained (boolean), claims (array of strings), "
                  "citations (array of E identifiers). Cite only evidence supplied below. "
                  "When evidence is insufficient, say so and set abstained to true.\n\n"
                  f"Question: {req.question}\n\nEvidence:\n" + ("\n\n".join(parts) or "None"))
    if LOW_MEMORY:
        state["reranker"].release()
    models = {x["name"]: x["digest"] for x in generator_api("/api/tags")["models"]}
    model = state["lock"]["generator"]["name"]
    if models.get(model) != state["lock"]["generator"]["digest"]:
        raise HTTPException(503, "Pinned generator model is unavailable or changed")
    options = dict(GENERATOR_OPTIONS)
    payload = {"model": model, "prompt": prompt, "stream": False, "format": "json",
               "options": options, "keep_alive": GENERATOR_KEEP_ALIVE}
    payload["think"] = False
    started = time.perf_counter()
    result = generator_api("/api/generate", payload)
    generator_http_latency = round(time.perf_counter() - started, 6)
    parse_error = False
    try:
        parsed = json.loads(result["response"])
        if not isinstance(parsed, dict):
            raise ValueError("Generator response is not an object")
    except (ValueError, KeyError):
        parse_error = True
        parsed = {"answer": result.get("response", ""), "abstained": False,
                  "claims": [], "citations": []}
    valid_citations = {f"E{i}" for i in range(1, len(evidence) + 1)}
    emitted = parsed.get("citations", [])
    citations = [] if bool(parsed.get("abstained", False)) else [
        x for x in (emitted if isinstance(emitted, list) else []) if isinstance(x, str) and x in valid_citations]
    run = {"run_id": uuid.uuid4().hex, "system": req.system, "question": req.question,
           "evidence_trace": evidence_trace,
           "raw_response": result.get("response", ""), "generation_parse_error": parse_error,
           "raw_citations": parsed.get("citations", []),
           "request_filters": {"jurisdiction": req.jurisdiction, "version": req.version},
           "query_cache_policy": "cleared_per_request" if req.reset_query_caches else "shared",
           "generation_settings": {"think": payload.get("think"), "format": "json",
                                   "keep_alive": GENERATOR_KEEP_ALIVE,
                                   **({"memory_mode": "isolated_reranker"} if LOW_MEMORY else {})},
           "ollama_timings": {key: result.get(key) for key in (
               "total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration",
               "eval_count", "eval_duration", "done_reason")},
           "runtime_fingerprint": state.get("runtime_fingerprint") or runtime_fingerprint(),
           "answer": str(parsed.get("answer", "")), "abstained": bool(parsed.get("abstained", False)),
           "claims": parsed.get("claims", []), "citations": citations,
           "cited_passages": [{"citation": key, "span_id": evidence[int(key[1:]) - 1]["id"],
                               "quote": evidence[int(key[1:]) - 1]["text"]} for key in citations],
           "citation_support_checked": False,
           "evidence": [{"id": x["id"], "doc_id": x["doc_id"], "page": x["page"]} for x in evidence],
           "retrieval_mode": mode, "reranker": retrieved.get("reranker_status") if retrieved else None,
           "evidence_policy": evidence_policy,
           "named_article_jurisdiction": article_jurisdiction if evidence_policy == "single_named_article" else None,
           "selected_assessments": selected_assessments,
           "model": model, "model_digest": models[model],
           "embedding_model": state["info"]["model"],
           "embedding_digest": state["info"]["model_digest"],
           "service_endpoints": {"generator_ollama": OLLAMA, "embedding_ollama": EMBED_OLLAMA,
                                 "chroma": "http://127.0.0.1:8000"},
           "generator_options": options, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
           "collection": state["info"]["collection"], "extraction": state["info"]["extraction"],
           "corpus_hash": state["info"]["corpus_hash"],
           "graph_hash": state["graph"].index["graph_hash"] if req.system == "D" and state["graph"] else None,
           "graph_retrieval_policy": retrieved.get("graph_retrieval_policy") if req.system == "D" and retrieved else None,
           "graph_status": state["graph_status"] if req.system == "D" else None,
           "evidence_token_estimate": used,
           "stage_timings_ms": retrieved.get("stage_timings_ms", {}) if retrieved else {},
           "retrieval_latency_seconds": retrieval_latency,
           "packing_latency_seconds": packing_latency,
           "generator_http_seconds": generator_http_latency,
           "latency_seconds": round(time.perf_counter() - started, 3),
           "total_latency_seconds": round(time.perf_counter() - total_started, 3)}
    folder = ART / "runs"; folder.mkdir(exist_ok=True)
    (folder / (run["run_id"] + ".json")).write_text(json.dumps(run, indent=2), encoding="utf-8")
    return run
