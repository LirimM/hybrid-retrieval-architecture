"""Portable graph checkout and two-node measurement provenance tests."""
import csv
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    path = ROOT / "physical-nodes/scripts" / name
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PhysicalNodeTests(unittest.TestCase):
    def test_graph_repair_accepts_only_line_ending_difference(self):
        checker = script("check-graph-checkout.py")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "index.json").write_text(json.dumps({"freeze": hashlib.sha256(b"a\nb\n").hexdigest()}))
            (root / "review.csv").write_bytes(b"a\r\nb\r\n")
            with patch.object(checker, "ROOT", root), patch.object(checker, "INDEX", root / "index.json"), patch.object(
                    checker, "FILES", {"freeze": "review.csv"}):
                self.assertEqual(checker.check(False), ["review.csv"])
                self.assertEqual(checker.check(True), ["review.csv"])
                self.assertEqual((root / "review.csv").read_bytes(), b"a\nb\n")
                (root / "review.csv").write_bytes(b"changed\r\n")
                with self.assertRaisesRegex(ValueError, "beyond line endings"):
                    checker.check(True)

    def test_summary_requires_matching_node_files_and_keeps_raw_data(self):
        report = script("summarize-measurements.py")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            experiment = root / "experiment"
            (experiment / "run").mkdir(parents=True)
            lock = {"experiment_id": "run-1", "lock_hash": "lock-1", "schedule": [1, 2],
                    "model_lock": {"generator": {"name": "gemma"}}, "service_endpoints": {"generator_ollama": "http://10.77.77.3:11434"}}
            (experiment / "experiment_lock.json").write_text(json.dumps(lock))
            record = {"experiment_id": "run-1", "lock_hash": "lock-1", "client_latency_seconds": 8.0,
                      "request_started_utc": "2026-12-20T18:00:01+00:00",
                      "run": {"system": "B", "total_latency_seconds": 7.5, "latency_seconds": 5.0,
                              "ollama_timings": {"total_duration": 4_000_000_000, "load_duration": 1_000_000_000,
                                                 "eval_count": 20}}}
            (experiment / "run/responses.jsonl").write_text(json.dumps(record) + "\n")
            samples = {}
            for role in ("model", "api"):
                path = root / f"{role}.csv"
                metadata = {"schema": "physical_node_sampler_v1", "node": role, "experiment_id": "run-1",
                            "git_commit": "same", "network_link": "ethernet"}
                path.with_suffix(".metadata.json").write_text(json.dumps(metadata))
                with path.open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=("timestamp_utc", "node", "experiment_id", "pid",
                         "cpu_seconds", "working_set_bytes", "private_bytes", "system_available_bytes",
                         "gpu_util_percent", "gpu_memory_used_mib", "gpu_power_watts"))
                    writer.writeheader()
                    for i in range(2):
                        writer.writerow({"timestamp_utc": f"2026-12-20T18:00:{i * 10:02d}+00:00", "node": role,
                            "experiment_id": "run-1", "pid": "10", "cpu_seconds": i + 1,
                            "working_set_bytes": 100 + i, "private_bytes": 80 + i,
                            "system_available_bytes": 1000 - i, "gpu_util_percent": "", "gpu_memory_used_mib": "",
                            "gpu_power_watts": ""})
                samples[role] = path
            with patch("sys.argv", ["summary", "--experiment", str(experiment), "--model-samples", str(samples["model"]),
                                    "--retrieval-samples", str(samples["api"])]):
                report.main()
            result = json.loads((experiment / "measurement_summary.json").read_text())
            self.assertFalse(result["complete"])
            self.assertEqual(result["systems"]["B"]["ollama_total_seconds"]["median"], 4.0)
            self.assertEqual(result["nodes"]["model"]["minimum_system_available_bytes"], 999.0)
            self.assertEqual(len((experiment / "run/responses.jsonl").read_text().splitlines()), 1)
            with self.assertRaisesRegex(ValueError, "does not cover"):
                report.verify_retrieval_coverage([{**record, "request_started_utc": "2026-12-20T19:00:00+00:00"}],
                                                 result["nodes"]["retrieval"]["segments"])
            with self.assertRaisesRegex(ValueError, "different experiment"):
                report.resource_file(samples["model"], "model", "other-run")


if __name__ == "__main__":
    unittest.main()
