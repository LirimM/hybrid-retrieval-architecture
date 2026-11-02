"""Metric boundary tests and validation using frozen pilot/development source spans."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import evaluation_core as ec
import evaluate_benchmark as cli
from evaluation_traces import capture


def source_record(gold, q, system="D"):
    spans = q["complete_evidence_sets"][0]["spans"] if q["answerable"] else []
    items = {f"span{i}": {"id": f"span{i}", "doc_id": s["doc_id"], "start": s["start"], "end": s["end"],
                          "page": s["pdf_pages"][0], "text": gold.span(s)} for i, s in enumerate(spans)}
    ids = list(items) if system != "A" else []
    stages = {name: ids for name in ("retrieval_pool", "fusion_candidates", "reranked_candidates",
                                    "packing_candidates", "final_context")}
    run = {"system": system, "question": q["question"], "answer": "Claim one. Claim two. Claim three.",
           "abstained": False, "citations": [], "corpus_hash": gold.manifest["corpus_hash"],
           "evidence": [{"id": key} for key in ids], "evidence_trace": capture(stages, items),
           "evidence_token_estimate": sum(len(ec.TOKEN.findall(items[key]["text"])) for key in ids)}
    return {"question_id": q["question_id"], "run": run}


def complete_review(gold, record, count_correct=None):
    q = gold.questions[record["question_id"]]
    review = cli.assessment_template(gold, record)
    atoms = gold.atoms(q)
    n = len(atoms) if count_correct is None else count_correct
    for i, item in enumerate(review["facts"].values()):
        item.update(label="correct" if i < n else "missing", reason="Synthetic expected label")
    for item in review["qualifications"].values():
        item.update(label="satisfied", reason="Synthetic expected label")
    refs = q["complete_evidence_sets"][0]["spans"] if q["answerable"] else []
    review.update(status="complete", claim_inventory_complete=True, answer_behavior="answered" if q["answerable"] else "abstained",
                  negative_scope="not_applicable" if q["answerable"] else "correct")
    review["claims"] = [{"claim_id": f"C{i}", "text": "Fixture claim", "answer_quote": "Claim one.",
                         "correctness": "correct", "grounding": "supported" if record["run"]["system"] != "A" else "not_applicable",
                         "source_spans": refs[:1], "evidence_labels": ["E1"] if record["run"]["system"] != "A" else [],
                         "citation_groups": [], "reason": "Synthetic label; not human evaluation"} for i in range(n)]
    return review


class EvidenceBoundaryTests(unittest.TestCase):
    def test_or_sets_and_adjacent_union_without_gap(self):
        s = lambda a, b, doc="x": {"doc_id": doc, "start": a, "end": b}
        q = {"answerable": True, "complete_evidence_sets": [
            {"set_id": "E1", "spans": [s(0, 10), s(20, 30)]},
            {"set_id": "E2", "spans": [s(40, 50)]}]}
        self.assertEqual(ec.evidence_score(q, [s(0, 5), s(5, 10), s(20, 30)])["all_evidence"], 1)
        self.assertEqual(ec.evidence_score(q, [s(0, 4), s(5, 10), s(20, 30)])["all_evidence"], 0)
        self.assertEqual(ec.evidence_score(q, [s(40, 50)])["all_evidence"], 1)
        self.assertEqual(ec.evidence_score(q, [s(0, 30, "other")])["span_recall"], 0)
        self.assertEqual(ec.evidence_score(q, [s(0, 10)] )["span_recall"], .5)

    def test_pool_judgments_are_not_assumed_irrelevant(self):
        self.assertIsNone(ec.ndcg_at_10(["a"], ["a", "b"], {"a": 2}))
        self.assertEqual(ec.ndcg_at_10(["a", "b"], ["a", "b"], {"a": 2, "b": 0}), 1)
        self.assertLess(ec.ndcg_at_10(["b", "a"], ["a", "b"], {"a": 2, "b": 0}), 1)

    def test_paired_intervals_and_cluster_limits(self):
        pairs = [{"C": 0, "D": 1, "family": "x"}, {"C": 1, "D": 1, "family": "y"}]
        a = ec.paired_bootstrap(pairs, resamples=80)
        self.assertEqual(a, ec.paired_bootstrap(pairs, resamples=80))
        self.assertEqual(a["difference_percentage_points"], 50)
        self.assertEqual((a["wins"], a["ties"]), (1, 1))
        self.assertIsNone(ec.paired_bootstrap(pairs[:1], resamples=10)["ci95_percentage_points"])


class FrozenDevelopmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold = ec.Gold()

    def test_all_40_gold_records_with_source_context_oracles(self):
        positives = negatives = 0
        for q in self.gold.questions.values():
            if q["split"] == "final_test":
                continue
            record = source_record(self.gold, q)
            score = ec.mechanical(self.gold, record)
            if q["answerable"]:
                positives += 1
                self.assertEqual(score["all_evidence_at_3000"], 1, q["question_id"])
                for omitted in range(len(q["complete_evidence_sets"][0]["spans"])):
                    changed = copy.deepcopy(record)
                    ids = changed["run"]["evidence_trace"]["stages"]["final_context"].copy()
                    ids.pop(omitted)
                    changed["run"]["evidence_trace"]["stages"]["final_context"] = ids
                    changed["run"]["evidence"] = [{"id": key} for key in ids]
                    changed["run"]["evidence_token_estimate"] = sum(len(ec.TOKEN.findall(changed["run"]["evidence_trace"]["passages"][key]["text"])) for key in ids)
                    self.assertEqual(ec.mechanical(self.gold, changed)["all_evidence_at_3000"], 0)
            else:
                negatives += 1
                self.assertIsNone(score["all_evidence_at_3000"])
        self.assertEqual((positives, negatives), (32, 8))

    def test_wrong_question_corpus_offsets_text_and_budget_rejected(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_005"])
        for mutation in ("question", "corpus", "offset", "text", "budget"):
            changed = copy.deepcopy(record)
            run = changed["run"]
            if mutation == "question": run["question"] += " changed"
            if mutation == "corpus": run["corpus_hash"] = "old"
            if mutation == "offset": run["evidence_trace"]["passages"]["span0"]["start"] += 1
            if mutation == "text": run["evidence_trace"]["passages"]["span0"]["text"] = "invented"
            if mutation == "budget": run["evidence_token_estimate"] = 3001
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                ec.mechanical(self.gold, changed)

    def test_fact_partial_credit_and_correctness_distinct_from_grounding(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_005"])
        review = complete_review(self.gold, record, 2)
        result = ec.semantic(self.gold, record, review)
        self.assertAlmostEqual(result["fact_recall"], 2/3)
        self.assertEqual(result["factual_precision"], 1)
        self.assertAlmostEqual(result["fact_f1"], .8)
        self.assertEqual(result["strict_answer_success"], 0)
        review = complete_review(self.gold, record)
        for c in review["claims"]: c.update(grounding="unsupported", evidence_labels=[])
        result = ec.semantic(self.gold, record, review)
        self.assertEqual((result["fact_f1"], result["faithfulness"], result["strict_answer_success"], result["grounded_answer_success"]), (1, 0, 1, 0))

    def test_pending_and_automated_judgments_cannot_become_accuracy(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_003"])
        self.assertIsNone(ec.semantic(self.gold, record)["fact_f1"])
        review = complete_review(self.gold, record)
        review["origin"] = "llm"
        with self.assertRaises(ValueError): ec.semantic(self.gold, record, review)
        review["origin"] = "human"
        record["run"]["answer"] += " changed"
        with self.assertRaises(ValueError): ec.semantic(self.gold, record, review)

    def test_invalid_citations_cannot_disappear_from_precision(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_003"])
        record["run"]["raw_citations"] = ["E1", "E999"]
        record["run"]["answer"] += " [E2]"
        review = complete_review(self.gold, record)
        review["claims"][0]["citation_groups"] = [{"labels": ["E1"], "support": "supported", "reason": "Fixture"}]
        with self.assertRaises(ValueError): ec.semantic(self.gold, record, review)
        review["unassigned_citations"] = [{"label": label, "reason": "No supported association"} for label in ("E999", "E2")]
        result = ec.semantic(self.gold, record, review)
        self.assertAlmostEqual(result["citation_precision"], 1/3)
        self.assertEqual(result["citation_coverage"], 1)

    def test_stage_loss_and_missing_final_units_fail_closed(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_003"])
        record["run"]["evidence_trace"]["stages"]["final_context"] = []
        record["run"].update(evidence=[], evidence_token_estimate=0)
        self.assertEqual(ec.mechanical(self.gold, record)["evidence_failure_observation"], "annotated_evidence_lost_in_selection_or_packing")
        record["run"]["evidence_trace"]["stages"]["fusion_candidates"] = []
        self.assertEqual(ec.mechanical(self.gold, record)["evidence_failure_observation"], "annotated_evidence_lost_before_reranking")
        changed_gold = copy.copy(self.gold)
        changed_gold.questions = copy.deepcopy(self.gold.questions)
        del changed_gold.questions[record["question_id"]]["atomic_facts"]
        review = complete_review(self.gold, record)
        with self.assertRaises(ValueError): ec.semantic(changed_gold, record, review)

    def test_added_claim_and_negative_mixed_abstention(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_005"])
        review = complete_review(self.gold, record)
        claim = copy.deepcopy(review["claims"][0])
        claim.update(claim_id="extra", correctness="not_established", grounding="unsupported", source_spans=[], evidence_labels=[])
        review["claims"].append(claim)
        score = ec.semantic(self.gold, record, review)
        self.assertEqual(score["unsupported_claim_rate"], .25)
        self.assertEqual(score["strict_answer_success"], 0)
        record = source_record(self.gold, self.gold.questions["pilot_kosovo_013"])
        review = complete_review(self.gold, record)
        self.assertEqual(ec.semantic(self.gold, record, review)["correct_abstention"], 1)
        review["answer_behavior"] = "mixed"
        self.assertEqual(ec.semantic(self.gold, record, review)["correct_abstention"], 0)

    def test_context_sufficiency_is_separate_and_source_linked(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_003"])
        label = cli.assessment_template(self.gold, record, context=True)
        label["status"] = "complete"
        for row in list(label["facts"].values()) + list(label["qualifications"].values()):
            row.update(label="supported", reason="Fixture", evidence_labels=["E1"])
        score = ec.semantic(self.gold, record, context=label)
        self.assertEqual(score["context_sufficient"], 1)
        self.assertIsNone(score["fact_f1"])
        next(iter(label["facts"].values()))["evidence_labels"] = ["E999"]
        with self.assertRaises(ValueError): ec.semantic(self.gold, record, context=label)

    def test_macro_and_micro_use_different_denominators(self):
        rows = []
        for qid, correct in (("dev_kosovo_003", 1), ("dev_kosovo_005", 0)):
            record = source_record(self.gold, self.gold.questions[qid])
            row = ec.mechanical(self.gold, record)
            row.update(ec.semantic(self.gold, record, complete_review(self.gold, record, correct)))
            rows.append(row)
        group = ec.aggregate(rows)["development/D/answerable"]
        self.assertEqual(group["fact_f1"]["macro"], .5)
        self.assertEqual(group["micro_answer"]["recall"], .25)
        self.assertAlmostEqual(group["micro_answer"]["f1"], .4)

    def test_final_lock_and_changed_scoring_units_are_enforced(self):
        record = source_record(self.gold, self.gold.questions["dev_kosovo_003"])
        bundle = {"schema": "benchmark_runs_v1", "purpose": "final_evaluation",
                  "inventory_hash": self.gold.manifest["inventory_hash"], "records": [record]}
        with self.assertRaisesRegex(ValueError, "frozen experiment"):
            cli.validate_bundle(self.gold, bundle)
        reviewed = complete_review(self.gold, record)
        changed = copy.copy(self.gold)
        changed.units_hash = "another-approved-scoring-version"
        with self.assertRaisesRegex(ValueError, "different answer"):
            ec.semantic(changed, record, reviewed)

    def test_api_traces_all_four_paths_without_external_services(self):
        import search_api as api
        import numpy as np
        q = self.gold.questions["pilot_kosovo_001"]
        record = source_record(self.gold, q)
        items = list(record["run"]["evidence_trace"]["passages"].values())
        for item in items:
            item.update(path="source.pdf", source_location="p.27", label="numbered_124", kind="judgment",
                        jurisdiction="Kosovo", version="test")
        graph = Mock(spec=api.CandidateDevelopmentGraph)
        graph.expand.return_value = {"candidates": [{"id": x["id"]} for x in items], "graph_hash": "test",
                                     "paths": [], "assessment_bundles": []}
        graph.index = {"graph_hash": "test"}
        reranker = Mock()
        reranker.rerank.side_effect = lambda query, rows: (list(reversed(rows)), "fixture")
        bm25 = Mock(); bm25.retrieve.return_value = (np.array([[0, 1]]), None)
        collection = Mock(); collection.query.return_value = {"ids": [[x["id"] for x in items]]}
        state = {"info": {"corpus_hash": self.gold.manifest["corpus_hash"], "collection": "test", "extraction": "test"},
                 "items": items, "by_id": {x["id"]: x for x in items}, "collection": collection,
                 "bm25": bm25, "reranker": reranker, "graph": graph, "graph_status": "fixture",
                 "lock": {"generator": {"name": "fixture", "digest": "fixture"}}, "runtime_fingerprint": {}}
        def generate(path, payload=None):
            if path == "/api/tags": return {"models": [{"name": "fixture", "digest": "fixture"}]}
            return {"response": json.dumps({"answer": "Fixture only", "abstained": False, "claims": [], "citations": ["E1", "E999"]})}
        with tempfile.TemporaryDirectory() as tmp, patch.object(api, "ART", Path(tmp)), patch.object(api, "state", state), patch.object(api, "api", generate), patch.object(api, "query_embedding", return_value=np.array([1.0])):
            for system in "ABCD":
                run = api.answer(api.AnswerRequest(question=q["question"], system=system, jurisdiction="Kosovo"))
                ec.validate_run(self.gold, {"question_id": q["question_id"], "run": run})
                self.assertEqual(run["raw_citations"], ["E1", "E999"])
                if system != "A": self.assertIn("reranked_candidates", run["evidence_trace"]["stages"])

    def test_blinded_review_roundtrip_and_protected_annotations(self):
        records = [source_record(self.gold, self.gold.questions["dev_kosovo_003"], s) for s in "ABCD"]
        bundle = {"schema": "benchmark_runs_v1", "purpose": "development_validation",
                  "inventory_hash": self.gold.manifest["inventory_hash"], "records": records}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            cli.validate_bundle(self.gold, bundle)
            cli.prepare_reviews(self.gold, bundle, folder)
            packets = ec.load(folder / "answer_packets.json")
            self.assertTrue(all("system" not in p and "binding" not in p for p in packets))
            self.assertTrue(all("answer" not in p for p in ec.load(folder / "context_packets.json")))
            rows, summary = cli.score(self.gold, bundle, folder)
            self.assertEqual(summary["semantic_review_counts"], {"pending": 4})
            self.assertTrue(all(r["fact_f1"] is None for r in rows))
            labels = ec.load(folder / "answer_labels.json")
            labels[next(iter(labels))]["answer_behavior"] = "answered"
            cli.write_json(folder / "answer_labels.json", labels)
            with self.assertRaises(ValueError): cli.prepare_reviews(self.gold, bundle, folder)


if __name__ == "__main__":
    unittest.main()
