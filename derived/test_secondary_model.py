"""Effective model selection and experiment identity guards."""
import os
import io
import json
import unittest
from unittest.mock import PropertyMock, patch

import model_selection
import pipeline
from reranker import Reranker
import run_experiment


class SecondaryModelTests(unittest.TestCase):
    def test_embedding_and_generator_use_separate_ollama_origins(self):
        with patch.object(pipeline, "EMBED_OLLAMA", "http://127.0.0.1:11435"), patch.object(
                pipeline, "OLLAMA", "http://192.168.1.20:11434"), patch.object(
                pipeline, "json_request", return_value={}) as request:
            pipeline.api("/api/tags")
            pipeline.generator_api("/api/tags")
        self.assertEqual(request.call_args_list[0].args[0], "http://127.0.0.1:11435/api/tags")
        self.assertEqual(request.call_args_list[1].args[0], "http://192.168.1.20:11434/api/tags")

    def test_ollama_endpoints_must_be_http_origins(self):
        self.assertEqual(pipeline.ollama_url("http://127.0.0.1:11435/"), "http://127.0.0.1:11435")
        for value in ("https://192.168.1.20:11434", "http://host:11434/api", "http://host"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                pipeline.ollama_url(value)

    def test_default_and_secondary_locks_are_distinct(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(model_selection.lock_path(), model_selection.DEFAULT_LOCK)
            original = model_selection.load_lock()
            self.assertEqual(original["generator"]["name"], "qwen3.5:4b")
        secondary = model_selection.ROOT / "physical-nodes/configs/model-secondary.json"
        with patch.dict(os.environ, {"THESIS_MODEL_LOCK": str(secondary)}):
            lock = model_selection.load_lock()
            self.assertEqual(lock["generator"]["name"], "gemma4:e2b-it-qat")
            self.assertEqual(lock["reranker"], original["reranker"])

    def test_lock_cannot_escape_checkout(self):
        with patch.dict(os.environ, {"THESIS_MODEL_LOCK": str(model_selection.ROOT.parent / "elsewhere.json")}):
            with self.assertRaisesRegex(ValueError, "inside this checkout"):
                model_selection.lock_path()

    def test_health_rejects_different_selected_generator(self):
        with patch("run_experiment.file_hash", return_value="hash"):
            with patch("run_experiment.load_lock", return_value={"generator": {"name": "gemma", "digest": "new"}}):
                value = {"profile": "candidate", "corpus_hash": "corpus", "graph_hash": "graph",
                         "graph_status": "author_reviewed", "reranker_available": True,
                         "evidence_trace_schema": "evidence_trace_v1",
                         "runtime_fingerprint": {"search_api.py": "hash"},
                         "model": "qwen", "model_digest": "old"}
                gold = type("GoldStub", (), {"manifest": {"corpus_hash": "corpus", "graph_freeze_hash": "graph"}})()
                with self.assertRaisesRegex(ValueError, "effective model lock"):
                    run_experiment.check_health(gold, value)

    def test_low_memory_embed_and_reranker_release(self):
        with patch.object(pipeline, "LOW_MEMORY", True), patch.object(
                pipeline, "api", return_value={"embeddings": [[1.0, 2.0]]}) as api:
            pipeline.embed(["search_query: example"])
            self.assertEqual(api.call_args.args[1]["keep_alive"], 0)
        reranker = Reranker()
        reranker.model = object()
        reranker.tokenizer = object()
        reranker.release()
        self.assertIsNone(reranker.model)
        self.assertIsNone(reranker.tokenizer)

    def test_low_memory_reranks_in_worker_without_loading_parent_model(self):
        items = [{"id": "one", "text": "First"}, {"id": "two", "text": "Second"}]
        with patch("reranker.LOW_MEMORY", True), patch.object(
                Reranker, "available", new_callable=PropertyMock, return_value=True), patch.object(
                Reranker, "score_isolated", return_value=[0.2, 0.9]) as isolated, patch.object(
                Reranker, "load_model") as loaded:
            ordered, status = Reranker().rerank("question", items)
        isolated.assert_called_once_with("question", ["First", "Second"])
        loaded.assert_not_called()
        self.assertEqual([item["id"] for item in ordered], ["two", "one"])
        self.assertIn("Qwen3-Reranker", status)

    def test_worker_transport_preserves_approved_unicode(self):
        class CapturedInput(io.StringIO):
            def close(self):
                self.sent = self.getvalue()
                super().close()

        class Worker:
            def __init__(self):
                self.stdin = CapturedInput()
                self.stdout = io.StringIO("[0.5]")
                self.returncode = 0
            def __enter__(self):
                return self
            def __exit__(self, *_):
                return False
            def poll(self):
                return 0

        worker = Worker()
        sent = worker.stdin
        with patch("reranker.subprocess.Popen", return_value=worker):
            self.assertEqual(Reranker().score_isolated("Skënderbeu", ["Article 46 – property"]), [0.5])
        sent.sent.encode("ascii")
        self.assertEqual(json.loads(sent.sent),
                         {"query": "Skënderbeu", "documents": ["Article 46 – property"]})


if __name__ == "__main__":
    unittest.main()
