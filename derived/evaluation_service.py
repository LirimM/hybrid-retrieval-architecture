"""Optional research routes sharing the same three-process local architecture.

The original /answer implementation and runtime files are unchanged. Research
controls have a separate schema and cannot masquerade as A–D main responses.
"""
from __future__ import annotations

import asyncio
import gc
import hashlib
import json
import os
import time
import uuid
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, Field

import search_api as base
from evaluation_controls import CONTROLS, ControlIndex, oracle_context, pack_control
from evaluation_core import Gold
from evaluation_traces import capture

app = base.app
serial = asyncio.Lock()
FILES = ("evaluation_service.py", "evaluation_controls.py", "performance_measurements.py")
LOADED = {name: hashlib.sha256((base.HERE / name).read_bytes()).hexdigest() for name in FILES}


@app.middleware("http")
async def sequential(request, call_next):
    # Synchronous handlers otherwise run in FastAPI's thread pool concurrently.
    async with serial:
        return await call_next(request)


@app.get("/research/health")
def health():
    return {**base.health(), "research_files": LOADED, "pid": os.getpid(), "controls": CONTROLS,
            "active_graph_citations": False, "concurrency": 1}


class ControlRequest(BaseModel):
    control: str
    question: str = Field(min_length=2)
    question_id: str | None = None
    generate: bool = False


def rag_prompt(question, evidence):
    parts = [f'[E{i}] {x["path"]} {x["source_location"]} span={x["id"]}\n{x["text"]}' for i, x in enumerate(evidence, 1)]
    return ("Answer the factual research question. Preserve attribution, qualifications, and distinct outcomes. "
            + base.PRESUPPOSITION_GUARD +
            "When the question names an exact article, answer from that article's text first; "
            "do not replace its specific conditions with a general limitation rule from another article. "
            "State each explicit condition or exception needed to answer the question. "
            "Return JSON with keys answer (string), abstained (boolean), claims (array of strings), "
            "citations (array of E identifiers). Cite only evidence supplied below. "
            "When evidence is insufficient, say so and set abstained to true.\n\n"
            f"Question: {question}\n\nEvidence:\n" + ("\n\n".join(parts) or "None"))


def check_loaded():
    for name, digest in LOADED.items():
        if hashlib.sha256((base.HERE / name).read_bytes()).hexdigest() != digest:
            raise HTTPException(409, f"Research service needs restart after changing {name}")
    if base.runtime_fingerprint() != base.state["runtime_fingerprint"]:
        raise HTTPException(409, "Core API needs restart after code changes")


@app.post("/research/control")
def control(req: ControlRequest):
    check_loaded()
    if req.control not in CONTROLS:
        raise HTTPException(422, "Unknown control")
    started = time.perf_counter()
    oracle = None
    if req.control == "gold_context":
        gold = Gold()
        if req.question_id not in gold.questions or gold.questions[req.question_id]["question"] != req.question:
            raise HTTPException(422, "Oracle needs an exact approved question identity")
        q = gold.questions[req.question_id]
        # Final oracle is deliberately gated by a locked final research experiment.
        if q["split"] == "final_test" and os.environ.get("ENABLE_FINAL_RESEARCH") != gold.manifest["inventory_hash"]:
            raise HTTPException(409, "Final oracle disabled; create/check the final research lock first")
        oracle = oracle_context(gold, q)
        evidence, used = oracle["evidence"], oracle["tokens"]
        retrieved, selected = {"stage_ids": {"oracle_context": [x["id"] for x in evidence], "final_context": [x["id"] for x in evidence]}}, []
    else:
        evidence, used, retrieved, selected = pack_control(base, req.control, req.question)
    lookup = {**base.state["by_id"], **{x["id"]: x for x in evidence}}
    out = {"schema": "benchmark_control_response_v1", "run_id": uuid.uuid4().hex, "control": req.control,
           "question": req.question, "question_id": req.question_id, "corpus_hash": base.state["info"]["corpus_hash"],
           "graph_hash": base.state["graph"].index["graph_hash"], "research_files": LOADED,
           "runtime_fingerprint": base.state["runtime_fingerprint"], "oracle_status": oracle["status"] if oracle else None,
           "oracle_set_id": oracle["set_id"] if oracle else None, "selected_assessments": selected,
           "evidence_trace": capture(retrieved["stage_ids"], lookup), "evidence_token_estimate": used,
           "retrieval_seconds": time.perf_counter() - started, "request_filters": {"jurisdiction": None, "version": None},
           "operational_equivalence": retrieved.get("operational_equivalence"),
           "generation": None}
    if req.generate and (not oracle or oracle["status"] == "ready"):
        prompt = rag_prompt(req.question, evidence)
        model = base.state["lock"]["generator"]
        tags = {r["name"]: r["digest"] for r in base.generator_api("/api/tags")["models"]}
        if tags.get(model["name"]) != model["digest"]:
            raise HTTPException(409, "Pinned generator changed")
        payload = {"model": model["name"], "prompt": prompt, "stream": False, "format": "json",
                   "options": dict(base.GENERATOR_OPTIONS), "keep_alive": "30m"}
        payload["think"] = False
        before = time.perf_counter()
        response = base.generator_api("/api/generate", payload)
        try:
            parsed = json.loads(response["response"])
            if not isinstance(parsed, dict):
                raise ValueError("Not a JSON object")
            parse_error = False
        except (ValueError, KeyError):
            parsed, parse_error = None, True
        out["generation"] = {"raw_response": response.get("response"), "parsed": parsed,
            "parse_error": parse_error, "model_digest": model["digest"], "generator_options": payload["options"],
            "generation_settings": {k: payload.get(k) for k in ("think", "format", "keep_alive")},
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "generation_seconds": time.perf_counter() - before,
            "ollama_timings": {k: response.get(k) for k in ("load_duration", "prompt_eval_duration", "prompt_eval_count", "eval_duration", "eval_count", "total_duration", "done_reason")}}
    out["total_seconds"] = time.perf_counter() - started
    folder = base.ART / "research_runs"; folder.mkdir(exist_ok=True)
    (folder / (out["run_id"] + ".json")).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


@app.post("/research/reset")
def reset_models():
    """Model-cold reset, not an OS page-cache flush or cold service restart."""
    check_loaded()
    base.query_embedding.cache_clear()
    reranker = base.state["reranker"]
    reranker.model = None; reranker.tokenizer = None; reranker.score_cache.clear()
    gc.collect()
    services = [(base.generator_api, base.state["lock"]["generator"]["name"]),
                (base.api, base.state["info"]["model"])]
    for service, name in services:
        service("/api/generate", {"model": name, "keep_alive": 0})
    # Ollama can acknowledge unload before /api/ps removes the model. The
    # measurement starts only after this bounded readiness check succeeds.
    started = time.monotonic()
    while True:
        resident = [(name, service("/api/ps").get("models", [])) for service, name in services]
        if not any(row.get("name", row.get("model")) == name for name, rows in resident for row in rows):
            break
        if time.monotonic() - started >= 10:
            raise HTTPException(409, "Pinned Ollama model is still resident after unload readiness timeout")
        time.sleep(.1)
    return {"condition": "model_cold", "verified_unloaded": [name for _, name in services], "reranker_unloaded": reranker.model is None,
            "os_page_cache_flushed": False, "services_restarted": False,
            "unload_readiness_wait_seconds": time.monotonic() - started}
