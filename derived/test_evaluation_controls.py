"""Regression gates for control isolation, prompt parity and accepted-review mapping."""
import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from evaluation_core import Gold, binding, semantic, sha
from evaluation_controls import ControlIndex, oracle_context, fuse
from performance_measurements import descendants, timing_summary, MemoryMonitor
from reconcile_benchmark_review import reviewed_bundle
from complete_calibration_mappings import build, PREVIOUS


class Mappings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold = Gold(); cls.bundle = reviewed_bundle(cls.gold)
        cls.mappings, cls.rows = build(cls.gold, cls.bundle)

    def test_preserves_every_accepted_fact(self):
        old = json.loads((PREVIOUS / "answer_labels.json").read_text(encoding="utf-8"))
        self.assertEqual(len(self.mappings["answers"]), 24)
        self.assertEqual(sum(len(r["claims"]) for r in self.mappings["answers"].values()), 86)
        for sample, row in self.mappings["answers"].items():
            self.assertEqual(row["facts"], old[sample]["facts"])
            if old[sample]["status"] == "complete":
                self.assertEqual(row, old[sample])
        self.assertEqual(Counter(i["label"] for a in old.values() for i in a["facts"].values()),
                         {"correct": 36, "missing": 8, "contradicted": 8})

    def test_repository_annotations_cannot_impersonate_human_review(self):
        record = next(r for r in self.bundle["records"] if r["run"]["system"] == "A")
        review = self.mappings["answers"]["S" + binding(self.gold, record)[:16]]
        with self.assertRaisesRegex(ValueError, "Automated suggestions"):
            semantic(self.gold, record, review)

    def test_correct_abstentions_and_source_conflict(self):
        negatives = {r["system"]: r["correct_abstention"] for r in self.rows if not r["answerable"]}
        self.assertEqual(negatives, {"A": 0, "B": 0, "C": 1, "D": 1})
        review = self.mappings["answers"]["Sb49f729f249875f3"]
        conflicted = next(c for c in review["claims"] if "definitively expired" in c["text"])
        self.assertEqual(conflicted["correctness"], "not_established")
        self.assertEqual(conflicted["grounding"], "supported")
        self.assertEqual(len(conflicted["source_spans"]), 2)


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from graph_retrieval import CandidateReviewedGraph
        cls.gold = Gold()
        cls.graph = CandidateReviewedGraph(cls.gold.manifest["corpus_hash"])
        cls.controls = ControlIndex(cls.graph)
        cls.by_id = {cid: {} for rows in cls.graph.cases.values() for row in rows for cid in row["support_chunks"]}

    def test_citation_removal_is_honestly_equivalent(self):
        args = ("Compare property restrictions in KI214/23", ["case_ki214_23"], set(self.by_id), self.by_id)
        original = self.graph.expand(*args)
        control = self.controls.expand("no_citations", *args)
        for key in original:
            self.assertEqual(original[key], control[key])
        self.assertIn("unchanged", control["operational_equivalence"])

    def test_structure_does_not_consult_semantics(self):
        args = ("Article 46 property", ["case_ki214_23"], set(self.by_id), self.by_id)
        before = self.controls.expand("structure_citations", *args)
        graph = copy.deepcopy(self.graph)
        for rows in graph.cases.values():
            for row in rows:
                for key in ("right", "issue", "article", "outcome"):
                    row[key] = "scrambled"
        after = ControlIndex(graph).expand("structure_citations", *args)
        self.assertEqual(before, after)
        self.assertTrue(all(p["relation"] == "cites" for p in before["paths"]))

    def test_flat_metadata_avoids_graph_expansion(self):
        with patch.object(self.graph, "expand", side_effect=AssertionError("Traversal forbidden")):
            result = self.controls.expand("flat_metadata", "property compensation", ["case_ki214_23"], set(self.by_id), self.by_id)
        self.assertTrue(result["candidates"])
        self.assertEqual(result["paths"], [])
        self.assertLessEqual(len(result["candidates"]), 20)

    def test_oracle_complete_sets_and_negative_not_applicable(self):
        q = self.gold.questions["dev_kosovo_011"]
        context = oracle_context(self.gold, q)
        self.assertEqual(context["status"], "ready")
        self.assertEqual(len(context["evidence"]), len(q["complete_evidence_sets"][0]["spans"]))
        self.assertLessEqual(context["tokens"], 3000)
        self.assertEqual(oracle_context(self.gold, self.gold.questions["dev_kosovo_015"])["status"], "not_applicable_negative")
        oversized = copy.deepcopy(q)
        oversized["complete_evidence_sets"][0]["spans"] *= 9
        self.assertEqual(oracle_context(self.gold, oversized)["status"], "no_complete_set_fits_budget")

    def test_prompt_bytes_match_unmodified_answer_endpoint(self):
        import search_api as api
        from evaluation_service import rag_prompt
        item = {"id": "test", "doc_id": "doc", "page": 1, "start": 0, "end": 4, "text": "test", "path": "source.pdf", "source_location": "p.1"}
        fake = {"results": [item], "stage_ids": {"retrieval_pool": ["test"], "fusion_candidates": ["test"], "reranked_candidates": ["test"]}}
        state = {"info": {"corpus_hash": "corpus", "collection": "collection", "extraction": "test"},
                 "lock": {"generator": {"name": "qwen3.5:4b", "digest": "digest"}}, "graph": None,
                 "items": [{"jurisdiction": "Kosovo"}], "by_id": {"test": item}, "runtime_fingerprint": {"test": "fixed"}}
        captured = []
        def ollama(path, body=None):
            if path == "/api/tags":
                return {"models": [{"name": "qwen3.5:4b", "digest": "digest"}]}
            captured.append(body)
            return {"response": '{"answer":"test","abstained":false,"citations":["E1"]}'}
        with tempfile.TemporaryDirectory() as temp, patch.dict(api.state, state, clear=True), patch.object(api, "ART", Path(temp)), patch.object(api, "search", return_value=fake), patch.object(api, "api", side_effect=ollama):
            api.answer(api.AnswerRequest(question="What is supported?", system="B"))
        self.assertEqual(captured[0]["prompt"], rag_prompt("What is supported?", [item]))

    def test_final_oracle_is_disabled_by_default(self):
        from fastapi import HTTPException
        import evaluation_service as service
        q = next(q for q in self.gold.questions.values() if q["split"] == "final_test")
        with patch.object(service, "check_loaded"), patch.dict("os.environ", {"ENABLE_FINAL_RESEARCH": ""}):
            with self.assertRaises(HTTPException) as error:
                service.control(service.ControlRequest(control="gold_context", question_id=q["question_id"], question=q["question"], generate=True))
        self.assertEqual(error.exception.status_code, 409)

    def test_all_approved_answerable_oracle_sets_fit_common_budget(self):
        for q in self.gold.questions.values():
            if q["answerable"]:
                self.assertEqual(oracle_context(self.gold, q)["status"], "ready", q["question_id"])


