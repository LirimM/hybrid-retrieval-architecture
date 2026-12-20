"""Effective model selection and experiment identity guards."""
import os
import unittest
from unittest.mock import patch

import model_selection
import pipeline
from reranker import Reranker
import run_experiment


class SecondaryModelTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
