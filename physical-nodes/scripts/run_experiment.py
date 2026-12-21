"""Run the frozen 40-question physical-node performance benchmark.

Run this on the retrieval/ThinkPad node after both services are healthy. This
uses the existing /answer API; it never changes the quality experiment data.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import ipaddress
import json
import os
import re
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "physical-nodes"
sys.path.insert(0, str(ROOT / "derived"))
from evaluation_core import Gold, canonical, sha  # noqa: E402
from model_selection import load_lock  # noqa: E402
from local_http import json_request  # noqa: E402


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def append(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def request(url: str, payload: dict | None, timeout: int) -> tuple[int, dict]:
    return 200, json_request(url, None if payload is None else canonical(payload), timeout)


def load_design() -> tuple[dict, dict, Gold]:
    config = read(HERE / "config.json")
    frozen = read(HERE / config["question_file"])
    gold = Gold()
    rows = frozen["questions"]
    if frozen["source_inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Frozen question inventory changed")
    if len(rows) != 40 or len({r["question_id"] for r in rows}) != 40:
        raise ValueError("Question selection must have 40 distinct IDs")
    expected = {"Kosovo answerable": 26, "Constitution answerable": 6,
                "Kosovo negative": 6, "Constitution negative": 2}
    if dict(Counter(r["track"] for r in rows)) != expected:
        raise ValueError("Frozen question distribution changed")
    for row in rows:
        q = gold.questions[row["question_id"]]
        if (q["split"] != "final_test" or q["track"] != row["track"] or
                q["answerable"] != row["answerable"] or
                sha(canonical(q)) != row["question_sha256"]):
            raise ValueError(f"Frozen question changed: {row['question_id']}")
    if config["configurations"] != list("ABCD") or config["execution_modes"] != [
            {"name": "sequential", "concurrency": 1},
            {"name": "concurrent", "concurrency": 2}]:
        raise ValueError("Expected the frozen A-D, 1 versus 2 design")
    return config, frozen, gold


def preflight(config: dict, gold: Gold) -> dict:
    base = config["api_url"].rstrip("/")
    _, health = request(base + "/health", None, 30)
    lock = load_lock()
    if (health.get("status") != "ready" or health.get("profile") != "candidate" or
            health.get("graph_status") != "author_reviewed" or not health.get("reranker_available") or
            health.get("corpus_hash") != gold.manifest["corpus_hash"] or
            health.get("graph_hash") != gold.manifest["graph_freeze_hash"] or
            health.get("model") != config["model"] or
            health.get("model_digest") != lock["generator"]["digest"] or
            lock["generator"]["name"] != config["model"]):
        raise ValueError("API health differs from the frozen candidate/Qwen setup")
    endpoints = health.get("service_endpoints") or {}
    if not endpoints.get("generator_ollama") or not endpoints.get("embedding_ollama"):
        raise ValueError("API did not report service endpoints")
    if health.get("generation_settings", {}).get("memory_mode"):
        raise ValueError("Performance run requires the normal warm-model mode")
    return health


def run_one(base: str, timeout: int, gold: Gold, mode: str, system: str,
            qid: str, segment_id: str, corpus_hash: str, model: str,
            model_digest: str) -> dict:
    started_utc = utc()
    start = time.perf_counter()
    status = "success"
    http_status = None
    result = None
    error = None
    try:
        http_status, result = request(base + "/answer", {
            "question": gold.questions[qid]["question"], "system": system,
            "corpus_hash": corpus_hash, "reset_query_caches": True}, timeout)
        if (result.get("system") != system or result.get("model") != model or
                result.get("model_digest") != model_digest or
                result.get("corpus_hash") != corpus_hash):
            raise ValueError("Unexpected answer metadata")
    except HTTPError as exc:
        status, http_status, error = "failed", exc.code, exc.read(1024).decode("utf-8", "replace")
    except Exception as exc:
        status, error = "failed", f"{type(exc).__name__}: {exc}"
    elapsed = time.perf_counter() - start
    return {"schema": "physical_node_request_v1", "question_id": qid,
            "configuration": system, "execution_mode": mode, "segment_id": segment_id,
            "request_started_utc": started_utc, "request_finished_utc": utc(),
            "client_latency_seconds": round(elapsed, 6), "status": status,
            "http_status": http_status, "run": result, "error": error}


def batch_path(folder: Path, mode: str, system: str) -> Path:
    return folder / mode / f"{system}.jsonl"


def records_for(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    records = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        qid = record["question_id"]
        if qid in records:
            raise ValueError(f"Duplicate question in {path}: {qid}")
        records[qid] = record
    return records


def progress(folder: Path, config: dict, ids: list[str], active: tuple[str, str] | None) -> dict:
    batches = {}
    statuses = Counter()
    for mode in config["execution_modes"]:
        name = mode["name"]
        for system in config["configurations"]:
            rows = records_for(batch_path(folder, name, system))
            if set(rows) - set(ids):
                raise ValueError("Journal contains a question outside the frozen selection")
            statuses.update(row["status"] for row in rows.values())
            batches[f"{name}_{system}"] = {"completed": len(rows), "planned": len(ids),
                                            "success": sum(r["status"] == "success" for r in rows.values()),
                                            "failed": sum(r["status"] == "failed" for r in rows.values())}
    total = len(ids) * len(config["configurations"]) * len(config["execution_modes"])
    value = {"status": "complete" if sum(statuses.values()) == total else "running",
             "active_mode": active[0] if active else None,
             "active_configuration": active[1] if active else None,
             "total_planned_requests": total, "completed_requests": sum(statuses.values()),
             "successful_requests": statuses["success"], "failed_requests": statuses["failed"],
             "remaining_requests": total - sum(statuses.values()), "batches": batches,
             "updated_at_utc": utc()}
    write(folder / "progress.json", value)
    return value


def start_monitor(folder: Path, experiment_id: str, args, config: dict):
    if args.no_local_monitor:
        return None
    if os.name != "nt":
        raise RuntimeError("Automatic local resource sampling currently requires Windows PowerShell")
    path = folder / "resources" / f"thinkpad_{uuid.uuid4().hex[:8]}.csv"
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(HERE / "scripts" / "sample-resources.ps1"), "-Node", "api",
               "-ExperimentId", experiment_id, "-Output", str(path),
               "-IntervalMilliseconds", str(int(config["resource_sampling_interval_seconds"] * 1000)),
               "-NetworkLink", args.network_link, "-PeerAddress", args.peer_address,
               "-NetworkInterfaceAlias", args.network_interface]
    if args.embedding_port:
        command += ["-EmbeddingPort", str(args.embedding_port)]
    print(f"Starting visible-command local resource sampler: {path}", flush=True)
    process = subprocess.Popen(command)
    time.sleep(2)
    if process.poll() is not None:
        raise RuntimeError(f"Local resource sampler exited with code {process.returncode}")
    return process


def network_probe(peer: str, folder: Path) -> None:
    command = ["ping", "-n", "4", "-w", "1000", peer] if os.name == "nt" else [
        "ping", "-c", "4", "-W", "1", peer]
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                errors="replace", timeout=15, check=False)
        output = result.stdout + result.stderr
        loss = re.search(r"Lost\s*=\s*(\d+)", output, re.I)
        average = re.search(r"Average\s*=\s*(\d+)\s*ms", output, re.I)
        packet_loss = int(loss.group(1)) / 4 if loss else None
        rtt = float(average.group(1)) if average else None
        value = {"peer": peer, "timestamp_utc": utc(), "command": command,
                 "exit_code": result.returncode, "packet_loss_fraction": packet_loss,
                 "average_rtt_ms": rtt, "raw_output": output,
                 "note": "ICMP probe only; benchmark HTTP overhead is measured separately."}
    except (OSError, subprocess.TimeoutExpired) as exc:
        value = {"peer": peer, "timestamp_utc": utc(), "error": str(exc),
                 "packet_loss_fraction": None, "average_rtt_ms": None}
    write(folder / "network.json", value)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="run_001")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Validate frozen design without contacting services")
    parser.add_argument("--network-link", choices=("ethernet", "wifi"), default="ethernet")
    parser.add_argument("--peer-address", default="", help="Dell address for resource metadata")
    parser.add_argument("--embedding-port", type=int, default=11435)
    parser.add_argument("--network-interface", default="Ethernet")
    parser.add_argument("--no-local-monitor", action="store_true")
    args = parser.parse_args()
    if not args.run_id.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Run ID must contain only letters, digits, _ or -")
    config, frozen, gold = load_design()
    ids = [r["question_id"] for r in frozen["questions"]]
    folder = HERE / "results" / args.run_id
    if args.dry_run:
        print(json.dumps({"questions": len(ids), "planned_requests": 320,
                          "distribution": dict(Counter(r["track"] for r in frozen["questions"]))}))
        return
    peer_ip = ipaddress.ip_address(args.peer_address) if args.peer_address else None
    if (peer_ip is None or peer_ip.version != 4 or not peer_ip.is_private or
            peer_ip.is_loopback or peer_ip.is_link_local):
        raise ValueError("Supply the Dell private LAN IP with --peer-address")
    health = preflight(config, gold)
    health.pop("chroma_heartbeat", None)  # This timestamp changes on every check.
    config_hash = hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest()
    question_hash = hashlib.sha256((HERE / config["question_file"]).read_bytes()).hexdigest()
    manifest_path = folder / "manifest.json"
    if args.resume:
        manifest = read(manifest_path)
        if (manifest["config_sha256"] != config_hash or manifest["questions_sha256"] != question_hash or
                manifest["health"] != health or manifest["network_link"] != args.network_link or
                manifest["peer_address"] != args.peer_address or
                manifest["network_interface"] != args.network_interface):
            raise ValueError("Resume configuration or service identity changed")
    else:
        if folder.exists():
            raise FileExistsError(f"Run directory already exists: {folder}")
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        manifest = {"schema": "physical_node_benchmark_v1", "experiment_id": args.run_id,
                    "run_id": args.run_id, "created_at_utc": utc(), "git_commit": commit,
                    "config_sha256": config_hash, "questions_sha256": question_hash,
                    "question_ids": ids, "health": health, "network_link": args.network_link,
                    "peer_address": args.peer_address, "network_interface": args.network_interface,
                    "planned_requests": 320,
                    "topology": {"model": "Dell", "retrieval_and_orchestration": "ThinkPad"},
                    "limitations": ["Performance run; it does not replace blinded quality evaluation.",
                                    "Concurrent requests share one Ollama instance; overlap is observed, not assumed."]}
        write(manifest_path, manifest)
        network_probe(args.peer_address, folder)
    base = config["api_url"].rstrip("/")
    monitor = None
    try:
        monitor = start_monitor(folder, manifest["experiment_id"], args, config)
        progress(folder, config, ids, None)
        for mode in config["execution_modes"]:
            name, concurrency = mode["name"], mode["concurrency"]
            for system in config["configurations"]:
                current_health = preflight(config, gold)
                current_health.pop("chroma_heartbeat", None)
                if current_health != health:
                    raise ValueError("Service identity changed during the benchmark")
                path = batch_path(folder, name, system)
                previous = records_for(path)
                pending = [qid for qid in ids if qid not in previous]
                if not pending:
                    continue
                segment = uuid.uuid4().hex
                append(folder / "segments.jsonl", {"event": "start", "segment_id": segment,
                       "mode": name, "configuration": system, "timestamp_utc": utc(),
                       "remaining": len(pending)})
                print(f"{name} {system}: {len(previous)}/40 saved; warm-up, then {len(pending)} requests", flush=True)
                for _ in range(config["warmup_requests_per_batch"]):
                    _, warm = request(base + "/answer", {"question": "What does a constitutional court decide?",
                        "system": "C", "corpus_hash": health["corpus_hash"],
                        "reset_query_caches": True}, config["request_timeout_seconds"])
                    if warm.get("model") != config["model"]:
                        raise ValueError("Warm-up used a different model")
                def execute(qid):
                    return run_one(base, config["request_timeout_seconds"], gold, name,
                                   system, qid, segment, health["corpus_hash"],
                                   config["model"], health["model_digest"])
                with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
                    futures = [executor.submit(execute, qid) for qid in pending]
                    for future in concurrent.futures.as_completed(futures):
                        record = future.result()
                        append(path, record)
                        state = progress(folder, config, ids, (name, system))
                        print(f"{name} {system}: {state['batches'][name+'_'+system]['completed']}/40 "
                              f"{record['status']} {record['question_id']} "
                              f"overall {state['completed_requests']}/320", flush=True)
                append(folder / "segments.jsonl", {"event": "end", "segment_id": segment,
                       "mode": name, "configuration": system, "timestamp_utc": utc()})
        state = progress(folder, config, ids, None)
        if state["remaining_requests"] != 0:
            raise ValueError("Some requests were not saved")
        from analyze_results import analyze
        analyze(folder)
        print(f"Complete: {state['successful_requests']} successful, {state['failed_requests']} failed", flush=True)
    finally:
        if monitor is not None:
            monitor.terminate()
            try:
                monitor.wait(timeout=10)
            except subprocess.TimeoutExpired:
                monitor.kill()


if __name__ == "__main__":
    main()
