"""Lock and collect a new sequential A-D experiment; never imports previous answers."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import random
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from evaluation_core import ROOT, BENCH, Gold, canonical, load, sha, verify_hash
from evaluate_benchmark import SUPPLEMENT, validate_bundle, write_json
from local_http import json_request
from model_selection import load_lock

BASE = os.environ.get("THESIS_API_URL", "http://127.0.0.1:8001").rstrip("/")
CALIBRATION = ["pilot_kosovo_001", "dev_kosovo_003", "dev_kosovo_005",
               "dev_kosovo_011", "dev_comparative_002", "dev_kosovo_015"]
CODE = ("run_experiment.py", "evaluation_core.py", "evaluate_benchmark.py",
        "evaluation_traces.py", "local_http.py")
CONFIG_KEYS = ("model_digest", "generator_options", "runtime_fingerprint", "corpus_hash")


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def schedule(ids, repetition=0):
    # Balanced Latin rotation over complete blocks of four questions.
    return [{"question_id": qid, "system": "ABCD"[(i + j + repetition) % 4]}
            for i, qid in enumerate(ids) for j in range(4)]


def stability_subset(gold):
    # Preselect five per batch: one per Kosovo category and one comparative/negative.
    # Decisions depend only on frozen design metadata, never response quality.
    groups = {}
    for q in gold.questions.values():
        if q["split"] == "final_test":
            groups.setdefault(q["batch"], []).append(q)
    rng = random.Random(20261031)
    chosen = []
    for batch, questions in sorted(groups.items()):
        kosovo = [q for q in questions if q["answerable"] and "kosovo" in q["track"].lower()]
        for category in sorted({q["category"] for q in kosovo}):
            pool = sorted(q["question_id"] for q in kosovo if q["category"] == category)
            chosen.append(rng.choice(pool))
        extra = [q for q in questions if (not q["answerable"] if batch % 2 == 0
                                          else "constitution" in q["track"].lower() and q["answerable"])]
        chosen.append(rng.choice(sorted(q["question_id"] for q in extra)))
    if len(chosen) != 20 or len(set(chosen)) != 20:
        raise ValueError("Stability design no longer selects 20 distinct questions")
    return chosen


def health():
    return json_request(BASE + "/health", timeout=30)


def answer_request(payload):
    return json_request(BASE + "/answer", canonical(payload), timeout=1800)


def check_health(gold, value):
    if (value.get("profile") != "candidate" or value.get("corpus_hash") != gold.manifest["corpus_hash"] or
            value.get("graph_hash") != gold.manifest["graph_freeze_hash"] or
            value.get("graph_status") != "author_reviewed" or not value.get("reranker_available") or
            value.get("evidence_trace_schema") != "evidence_trace_v1"):
        raise ValueError("API must serve the frozen candidate corpus, reviewed graph, reranker and native traces")
    for name, digest in (value.get("runtime_fingerprint") or {}).items():
        if file_hash(ROOT / "derived" / name) != digest:
            raise ValueError(f"Restart API: loaded {name} differs from disk")
    if not value.get("runtime_fingerprint"):
        raise ValueError("Restart API to load runtime provenance")
    selected = load_lock()["generator"]
    if value.get("model") != selected["name"] or value.get("model_digest") != selected["digest"]:
        raise ValueError("Running API generator differs from the effective model lock")


def make_lock(gold, scope, value):
    check_health(gold, value)
    if scope == "main":
        needed = {qid for qid, q in gold.questions.items() if q["split"] == "final_test" and q["answerable"]}
        if not gold.units_hash or set(gold.units) != needed:
            raise ValueError("Main run needs the 64 approved final-test atomic-unit records")
    ids = CALIBRATION if scope == "calibration" else [qid for split in ("pilot", "development", "final_test")
                                                    for qid in sorted(gold.questions) if gold.questions[qid]["split"] == split]
    paths = [ROOT / "derived/artifacts/candidate" / name for name in (
        "build.json", "source_manifest.json", "lookup.sqlite3", "exact_vectors.npz", "reviewed_graph/graph_index.json")]
    paths += [p for p in (ROOT / "derived/models/qwen3-reranker-0.6b").iterdir() if p.is_file()]
    lock = {
        "schema": "benchmark_experiment_lock_v1", "status": "frozen", "scope": scope,
        "experiment_id": uuid.uuid4().hex, "inventory_hash": gold.manifest["inventory_hash"],
        "scoring_units_hash": gold.units_hash, "graph_hash": gold.manifest["graph_freeze_hash"],
        "supplement_sha256": sha(SUPPLEMENT.read_text(encoding="utf-8").encode()),
        "configuration": {key: value[key] for key in CONFIG_KEYS},
        "generation_settings": value["generation_settings"],
        "service_endpoints": value["service_endpoints"],
        "embedding_model": value["embedding_model"],
        "embedding_digest": value["embedding_digest"],
        "client_api_url": BASE,
        "model_lock": load_lock(),
        "evaluator_files_sha256": {name: file_hash(ROOT / "derived" / name) for name in CODE},
        "data_files_sha256": {p.relative_to(ROOT).as_posix(): file_hash(p) for p in sorted(paths)},
        "request_filters": {"jurisdiction": None, "version": None},
        "filter_policy": "All systems search the same frozen 66 documents; no gold-derived filters",
        "query_cache_policy": "cleared_per_request", "concurrency": 1,
        "warmup_question": "What does a constitutional court decide?",
        "warmup_policy": ("One excluded fresh C request per collection invocation; model loads per request, query caches cleared"
                          if value["generation_settings"].get("memory_mode") == "isolated_reranker" else
                          "One excluded fresh C request per collection invocation; models warm, query caches cleared"),
        "ordering": "ABCD cyclic Latin rotation by question and repetition; sequential requests",
        "question_ids": ids, "question_hashes": {qid: sha(canonical(gold.questions[qid])) for qid in ids},
        "schedule": schedule(ids),
        "stability_question_ids": stability_subset(gold) if scope == "main" else [],
        "stability_policy": "Three additional runs of the preselected 20 questions; each has a separate bundle",
        "environment": {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
                        "packages": {name: importlib.metadata.version(name) for name in
                            ("chromadb", "bm25s", "torch", "transformers", "numpy", "fastapi", "pydantic")}},
        "limitations": (["Sequential model-load timing; do not compare latency with warm-model runs"
                         if value["generation_settings"].get("memory_mode") == "isolated_reranker" else
                         "Sequential warm-model timing; dedicated cold-start and memory profiling are separate"] +
                        ["Calibration is exploratory and never replaces any response in the fresh main run"]),
    }
    lock["lock_hash"] = sha(canonical(lock))
    return lock


def verify_lock(gold, lock, value=None, data=True):
    verify_hash(lock, "lock_hash")
    if lock["status"] != "frozen" or lock["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Invalid experiment inventory")
    if lock["scoring_units_hash"] != gold.units_hash:
        raise ValueError("Scoring units changed after lock")
    if "model_lock" in lock and lock["model_lock"] != load_lock():
        raise ValueError("Effective model lock changed after experiment lock")
    if lock.get("client_api_url") and lock["client_api_url"] != BASE:
        raise ValueError("Client API URL changed after experiment lock")
    if lock["supplement_sha256"] != sha(SUPPLEMENT.read_text(encoding="utf-8").encode()):
        raise ValueError("Scoring supplement changed after lock")
    for qid, digest in lock["question_hashes"].items():
        if sha(canonical(gold.questions[qid])) != digest:
            raise ValueError("Question changed after lock")
    for name, digest in lock["evaluator_files_sha256"].items():
        if file_hash(ROOT / "derived" / name) != digest:
            raise ValueError(f"Code changed after lock: {name}")
    if data:
        for name, digest in lock["data_files_sha256"].items():
            if file_hash(ROOT / name) != digest:
                raise ValueError(f"Retrieval data or reranker changed after lock: {name}")
    if value is not None:
        check_health(gold, value)
        if ({key: value[key] for key in CONFIG_KEYS} != lock["configuration"] or
                value["generation_settings"] != lock["generation_settings"]):
            raise ValueError("Running API differs from experiment lock")
        for field in ("service_endpoints", "embedding_model", "embedding_digest"):
            if field in lock and value.get(field) != lock[field]:
                raise ValueError(f"Running API {field} differs from experiment lock")


def request_for(gold, lock, item):
    return {"question": gold.questions[item["question_id"]]["question"], "system": item["system"],
            **lock["request_filters"], "corpus_hash": lock["configuration"]["corpus_hash"],
            "reset_query_caches": True}


def validate_response(gold, lock, record):
    run = record["run"]
    if lock.get("model_lock") and run.get("model") != lock["model_lock"]["generator"]["name"]:
        raise ValueError("Response generator differs from experiment lock")
    if ({key: run[key] for key in CONFIG_KEYS} != lock["configuration"] or
            run["generation_settings"] != lock["generation_settings"] or
            run["request_filters"] != lock["request_filters"] or
            run["query_cache_policy"] != lock["query_cache_policy"]):
        raise ValueError("Response differs from locked request/runtime settings")
    for field in ("service_endpoints", "embedding_model", "embedding_digest"):
        if field in lock and run.get(field) != lock[field]:
            raise ValueError(f"Response {field} differs from experiment lock")
    if run["system"] in "CD" and (not run.get("reranker") or "unavailable" in run["reranker"]):
        raise ValueError("Configured reranker did not run")
    if run["system"] == "D" and (run.get("graph_hash") != lock["graph_hash"] or run.get("graph_status") != "author_reviewed"):
        raise ValueError("D used a different graph")
    bundle = {"schema": "benchmark_runs_v1", "purpose": "development_validation" if lock["scope"] == "calibration" else "final_evaluation",
              "inventory_hash": gold.manifest["inventory_hash"], "records": [record]}
    validate_bundle(gold, bundle, lock)


def collect(gold, lock, folder, repetition=0, resume=False, max_requests=None):
    if max_requests is not None and max_requests < 1:
        raise ValueError("--max-requests must be positive")
    verify_lock(gold, lock, health())
    if repetition and (lock["scope"] != "main" or repetition not in (1, 2, 3)):
        raise ValueError("Only main experiments have stability repetitions 1-3")
    plan = lock["schedule"] if not repetition else schedule(lock["stability_question_ids"], repetition)
    output = folder / (f"repeat_{repetition}" if repetition else "run")
    if output.exists() and not resume:
        raise ValueError("Collection already exists; choose a new experiment or explicitly resume this one")
    output.mkdir(parents=True, exist_ok=True)
    ledger = output / "responses.jsonl"
    records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()] if ledger.exists() else []
    if len(records) > len(plan):
        raise ValueError("Journal exceeds schedule")
    seen = set()
    for i, record in enumerate(records):
        if (record["experiment_id"] != lock["experiment_id"] or record["lock_hash"] != lock["lock_hash"] or
                record["repetition"] != repetition or record["sequence"] != i or
                {"question_id": record["question_id"], "system": record["run"]["system"]} != plan[i] or
                record["run"]["run_id"] in seen):
            raise ValueError("Journal is not a unique ordered prefix of this experiment")
        validate_response(gold, lock, record)
        seen.add(record["run"]["run_id"])
    if len(records) < len(plan):
        warmup = answer_request({"question": lock["warmup_question"], "system": "C",
                             **lock["request_filters"], "corpus_hash": lock["configuration"]["corpus_hash"],
                             "reset_query_caches": True})
        write_json(output / f"warmup_{uuid.uuid4().hex}.json", warmup, protect=True)
        print("Excluded warmup complete; collecting fresh responses", flush=True)
    stop = len(plan) if max_requests is None else min(len(plan), len(records) + max_requests)
    for i in range(len(records), stop):
        item = plan[i]
        verify_lock(gold, lock, health(), data=False)
        started = time.perf_counter()
        received_at = datetime.now(timezone.utc).isoformat()
        run = answer_request(request_for(gold, lock, item))
        record = {"question_id": item["question_id"], "provenance": "native_trace",
                  "experiment_id": lock["experiment_id"], "lock_hash": lock["lock_hash"],
                  "sequence": i, "repetition": repetition, "request_started_utc": received_at,
                  "client_latency_seconds": round(time.perf_counter() - started, 3), "run": run}
        # Preserve even an invalid response separately before failing. No silent retries or substitutions.
        write_json(output / "raw" / f"{i:04d}_{run['run_id']}.json", record, protect=True)
        if run["system"] != item["system"] or run["run_id"] in seen:
            raise ValueError("Unexpected or duplicate response")
        validate_response(gold, lock, record)
        with ledger.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
        records.append(record)
        seen.add(run["run_id"])
        print(f"{i+1}/{len(plan)} {item['question_id']} {item['system']} {record['client_latency_seconds']}s", flush=True)
    if len(records) < len(plan):
        print(json.dumps({"complete": False, "responses": len(records), "planned": len(plan),
                          "journal": str(ledger)}), flush=True)
        return
    verify_lock(gold, lock, health())
    bundle = {"schema": "benchmark_runs_v1", "purpose": "development_validation" if lock["scope"] == "calibration" else "final_evaluation",
              "inventory_hash": gold.manifest["inventory_hash"], "experiment_id": lock["experiment_id"],
              "lock_hash": lock["lock_hash"], "repetition": repetition,
              "limitations": lock["limitations"], "records": records}
    validate_bundle(gold, bundle, lock)
    write_json(output / "responses.json", bundle, protect=True)
    print(json.dumps({"complete": True, "responses": len(records), "output": str(output)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("lock", "collect", "check"))
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--scope", choices=("calibration", "main"), default="calibration")
    parser.add_argument("--units", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--repetition", type=int, default=0)
    parser.add_argument("--max-requests", type=int, help="Stop after this many new saved responses; resume for the next batch")
    args = parser.parse_args()
    gold = Gold(units_path=args.units)
    path = args.experiment / "experiment_lock.json"
    if args.command == "lock":
        if args.experiment.exists():
            raise ValueError("New lock requires a new experiment directory; historical runs cannot be reused")
        lock = make_lock(gold, args.scope, health())
        write_json(path, lock, protect=True)
        print(json.dumps({"lock_hash": lock["lock_hash"], "responses_planned": len(lock["schedule"])}))
    elif args.command == "collect":
        collect(gold, load(path), args.experiment, args.repetition, args.resume, args.max_requests)
    else:
        verify_lock(gold, load(path), health())
        print("Configuration lock verified")


if __name__ == "__main__":
    main()
