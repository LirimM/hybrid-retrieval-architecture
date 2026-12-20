"""Summarize a saved A-D journal and two node-local resource CSVs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def numeric(value):
    if value in (None, "", "N/A", "[N/A]"):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def describe(values):
    values = sorted(float(x) for x in values if x is not None)
    if not values:
        return {"n": 0, "mean": None, "median": None, "p95": None, "max": None}
    return {"n": len(values), "mean": statistics.mean(values), "median": statistics.median(values),
            "p95": values[math.ceil(0.95 * len(values)) - 1], "max": values[-1]}


def resource_file(path: Path, expected_node: str, experiment_id: str) -> dict:
    metadata_path = path.with_suffix(".metadata.json")
    metadata = read_json(metadata_path)
    if (metadata.get("schema") != "physical_node_sampler_v1" or
            metadata.get("node") != expected_node or metadata.get("experiment_id") != experiment_id):
        raise ValueError(f"Resource metadata belongs to a different experiment or node: {metadata_path}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or any(row["node"] != expected_node or row["experiment_id"] != experiment_id for row in rows):
        raise ValueError(f"Resource CSV is empty or belongs to a different experiment: {path}")
    snapshots = defaultdict(list)
    cpu_by_pid = defaultdict(list)
    for row in rows:
        stamp = datetime.fromisoformat(row["timestamp_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Resource timestamps must include UTC offset")
        snapshots[row["timestamp_utc"]].append(row)
        if numeric(row["cpu_seconds"]) is not None:
            cpu_by_pid[row["pid"]].append(float(row["cpu_seconds"]))
    totals = list(snapshots.values())
    def total(group, field):
        return sum(float(row[field]) for row in group if numeric(row[field]) is not None)
    gpu = [numeric(group[0]["gpu_util_percent"]) for group in totals]
    gpu_memory = [numeric(group[0]["gpu_memory_used_mib"]) for group in totals]
    gpu_power = [numeric(group[0]["gpu_power_watts"]) for group in totals]
    free = [numeric(group[0]["system_available_bytes"]) for group in totals]
    return {"metadata": metadata, "csv_sha256": sha(path), "metadata_sha256": sha(metadata_path),
            "process_rows": len(rows), "sample_count": len(totals),
            "first_sample_utc": min(snapshots), "last_sample_utc": max(snapshots),
            "peak_process_private_bytes": max(total(group, "private_bytes") for group in totals),
            "peak_process_working_set_bytes": max(total(group, "working_set_bytes") for group in totals),
            "minimum_system_available_bytes": min(x for x in free if x is not None),
            "observed_process_cpu_seconds_delta": sum(max(values) - min(values) for values in cpu_by_pid.values()),
            "gpu_util_percent": describe(gpu), "gpu_memory_used_mib": describe(gpu_memory),
            "gpu_power_watts": describe(gpu_power)}


def combine_resources(paths: list[Path], expected_node: str, experiment_id: str) -> dict:
    if not paths:
        raise ValueError(f"At least one {expected_node} resource CSV is required")
    segments = [resource_file(path, expected_node, experiment_id) for path in paths]
    commits = {item["metadata"]["git_commit"] for item in segments}
    links = {item["metadata"]["network_link"] for item in segments}
    if len(commits) != 1 or len(links) != 1:
        raise ValueError(f"{expected_node} segments disagree on commit or network link")
    return {"git_commit": commits.pop(), "network_link": links.pop(), "segments": segments,
            "sample_count": sum(item["sample_count"] for item in segments),
            "peak_process_private_bytes": max(item["peak_process_private_bytes"] for item in segments),
            "peak_process_working_set_bytes": max(item["peak_process_working_set_bytes"] for item in segments),
            "minimum_system_available_bytes": min(item["minimum_system_available_bytes"] for item in segments),
            "observed_process_cpu_seconds_delta": sum(item["observed_process_cpu_seconds_delta"] for item in segments)}


def verify_retrieval_coverage(records: list[dict], segments: list[dict]) -> None:
    windows = []
    for segment in segments:
        tolerance = timedelta(milliseconds=2 * int(segment["metadata"].get("interval_milliseconds", 1000)))
        begin = datetime.fromisoformat(segment["first_sample_utc"].replace("Z", "+00:00")) - tolerance
        end = datetime.fromisoformat(segment["last_sample_utc"].replace("Z", "+00:00")) + tolerance
        windows.append((begin, end))
    for number, row in enumerate(records, 1):
        begin = datetime.fromisoformat(row["request_started_utc"].replace("Z", "+00:00"))
        end = begin + timedelta(seconds=float(row["client_latency_seconds"]))
        if not any(left <= begin and end <= right for left, right in windows):
            raise ValueError(f"Retrieval-node sampler does not cover response {number}; include every batch CSV")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--model-samples", type=Path, action="append", required=True)
    parser.add_argument("--retrieval-samples", type=Path, action="append", required=True)
    args = parser.parse_args()
    lock_path = args.experiment / "experiment_lock.json"
    journal = args.experiment / "run/responses.jsonl"
    output = args.experiment / "measurement_summary.json"
    if output.exists():
        raise FileExistsError(output)
    lock = read_json(lock_path)
    records = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
    if not records:
        raise ValueError("Experiment has no saved responses")
    if any(row["experiment_id"] != lock["experiment_id"] or row["lock_hash"] != lock["lock_hash"]
           for row in records):
        raise ValueError("Journal does not match experiment lock")
    nodes = {"model": combine_resources(args.model_samples, "model", lock["experiment_id"]),
             "retrieval": combine_resources(args.retrieval_samples, "api", lock["experiment_id"])}
    if nodes["model"]["git_commit"] != nodes["retrieval"]["git_commit"]:
        raise ValueError("Node samplers used different repository commits")
    if nodes["model"]["network_link"] != nodes["retrieval"]["network_link"]:
        raise ValueError("Node samplers describe different network links")
    verify_retrieval_coverage(records, nodes["retrieval"]["segments"])
    groups = {}
    for system in "ABCD":
        subset = [row for row in records if row["run"]["system"] == system]
        timing = [row["run"]["ollama_timings"] for row in subset]
        groups[system] = {"responses": len(subset),
                          "client_latency_seconds": describe(row["client_latency_seconds"] for row in subset),
                          "api_latency_seconds": describe(row["run"]["total_latency_seconds"] for row in subset),
                          "generator_call_seconds": describe(row["run"]["latency_seconds"] for row in subset),
                          "ollama_total_seconds": describe(t.get("total_duration") / 1e9 if t.get("total_duration") is not None else None for t in timing),
                          "ollama_load_seconds": describe(t.get("load_duration") / 1e9 if t.get("load_duration") is not None else None for t in timing),
                          "output_tokens": describe(t.get("eval_count") for t in timing)}
    result = {"schema": "two_node_measurement_summary_v1", "created_at_utc": datetime.now(timezone.utc).isoformat(),
              "experiment_id": lock["experiment_id"], "lock_hash": lock["lock_hash"],
              "model": lock["model_lock"]["generator"], "service_endpoints": lock.get("service_endpoints"),
              "network_link": nodes["model"]["network_link"],
              "responses_saved": len(records), "responses_planned": len(lock["schedule"]),
              "complete": len(records) == len(lock["schedule"]),
              "journal_sha256": sha(journal), "lock_sha256": sha(lock_path),
              "systems": groups, "nodes": nodes,
              "limitations": ["Node resource samples are aggregate observations and are not aligned per request without a clock-offset check.",
                              "Client, API and Ollama timing boundaries differ; their differences do not isolate network latency.",
                              "Observed process CPU deltas can miss short-lived children between samples.",
                              "This summary does not replace blinded answer, claim, citation or context review."]}
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "responses_saved": len(records), "complete": result["complete"]}))


if __name__ == "__main__":
    main()
