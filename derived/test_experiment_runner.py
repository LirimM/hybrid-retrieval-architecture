"""Guards against stale experiments, gold leakage and unapproved scoring units."""
import copy
import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import evaluation_core as ec
import evaluate_benchmark as evaluator
import export_calibration as exporter
import prepare_final_scoring_units as units
import run_experiment as runner
from test_benchmark_evaluator import source_record


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold = ec.Gold()

    def fixture(self):
        qid = runner.CALIBRATION[0]
        config = {"model_digest": "fixture", "generator_options": {}, "runtime_fingerprint": {},
                  "corpus_hash": self.gold.manifest["corpus_hash"]}
        lock = {"schema": "benchmark_experiment_lock_v1", "status": "frozen", "scope": "calibration",
                "inventory_hash": self.gold.manifest["inventory_hash"], "scoring_units_hash": None,
                "experiment_id": "test-only", "configuration": config,
                "generation_settings": {"think": False}, "request_filters": {"jurisdiction": None, "version": None},
                "query_cache_policy": "cleared_per_request", "graph_hash": self.gold.manifest["graph_freeze_hash"],
                "supplement_sha256": ec.sha(evaluator.SUPPLEMENT.read_text(encoding="utf-8").encode()),
                "evaluator_files_sha256": {}, "data_files_sha256": {}, "question_hashes": {},
                "schedule": runner.schedule([qid]), "warmup_question": "Warmup only", "limitations": []}
        lock["lock_hash"] = ec.sha(ec.canonical(lock))
        record = source_record(self.gold, self.gold.questions[qid], "A")
        record.update(provenance="native_trace", experiment_id=lock["experiment_id"], lock_hash=lock["lock_hash"], sequence=0, repetition=0)
        record["run"].update(config, generation_settings=lock["generation_settings"], request_filters=lock["request_filters"],
                             query_cache_policy=lock["query_cache_policy"], run_id="fresh-id")
        return lock, record

    def test_balanced_order_and_stability_are_fixed_before_answers(self):
        ids = list(self.gold.questions)[:4]
        plan = runner.schedule(ids)
        for position in range(4):
            self.assertEqual(set(plan[i * 4 + position]["system"] for i in range(4)), set("ABCD"))
        for qid in ids:
            self.assertEqual(set(r["system"] for r in plan if r["question_id"] == qid), set("ABCD"))
        subset = runner.stability_subset(self.gold)
        self.assertEqual(len(set(subset)), 20)
        self.assertTrue(all(self.gold.questions[qid]["split"] == "final_test" for qid in subset))
        self.assertEqual(subset, runner.stability_subset(self.gold))

    def test_wire_request_contains_no_gold_or_answerability_cues(self):
        lock, _ = self.fixture()
        item = {"question_id": "dev_kosovo_015", "system": "D"}
        payload = runner.request_for(self.gold, lock, item)
        self.assertEqual(set(payload), {"question", "system", "jurisdiction", "version", "corpus_hash", "reset_query_caches"})
        self.assertEqual(payload["question"], self.gold.questions[item["question_id"]]["question"])
        self.assertIsNone(payload["jurisdiction"])
        with patch.object(runner, "json_request", return_value={}) as call:
            runner.answer_request(payload)
            self.assertIsInstance(call.call_args.args[1], bytes)
            self.assertEqual(json.loads(call.call_args.args[1]), payload)

    def test_main_lock_requires_approved_units(self):
        with patch.object(runner, "check_health"):
            with self.assertRaisesRegex(ValueError, "64 approved"):
                runner.make_lock(self.gold, "main", {})

    def test_changed_config_or_historical_response_rejected(self):
        lock, record = self.fixture()
        runner.validate_response(self.gold, lock, record)
        for field, value in [("model_digest", "old"), ("request_filters", {"jurisdiction": "Kosovo", "version": None}),
                             ("query_cache_policy", "shared")]:
            changed = copy.deepcopy(record)
            changed["run"][field] = value
            with self.assertRaises(ValueError):
                runner.validate_response(self.gold, lock, changed)
        changed = copy.deepcopy(record)
        changed["provenance"] = "historical_reconstruction"
        with self.assertRaisesRegex(ValueError, "fresh experiment"):
            runner.validate_response(self.gold, lock, changed)

    def test_new_lock_rejects_changed_service_topology(self):
        lock, record = self.fixture()
        lock["client_api_url"] = runner.BASE
        lock["service_endpoints"] = {"generator_ollama": "http://192.168.1.20:11434",
                                     "embedding_ollama": "http://127.0.0.1:11435",
                                     "chroma": "http://127.0.0.1:8000"}
        lock["embedding_model"] = "nomic-embed-text:latest"
        lock["embedding_digest"] = "pinned-digest"
        lock["lock_hash"] = ec.sha(ec.canonical({k: v for k, v in lock.items() if k != "lock_hash"}))
        record["lock_hash"] = lock["lock_hash"]
        record["run"].update({key: lock[key] for key in
                              ("service_endpoints", "embedding_model", "embedding_digest")})
        runner.validate_response(self.gold, lock, record)
        changed = copy.deepcopy(record)
        changed["run"]["service_endpoints"]["generator_ollama"] = "http://127.0.0.1:11434"
        with self.assertRaisesRegex(ValueError, "service_endpoints"):
            runner.validate_response(self.gold, lock, changed)
        with patch.object(runner, "BASE", "http://192.168.1.21:8001"):
            with self.assertRaisesRegex(ValueError, "Client API URL"):
                runner.verify_lock(self.gold, lock, data=False)

    def test_new_collection_refuses_existing_folder_and_foreign_resume(self):
        lock, record = self.fixture()
        with tempfile.TemporaryDirectory() as temp, patch.object(runner, "verify_lock"), patch.object(runner, "health"), patch.object(runner, "answer_request") as request:
            folder = Path(temp)
            (folder / "run").mkdir()
            with self.assertRaisesRegex(ValueError, "already exists"):
                runner.collect(self.gold, lock, folder)
            record["experiment_id"] = "historical-experiment"
            (folder / "run/responses.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ordered prefix"):
                runner.collect(self.gold, lock, folder, resume=True)
            request.assert_not_called()

    def test_resume_regenerates_only_missing_records(self):
        lock, first = self.fixture()
        with tempfile.TemporaryDirectory() as temp, patch.object(runner, "verify_lock"), patch.object(runner, "health"):
            folder = Path(temp)
            (folder / "run").mkdir()
            (folder / "run/responses.jsonl").write_text(json.dumps(first) + "\n", encoding="utf-8")
            def response(payload):
                if payload["question"] == "Warmup only":
                    return {"excluded": True}
                row = source_record(self.gold, self.gold.questions[first["question_id"]], payload["system"])
                row["run"].update({key: value for key, value in first["run"].items() if key in runner.CONFIG_KEYS or key in
                                    ("generation_settings", "request_filters", "query_cache_policy")})
                row["run"].update(run_id="fresh-" + payload["system"], reranker="fixture",
                                  graph_hash=lock["graph_hash"], graph_status="author_reviewed")
                return row["run"]
            with patch.object(runner, "answer_request", side_effect=response) as request:
                runner.collect(self.gold, lock, folder, resume=True)
            self.assertEqual(request.call_count, 4)  # Excluded warmup + B, C, D; A preserved.
            bundle = ec.load(folder / "run/responses.json")
            self.assertEqual(len(bundle["records"]), 4)
            self.assertEqual(bundle["records"][0], first)
            evaluator.validate_bundle(self.gold, bundle, lock)

    def test_bounded_collection_saves_prefix_then_resumes_without_repeating_it(self):
        lock, first = self.fixture()
        with tempfile.TemporaryDirectory() as temp, patch.object(runner, "verify_lock"), patch.object(runner, "health"):
            folder = Path(temp)
            calls = []
            def response(payload):
                calls.append(payload["system"])
                if payload["question"] == "Warmup only":
                    return {"excluded": True}
                row = source_record(self.gold, self.gold.questions[first["question_id"]], payload["system"])
                row["run"].update({key: value for key, value in first["run"].items() if key in runner.CONFIG_KEYS or key in
                                   ("generation_settings", "request_filters", "query_cache_policy")})
                row["run"].update(run_id="batch-" + payload["system"], reranker="fixture",
                                  graph_hash=lock["graph_hash"], graph_status="author_reviewed")
                return row["run"]
            with patch.object(runner, "answer_request", side_effect=response):
                runner.collect(self.gold, lock, folder, max_requests=1)
                self.assertEqual(calls, ["C", "A"])
                self.assertFalse((folder / "run/responses.json").exists())
                self.assertEqual(len((folder / "run/responses.jsonl").read_text(encoding="utf-8").splitlines()), 1)
                runner.collect(self.gold, lock, folder, resume=True, max_requests=3)
            self.assertEqual(calls, ["C", "A", "C", "B", "C", "D"])
            bundle = ec.load(folder / "run/responses.json")
            self.assertEqual([r["run"]["system"] for r in bundle["records"]], list("ABCD"))

    def test_changed_data_rejected(self):
        lock, _ = self.fixture()
        lock["data_files_sha256"] = {"derived/model_lock.json": "changed"}
        lock["lock_hash"] = ec.sha(ec.canonical({k: v for k, v in lock.items() if k != "lock_hash"}))
        with self.assertRaisesRegex(ValueError, "data or reranker changed"):
            runner.verify_lock(self.gold, lock)

    def test_durable_export_preserves_answers_traces_and_pending_labels(self):
        lock, first = self.fixture()
        lock["question_ids"] = [first["question_id"]]
        lock["lock_hash"] = ec.sha(ec.canonical({k: v for k, v in lock.items() if k != "lock_hash"}))
        records = []
        for index, system in enumerate("ABCD"):
            record = source_record(self.gold, self.gold.questions[first["question_id"]], system)
            record.update({key: first[key] for key in ("provenance", "experiment_id", "repetition")},
                          sequence=index, lock_hash=lock["lock_hash"])
            record["run"].update(lock["configuration"], generation_settings=lock["generation_settings"],
                                 request_filters=lock["request_filters"], query_cache_policy=lock["query_cache_policy"],
                                 run_id="fixture-" + system, generation_parse_error=False, ollama_timings={"done_reason": "stop"},
                                 raw_citations=[])
            records.append(record)
        bundle = {"schema": "benchmark_runs_v1", "purpose": "development_validation", "experiment_id": lock["experiment_id"],
                  "inventory_hash": self.gold.manifest["inventory_hash"], "records": records}
        with tempfile.TemporaryDirectory() as temp, patch.object(exporter, "verify_lock"):
            folder, output = Path(temp) / "experiment", Path(temp) / "export"
            evaluator.write_json(folder / "experiment_lock.json", lock)
            evaluator.write_json(folder / "run/responses.json", bundle)
            exporter.export(folder, output)
            self.assertEqual(json.loads(gzip.decompress((output / "responses.json.gz").read_bytes())), bundle)
            metrics = ec.load(output / "metrics.json")
            self.assertEqual(metrics["semantic_review_counts"], {"pending": 4})
            self.assertEqual(len(ec.load(folder / "reviews/context_packets.json")), 3)
            self.assertIn(records[0]["run"]["answer"], (output / "answers_by_system.md").read_text(encoding="utf-8"))

    def test_all_reference_characters_preserved_and_negatives_have_no_atoms(self):
        draft = units.prepare(self.gold)
        self.assertEqual(len(draft["questions"]), 64)
        self.assertEqual(len(draft["negative_question_ids"]), 16)
        self.assertFalse(set(draft["questions"]) & set(draft["negative_question_ids"]))
        for qid, row in draft["questions"].items():
            reference = self.gold.questions[qid]["expected_answer_facts"]
            self.assertEqual("".join(a["reference_quote"] for a in row["atomic_facts"]), reference)
            for atom in row["atomic_facts"]:
                self.assertEqual(reference[atom["reference_start"]:atom["reference_end"]], atom["reference_quote"])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pending.json"
            evaluator.write_json(path, draft)
            with self.assertRaisesRegex(ValueError, "not approved"):
                ec.Gold(units_path=path)

    def test_pending_or_stale_unit_decisions_cannot_freeze(self):
        draft = units.prepare(self.gold)
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            evaluator.write_json(folder / "candidate.json", draft)
            rows = [{"question_id": qid, "decision": "pending", "candidate_units_hash": draft["units_hash"]}
                    for qid in draft["questions"]]
            def save_rows():
                with (folder / "decisions.csv").open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
            save_rows()
            with self.assertRaises(ValueError):
                units.approve(folder / "candidate.json", folder / "decisions.csv", folder / "approved.json")
            for row in rows:
                row["decision"] = "accept"
            rows[0]["candidate_units_hash"] = "different-rubric"
            save_rows()
            with self.assertRaises(ValueError):
                units.approve(folder / "candidate.json", folder / "decisions.csv", folder / "approved.json")
            rows[0]["candidate_units_hash"] = draft["units_hash"]
            save_rows()
            approved = units.approve(folder / "candidate.json", folder / "decisions.csv", folder / "approved.json")
            self.assertEqual(len(ec.Gold(units_path=folder / "approved.json").units), 64)
            self.assertEqual(approved["status"], "author_approved")  # Synthetic fixture only.


if __name__ == "__main__":
    unittest.main()
