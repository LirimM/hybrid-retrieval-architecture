"""Rebuild physical-node performance summaries from saved request and resource data."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def matches_design_hash(path: Path, expected: str) -> bool:
    """Accept the same frozen file checked out with LF or Windows CRLF."""
    raw = path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return expected in {hashlib.sha256(data).hexdigest() for data in
                        (raw, lf, lf.replace(b"\n", b"\r\n"))}


def stamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def number(value):
    try:
        return float(value) if value not in (None, "", "N/A") else None
    except (ValueError, TypeError):
        return None


def describe(values) -> dict:
    values = sorted(x for x in (number(v) for v in values) if x is not None)
    if not values:
        return {"n": 0, "mean": None, "median": None, "p95": None,
                "stddev": None, "max": None}
    return {"n": len(values), "mean": statistics.mean(values),
            "median": statistics.median(values),
            "p95": values[math.ceil(0.95 * len(values)) - 1],
            "stddev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "max": values[-1]}


def resource_samples(folder: Path, experiment_id: str, commit: str,
                     network_link: str, node: str) -> tuple[list[dict], list[dict]]:
    snapshots, metadata = [], []
    for path in sorted((folder / "resources").glob("*.csv")):
        meta_path = path.with_suffix(".metadata.json")
        if not meta_path.exists():
            raise ValueError(f"Resource metadata missing: {path}")
        meta = read(meta_path)
        if meta.get("experiment_id") != experiment_id:
            raise ValueError(f"Resource experiment ID mismatch: {path}")
        if meta.get("node") != node:
            continue
        if meta.get("git_commit") != commit:
            raise ValueError(f"Resource sampler used a different commit: {path}")
        if meta.get("network_link") != network_link:
            raise ValueError(f"Resource sampler recorded a different network link: {path}")
        metadata.append({"path": str(path.relative_to(folder)), **meta})
        with path.open(encoding="utf-8-sig", newline="") as stream:
            groups = defaultdict(list)
            for row in csv.DictReader(stream):
                if row["experiment_id"] != experiment_id or row["node"] != node:
                    raise ValueError(f"Resource row mismatch: {path}")
                groups[row["timestamp_utc"]].append(row)
        for time_text, rows in groups.items():
            first = rows[0]
            snapshots.append({"at": stamp(time_text), "source_file": str(path),
                "cpu_percent": number(first.get("system_cpu_percent")),
                "ram_percent": (100 * (1 - number(first["system_available_bytes"]) /
                    number(first["system_total_bytes"])) if number(first.get("system_total_bytes")) else None),
                "process_private_mb": sum(number(r.get("private_bytes")) or 0 for r in rows) / 1048576,
                "gpu_percent": number(first.get("gpu_util_percent")),
                "vram_used_mb": number(first.get("gpu_memory_used_mib")),
                "network_bytes_sent": number(first.get("network_bytes_sent")),
                "network_bytes_received": number(first.get("network_bytes_received"))})
    snapshots.sort(key=lambda row: row["at"])
    return snapshots, metadata


def resource_stats(samples: list[dict], begin: datetime, end: datetime) -> dict:
    group = [r for r in samples if begin <= r["at"] <= end]
    fields = ("cpu_percent", "ram_percent", "process_private_mb", "gpu_percent", "vram_used_mb")
    result = {field: describe(r[field] for r in group) for field in fields}
    result["samples"] = len(group)
    for field in ("network_bytes_sent", "network_bytes_received"):
        by_file = defaultdict(list)
        for row in group:
            if row[field] is not None:
                by_file[row["source_file"]].append(row[field])
        deltas = [max(0, values[-1] - values[0]) for values in by_file.values()
                  if len(values) > 1]
        result[field + "_delta"] = sum(deltas) if deltas else None
    return result


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def analyze(folder: Path) -> dict:
    manifest = read(folder / "manifest.json")
    config = read(HERE / "config.json")
    if (not matches_design_hash(HERE / "config.json", manifest["config_sha256"]) or
            not matches_design_hash(HERE / config["question_file"], manifest["questions_sha256"])):
        raise ValueError("Frozen benchmark design differs from the run manifest")
    experiment_id = manifest["experiment_id"]
    selection = read(HERE / config["question_file"])
    ids = {r["question_id"] for r in selection["questions"]}
    all_records = []
    groups = {}
    performance_rows = []
    component_rows = []
    model_samples, model_metadata = resource_samples(folder, experiment_id, manifest["git_commit"],
                                                      manifest["network_link"], "model")
    retrieval_samples, retrieval_metadata = resource_samples(folder, experiment_id, manifest["git_commit"],
                                                              manifest["network_link"], "api")
    for mode in config["execution_modes"]:
        name = mode["name"]
        for system in config["configurations"]:
            path = folder / name / f"{system}.jsonl"
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
            if len(rows) != len({r["question_id"] for r in rows}) or any(
                    r["question_id"] not in ids or r["configuration"] != system or
                    r["execution_mode"] != name for r in rows):
                raise ValueError(f"Invalid or duplicate records in {path}")
            all_records.extend(rows)
            successful = [r for r in rows if r["status"] == "success"]
            segments = defaultdict(list)
            for row in rows:
                segments[row["segment_id"]].append(row)
            active_seconds = sum((max(stamp(r["request_finished_utc"]) for r in items) -
                min(stamp(r["request_started_utc"]) for r in items)).total_seconds()
                for items in segments.values())
            latencies = describe(r["client_latency_seconds"] for r in successful)
            times = {}
            for field in ("total_latency_seconds", "latency_seconds", "generator_http_seconds",
                          "retrieval_latency_seconds", "packing_latency_seconds"):
                times[field] = describe(r["run"].get(field) for r in successful)
            stages = {field: describe((r["run"].get("stage_timings_ms") or {}).get(field)
                    for r in successful) for field in ("embedding", "vector_retrieval",
                    "lexical_retrieval", "graph_retrieval", "semantic_reranking")}
            ollama = [r["run"].get("ollama_timings") or {} for r in successful]
            output_tokens = describe(t.get("eval_count") for t in ollama)
            input_tokens = describe(t.get("prompt_eval_count") for t in ollama)
            output_rate = describe((t["eval_count"] / (t["eval_duration"] / 1e9))
                if t.get("eval_count") is not None and t.get("eval_duration") else None for t in ollama)
            # API generator-call timer includes HTTP and queueing. Ollama's own
            # total_duration excludes some transport/handling; this is an estimate.
            remote_overhead = describe(max(0, r["run"].get("generator_http_seconds", r["run"]["latency_seconds"]) -
                (r["run"]["ollama_timings"]["total_duration"] / 1e9))
                if r["run"].get("ollama_timings", {}).get("total_duration") is not None else None
                for r in successful)
            begin = min((stamp(r["request_started_utc"]) for r in rows), default=None)
            end = max((stamp(r["request_finished_utc"]) for r in rows), default=None)
            resource = {"model": resource_stats(model_samples, begin, end) if begin else None,
                        "retrieval": resource_stats(retrieval_samples, begin, end) if begin else None}
            intervals = sorted((stamp(r["request_started_utc"]), stamp(r["request_finished_utc"]))
                for r in successful)
            overlaps = sum(intervals[i][0] < intervals[i-1][1] for i in range(1, len(intervals)))
            key = f"{name}_{system}"
            groups[key] = {"configuration": system, "execution_mode": name,
                "concurrency": mode["concurrency"], "planned": len(ids), "saved": len(rows),
                "successful": len(successful), "failed": len(rows) - len(successful),
                "active_seconds": active_seconds,
                "successful_requests_per_minute": 60 * len(successful) / active_seconds if active_seconds else None,
                "client_latency_seconds": latencies, "component_seconds": times,
                "stage_timings_ms": stages,
                "input_tokens": input_tokens, "output_tokens": output_tokens,
                "output_tokens_per_second": output_rate,
                "generator_http_minus_ollama_seconds": remote_overhead,
                "overlapping_client_request_pairs": overlaps, "resource": resource}
            performance_rows.append({"mode": name, "configuration": system,
                "planned": len(ids), "saved": len(rows), "successful": len(successful),
                "failed": len(rows)-len(successful), "mean_seconds": latencies["mean"],
                "median_seconds": latencies["median"], "p95_seconds": latencies["p95"],
                "stddev_seconds": latencies["stddev"], "active_seconds": active_seconds,
                "successful_requests_per_minute": groups[key]["successful_requests_per_minute"],
                "overlapping_request_pairs": overlaps})
            component_rows.append({"mode": name, "configuration": system,
                "embedding_mean_ms": stages["embedding"]["mean"],
                "vector_mean_ms": stages["vector_retrieval"]["mean"],
                "lexical_mean_ms": stages["lexical_retrieval"]["mean"],
                "graph_mean_ms": stages["graph_retrieval"]["mean"],
                "final_reranker_mean_ms": stages["semantic_reranking"]["mean"],
                "retrieval_mean_seconds": times["retrieval_latency_seconds"]["mean"],
                "packing_mean_seconds": times["packing_latency_seconds"]["mean"],
                "generator_call_mean_seconds": times["generator_http_seconds"]["mean"],
                "api_total_mean_seconds": times["total_latency_seconds"]["mean"],
                "generator_http_minus_ollama_mean_seconds": remote_overhead["mean"],
                "input_tokens_mean": input_tokens["mean"],
                "output_tokens_mean": output_tokens["mean"],
                "output_tokens_per_second_mean": output_rate["mean"]})
    complete = len(all_records) == manifest["planned_requests"] and all(
        x["saved"] == x["planned"] for x in groups.values())
    run_begin = min((stamp(r["request_started_utc"]) for r in all_records), default=None)
    run_end = max((stamp(r["request_finished_utc"]) for r in all_records), default=None)
    coverage = {}
    for node, samples in (("model", model_samples), ("retrieval", retrieval_samples)):
        first = samples[0]["at"] if samples else None
        last = samples[-1]["at"] if samples else None
        coverage[node] = {"first_sample_utc": first.isoformat() if first else None,
                          "last_sample_utc": last.isoformat() if last else None,
                          "full_run_covered": bool(first and last and run_begin and run_end and
                                                   first <= run_begin and last >= run_end)}
    speedup = {}
    for system in config["configurations"]:
        seq = groups[f"sequential_{system}"]
        con = groups[f"concurrent_{system}"]
        speedup[system] = (con["successful_requests_per_minute"] /
            seq["successful_requests_per_minute"] if seq["successful_requests_per_minute"] else None)
    summary = {"schema": "physical_node_analysis_v1", "experiment_id": experiment_id,
        "model": manifest["health"]["model"], "complete": complete,
        "requests_saved": len(all_records), "requests_planned": manifest["planned_requests"],
        "question_count": len(ids), "configurations": groups,
        "concurrent_throughput_speedup": speedup,
        "resource_files": {"model": model_metadata, "retrieval": retrieval_metadata},
        "resource_coverage": coverage,
        "network_probe": read(folder / "network.json") if (folder / "network.json").exists() else None,
        "limitations": ["This benchmark measures response performance, not answer correctness.",
            "Generator HTTP minus Ollama duration includes HTTP handling and queueing; it is not pure network latency.",
            "Model-node resource alignment by UTC requires synchronized node clocks.",
            "A missing model-node CSV leaves model resource statistics unavailable.",
            "Concurrent request overlap does not prove simultaneous Ollama inference."]}
    output = folder / "analysis"
    output.mkdir(exist_ok=True)
    (output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    write_csv(output / "performance.csv", performance_rows)
    write_csv(output / "component_timings.csv", component_rows)
    lines = ["# Physical-node performance tables", "",
             f"Model: `{summary['model']}`. Same {len(ids)} final-test questions in every configuration and mode; "
             f"{len(all_records)}/{manifest['planned_requests']} measured requests saved.", "",
             "## Performance by configuration", "",
             "| System | Mode | Success/40 | Mean (s) | Median (s) | P95 (s) | Requests/min |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for row in performance_rows:
        lines.append(f"| {row['configuration']} | {row['mode']} | {row['successful']}/40 | "
            f"{fmt(row['mean_seconds'])} | {fmt(row['median_seconds'])} | {fmt(row['p95_seconds'])} | "
            f"{fmt(row['successful_requests_per_minute'])} |")
    lines += ["", "## Mean processing times", "",
              "| Mode | System | Retrieval total (s) | Embed (ms) | Vector (ms) | BM25 (ms) | Final rerank (ms) | Graph (ms) | Packing (s) | Generator HTTP (s) | HTTP minus Ollama (s) | API total (s) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in component_rows:
        lines.append(f"| {row['mode']} | {row['configuration']} | "
            f"{fmt(row['retrieval_mean_seconds'])} | "
            f"{fmt(row['embedding_mean_ms'])} | {fmt(row['vector_mean_ms'])} | "
            f"{fmt(row['lexical_mean_ms'])} | {fmt(row['final_reranker_mean_ms'])} | "
            f"{fmt(row['graph_mean_ms'])} | {fmt(row['packing_mean_seconds'])} | "
            f"{fmt(row['generator_call_mean_seconds'])} | "
            f"{fmt(row['generator_http_minus_ollama_mean_seconds'])} | "
            f"{fmt(row['api_total_mean_seconds'])} |")
    lines += ["", "D performs a baseline hybrid rerank and a final rerank. The final-rerank column records only the second pass; retrieval total includes both.",
              "HTTP minus Ollama includes queueing and HTTP handling and must not be labelled Ethernet latency.",
              "Resource measurements and sample coverage are in `summary.json`."]
    if not coverage["model"]["full_run_covered"]:
        lines.append("Dell resource sampling does not cover the full run; do not report its resource statistics as full-run measurements.")
    lines.append("")
    (output / "thesis_tables.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="run_001")
    args = parser.parse_args()
    folder = HERE / "results" / args.run_id
    result = analyze(folder)
    print(json.dumps({"complete": result["complete"], "saved": result["requests_saved"],
                      "analysis": str(folder / "analysis")}))


if __name__ == "__main__":
    main()