class Performance(unittest.TestCase):
    def test_unload_waits_for_actual_model_absence(self):
        import evaluation_service as service
        state = {"reranker": SimpleNamespace(model=object(), tokenizer=object(), score_cache={}),
                 "lock": {"generator": {"name": "qwen3.5:4b"}}, "info": {"model": "nomic-embed-text:latest"}}
        replies = iter([{"models": [{"name": "qwen3.5:4b"}]}, {"models": []}])
        with patch.object(service, "check_loaded"), patch.dict(service.base.state, state, clear=True), patch.object(service.base, "api", side_effect=lambda path, body=None: next(replies) if path == "/api/ps" else {}), patch.object(service.time, "sleep") as sleep:
            result = service.reset_models()
        sleep.assert_called_once_with(.1)
        self.assertTrue(result["reranker_unloaded"])

    def test_unload_never_labels_still_resident_model_cold(self):
        import evaluation_service as service
        from fastapi import HTTPException
        state = {"reranker": SimpleNamespace(model=object(), tokenizer=object(), score_cache={}),
                 "lock": {"generator": {"name": "qwen3.5:4b"}}, "info": {"model": "nomic-embed-text:latest"}}
        with patch.object(service, "check_loaded"), patch.dict(service.base.state, state, clear=True), patch.object(service.base, "api", return_value={"models": [{"name": "qwen3.5:4b"}]}), patch.object(service.time, "monotonic", side_effect=[0, 11]):
            with self.assertRaises(HTTPException) as error:
                service.reset_models()
        self.assertEqual(error.exception.status_code, 409)

    def test_descendant_memory_scope(self):
        processes = {1: {"parent": 0}, 2: {"parent": 1}, 3: {"parent": 2}, 4: {"parent": 0}}
        self.assertEqual(descendants(processes, [1]), {1, 2, 3})

    def test_timing_denominators_and_quantiles(self):
        rows = [{"condition": "warm", "system": "D", "client_seconds": value,
                 "memory": {"sampled_peak_sum_rss_bytes": 100}} for value in (1, 3)]
        metrics = timing_summary(rows)["warm/D"]
        self.assertEqual(metrics["measurements"]["client_seconds"], {"n": 2, "p50": 2., "p95": 2.9})
        self.assertIsNone(metrics["measurements"]["generation_seconds"]["p50"])
        self.assertTrue(metrics["small_sample"])


if __name__ == "__main__":
    unittest.main()
