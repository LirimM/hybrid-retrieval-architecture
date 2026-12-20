"""Immutable controls/performance locks and append-only fresh collection.

Examples: lock --experiment research_calibration_v1; controls --experiment ...;
performance --experiment ...; check --experiment ... . No final runs by default.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import platform
import sys
import time
import uuid
from collections import Counter
from pathlib import Path

from evaluation_core import ROOT, BENCH, Gold, TOKEN, canonical, evidence_score, load, sha, verify_hash
from evaluation_controls import CONTROLS
from local_http import json_request
from performance_measurements import MemoryMonitor, listener_pids, timing_summary
from run_experiment import CALIBRATION, CODE, file_hash, make_lock, verify_lock, schedule

BASE = os.environ.get("THESIS_API_URL", "http://127.0.0.1:8001").rstrip("/")
HOME = ROOT / "derived/artifacts/candidate/experiments"
SUPPLEMENT = BENCH / "evaluation_controls_supplement_v1.md"
EXTRA = ("evaluation_controls.py", "evaluation_service.py", "performance_measurements.py", "run_research_measurements.py", "profile_index_construction.py", "record_curation_effort.py")


def call(path, payload=None, timeout=1200):
    return json_request(BASE + path, None if payload is None else canonical(payload), timeout=timeout)


def save(path, value):
    content = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if path.exists():
        raise ValueError(f"Refusing to overwrite {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def safe_folder(name):
    if not name or Path(name).name != name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in name):
        raise ValueError("Use a simple experiment directory name")
    return HOME / name


def lock_experiment(gold, scope):
    health = call("/research/health")
    base_lock = make_lock(gold, scope, health)
    if health["research_files"] != {name: file_hash(ROOT / "derived" / name) for name in health["research_files"]}:
        raise ValueError("Loaded research code differs from disk")
    question_ids = base_lock["question_ids"]
    lock = {"schema": "research_measurement_lock_v1", "experiment_id": uuid.uuid4().hex,
            "base_experiment_lock": base_lock, "research_files": {name: file_hash(ROOT / "derived" / name) for name in EXTRA},
            "supplement_sha256": file_hash(SUPPLEMENT), "question_ids": question_ids,
            "controls": list(CONTROLS), "control_schedule": [{"question_id": qid, "control": ctrl, "generate": ctrl == "gold_context"}
                for i, qid in enumerate(question_ids) for ctrl in (*CONTROLS[i % 5:], *CONTROLS[:i % 5])],
            "performance_question_ids": base_lock["stability_question_ids"] if scope == "main" else [CALIBRATION[0]],
            "performance_conditions": ["model_cold", "warm"],
            "performance_policy": "For each scheduled question/system, unload pinned Ollama models and reranker before model_cold. Immediately follow with same system/question warm; clear query/score caches for both. OS caches/framework/services retained. Observe residency and token counts.",
            "memory_sampling_seconds": .25, "concurrency": 1,
            "curation_effort": {"minutes": None, "status": "not_recorded", "policy": "No invented retrospective hours. Record source-backed manual estimates separately."}}
    lock["lock_hash"] = sha(canonical(lock))
    return lock


def check(gold, lock, live=True):
    verify_hash(lock, "lock_hash")
    verify_lock(gold, lock["base_experiment_lock"], call("/health") if live else None)
    if file_hash(SUPPLEMENT) != lock["supplement_sha256"]:
        raise ValueError("Controls supplement changed after lock")
    for name, digest in lock["research_files"].items():
        if file_hash(ROOT / "derived" / name) != digest:
            raise ValueError("Research code changed after lock: " + name)
    if live:
        health = call("/research/health")
        if health["research_files"] != {name: lock["research_files"][name] for name in health["research_files"]}:
            raise ValueError("Research service has stale code")


def control_metric(gold, qid, response):
    q = gold.questions[qid]
    if response["question"] != q["question"] or response["corpus_hash"] != gold.manifest["corpus_hash"]:
        raise ValueError("Control question/corpus mismatch")
    if response["graph_hash"] != gold.manifest["graph_freeze_hash"]:
        raise ValueError("Control graph mismatch")
    trace = response["evidence_trace"]
    for p in trace["passages"].values():
        gold.span(p, require_text=True)
    if any(len(ids) != len(set(ids)) for ids in trace["stages"].values()):
        raise ValueError("Duplicate control stage span")
    evidence = [trace["passages"][key] for key in trace["stages"]["final_context"]]
    tokens = sum(len(TOKEN.findall(p["text"])) for p in evidence)
    if len(evidence) > 8 or tokens > 3000 or tokens != response["evidence_token_estimate"]:
        raise ValueError("Control exceeds the common evidence budget")
    return {"question_id": qid, "split": q["split"], "control": response["control"], "answerable": q["answerable"],
            "exact_evidence": evidence_score(q, evidence) if q["answerable"] else None,
            "stages": {name: evidence_score(q, [trace["passages"][key] for key in ids]) for name, ids in trace["stages"].items()} if q["answerable"] else {},
            "oracle_status": response["oracle_status"], "operational_equivalence": response["operational_equivalence"],
            "generated_answer_review": "pending" if response.get("generation") else "not_generated"}


def collect_controls(gold, lock, folder, resume=False):
    check(gold, lock)
    directory = folder / "controls"
    if directory.exists() and not resume:
        raise ValueError("Controls directory exists; use --resume for a validated prefix")
    directory.mkdir(exist_ok=True)
    journal = directory / "responses.jsonl"
    previous = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()] if journal.exists() else []
    plan = lock["control_schedule"]
    if len(previous) > len(plan):
        raise ValueError("Extra responses in control journal")
    for item, record in zip(plan, previous):
        if record["experiment_id"] != lock["experiment_id"] or record["request"] != item:
            raise ValueError("Journal does not match the locked ordered schedule")
        control_metric(gold, item["question_id"], record["response"])
    warmup_path = directory / f"warmup_{uuid.uuid4().hex}.json"
    save(warmup_path, call("/research/control", {"control": "no_citations", "question": "What does a constitutional court decide?"}))
    for i, item in enumerate(plan[len(previous):], len(previous) + 1):
        qid = item["question_id"]
        before = time.perf_counter()
        response = call("/research/control", {**item, "question": gold.questions[qid]["question"]})
        record = {"experiment_id": lock["experiment_id"], "request": item, "response": response, "client_seconds": time.perf_counter()-before}
        save(directory / "raw" / (response["run_id"] + ".json"), record)
        record["metrics"] = control_metric(gold, qid, response)
        with journal.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n"); stream.flush(); os.fsync(stream.fileno())
        previous.append(record)
        print(f"control {i}/{len(plan)} {qid} {item['control']} {record['metrics']['exact_evidence']}", flush=True)
    check(gold, lock)
    save(directory / "completed.json", {"schema": "research_controls_bundle_v1", "lock_hash": lock["lock_hash"], "records": previous})


def ollama_residency():
    return json_request(os.environ.get("THESIS_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/ps").get("models", [])


def collect_performance(gold, lock, folder, resume=False):
    check(gold, lock)
    directory = folder / "performance"
    if directory.exists() and not resume:
        raise ValueError("Performance directory exists; use --resume")
    directory.mkdir(exist_ok=True)
    journal = directory / "responses.jsonl"
    rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()] if journal.exists() else []
    plan = [{**item, "condition": condition} for item in schedule(lock["performance_question_ids"]) for condition in lock["performance_conditions"]]
    if len(rows) > len(plan) or any(row["experiment_id"] != lock["experiment_id"] or any(row[k] != item[k] for k in ("question_id", "system", "condition")) for row, item in zip(rows, plan)):
        raise ValueError("Performance journal differs from locked schedule")
    roots = [call("/research/health")["pid"], *listener_pids().values()]
    for i, item in enumerate(plan):
        if i < len(rows):
            continue
        # A resumed warm request cannot claim warmth from a previous invocation.
        reset = call("/research/reset", {}) if item["condition"] == "model_cold" else None
        request = {"question": gold.questions[item["question_id"]]["question"], "system": item["system"],
                   "corpus_hash": gold.manifest["corpus_hash"], "reset_query_caches": True}
        if item["condition"] == "warm" and (i == len(rows) and resume):
            save(directory / f"excluded_rewarm_{uuid.uuid4().hex}.json", call("/answer", request))
        resident = ollama_residency()
        with MemoryMonitor(roots, lock["memory_sampling_seconds"]) as memory:
            before = time.perf_counter(); response = call("/answer", request); elapsed = time.perf_counter() - before
        # Validate fresh native response against the unchanged baseline lock.
        from run_experiment import validate_response
        native = {"question_id": item["question_id"], "run": response, "provenance": "native_trace"}
        # Native lock validator additionally needs its own experiment identity in final scope;
        # this operational sub-study instead validates the same run/source/config invariants directly.
        from evaluation_core import validate_run
        validate_run(gold, native)
        if (any(response[k] != lock["base_experiment_lock"]["configuration"][k] for k in ("model_digest", "generator_options", "runtime_fingerprint", "corpus_hash")) or
            response["generation_settings"] != lock["base_experiment_lock"]["generation_settings"] or
            response["request_filters"] != {"jurisdiction": None, "version": None} or response["query_cache_policy"] != "cleared_per_request"):
            raise ValueError("Performance response configuration changed")
        if ("service_endpoints" in lock["base_experiment_lock"] and
                response.get("service_endpoints") != lock["base_experiment_lock"]["service_endpoints"]):
            raise ValueError("Performance response service endpoints changed")
        timing = response["ollama_timings"]; decode = timing.get("eval_duration")
        row = {**item, "experiment_id": lock["experiment_id"], "response": response, "reset": reset,
               "residency_before": resident, "residency_after": ollama_residency(), "client_seconds": elapsed,
               "api_seconds": response["total_latency_seconds"], "generation_seconds": response["latency_seconds"],
               "retrieval_and_overhead_seconds": max(0, response["total_latency_seconds"] - response["latency_seconds"]),
               "ollama_load_seconds": timing["load_duration"] / 1e9 if timing.get("load_duration") is not None else None,
               "decode_tokens_per_second": timing["eval_count"] / (decode / 1e9) if decode else None,
               "memory": memory.summary()}
        save(directory / "raw" / (response["run_id"] + ".json"), row)
        with journal.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n"); stream.flush(); os.fsync(stream.fileno())
        rows.append(row)
        print(f"performance {i+1}/{len(plan)} {item['system']} {item['condition']} total={elapsed:.3f}s generation={row['generation_seconds']:.3f}s", flush=True)
    check(gold, lock)
    save(directory / "completed.json", {"schema": "controlled_performance_v1", "lock_hash": lock["lock_hash"], "records": rows, "summary": timing_summary(rows)})


def export(folder, output):
    lock = load(folder / "research_lock.json")
    output.mkdir(parents=True, exist_ok=True)
    save(output / "research_lock.json", lock)
    for name in ("controls", "performance"):
        path = folder / name / "completed.json"
        if not path.exists():
            continue
        data = load(path)
        archive = output / (name + ".json.gz")
        if archive.exists():
            raise ValueError("Export already exists")
        archive.write_bytes(gzip.compress(canonical(data), mtime=0))
        summary = {"records": len(data["records"]), "archive_sha256": file_hash(archive), "bundle_sha256": sha(canonical(data))}
        if name == "controls":
            summary["rows"] = [r["metrics"] for r in data["records"]]
        else:
            summary["groups"] = data["summary"]
        save(output / (name + "_summary.json"), summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("lock", "controls", "performance", "check", "export"))
    p.add_argument("--experiment", required=True)
    p.add_argument("--scope", choices=("calibration", "main"), default="calibration")
    p.add_argument("--units", type=Path)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args(); folder = safe_folder(args.experiment)
    gold = Gold(units_path=args.units)
    if args.action == "lock":
        if folder.exists():
            raise ValueError("New research experiment requires a new directory")
        save(folder / "research_lock.json", lock_experiment(gold, args.scope))
    elif args.action == "export":
        export(folder, BENCH / args.experiment)
    else:
        lock = load(folder / "research_lock.json")
        if args.action == "check":
            check(gold, lock); print("Research lock matches loaded services, code and frozen inputs")
        elif args.action == "controls":
            collect_controls(gold, lock, folder, args.resume)
        else:
            collect_performance(gold, lock, folder, args.resume)


if __name__ == "__main__":
    main()
