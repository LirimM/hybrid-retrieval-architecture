"""Metric parity, guardrails, population accounting and immutable publication."""
import copy
import unittest

import compute_oracle_diagnostic as scorer
from diagnostic_review import main_inputs, source_labels
from evaluation_core import BENCH, binding, emitted_citations, qualifications, semantic, sha
from exploratory_review import check_protected, load


class OracleDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold, cls.state, cls.rows, cls.packets, cls.failures, _ = scorer.input_data()
        cls.report = load(scorer.OUT / "metrics.json")
        cls.audit = load(scorer.OUT / "validation.json")

    def score(self, p=None, a=None, c=None):
        p = p if p is not None else self.packets[0]
        return scorer.score_adjudicated(self.gold, p,
            a if a is not None else self.state["answer_labels"][p["oracle_id"]],
            c if c is not None else self.state["context_labels"][p["oracle_id"]])

    def test_exact_metric_parity_for_all_288_main_answerable_rag_responses(self):
        gold, main, _, _ = main_inputs()
        tested = 0
        for record in main["records"]:
            q, run = gold.questions[record["question_id"]], record["run"]
            if not q["answerable"] or run["system"] == "A":
                continue
            _, _, a, c = source_labels(gold, record)
            trace = run["evidence_trace"]
            p = {"question_id": q["question_id"], "question": q["question"], "binding": binding(gold, record),
                "atomic_facts": gold.atoms(q), "qualifications": qualifications(q),
                "supplied_evidence": [{**trace["passages"][pid], "label": f"E{i}"}
                    for i, pid in enumerate(trace["stages"]["final_context"], 1)],
                "answer": run["answer"], "emitted_citations": emitted_citations(run),
                "parse_error": run.get("generation_parse_error", False)}
            with self.subTest(question=record["question_id"], system=run["system"]):
                self.assertEqual(scorer.score_adjudicated(gold, p, a, c), semantic(gold, record, a, c))
            tested += 1
        self.assertEqual(tested, 288)

    def test_all_96_metrics_reproduce_with_split_and_domain_denominators(self):
        self.assertEqual(self.rows, load(scorer.OUT / "per_response.json"))
        expected = {"pilot": 16, "development": 16, "final_test": 64, "final_test_kosovo": 52,
            "final_test_constitutions": 12, "pilot_development_exploratory": 32, "all_96_diagnostic_descriptive": 96}
        self.assertEqual({k: len(v) for k, v in scorer.populations(self.rows).items()}, expected)
        for name, rows in scorer.populations(self.rows).items():
            self.assertEqual(scorer.scoped_aggregate(rows, name)["ORACLE"], self.report["groups"][name])
        counts = self.report["groups"]["all_96_diagnostic_descriptive"]["micro_answer"]["counts"]
        self.assertEqual((counts["required_facts"], counts["correct_facts"], counts["claims"]), (317, 262, 267))

    def test_exact_gold_coverage_does_not_override_five_accepted_semantic_gaps(self):
        gaps = {"pilot_kosovo_012", "dev_kosovo_001", "dev_kosovo_009", "FT-B2-10", "FT-B4-11"}
        self.assertEqual({r["question_id"] for r in self.rows if not r["context_sufficient"]}, gaps)
        self.assertEqual(sum(r["all_evidence_at_3000"] for r in self.rows), 96)
        self.assertEqual(sum(r["context_sufficient"] for r in self.rows), 91)
        self.assertEqual(sum(r["strict_answer_success"] for r in self.rows), 41)
        self.assertEqual(sum(r["sufficient_context_answer_failure"] for r in self.rows), 50)

    def test_pending_wrong_binding_and_partial_labels_are_rejected(self):
        p = self.packets[0]
        for field, value in (("status", "pending"), ("origin", "automated"), ("binding", "other_answer")):
            a = copy.deepcopy(self.state["answer_labels"][p["oracle_id"]])
            a[field] = value
            with self.assertRaises(ValueError):
                self.score(p, a=a)
        a = copy.deepcopy(self.state["answer_labels"][p["oracle_id"]])
        next(iter(a["facts"].values()))["label"] = "partial"
        with self.assertRaises(ValueError):
            self.score(p, a=a)

    def test_claims_need_literal_prose_and_actual_context_witnesses(self):
        p = next(p for p in self.packets if self.state["answer_labels"][p["oracle_id"]]["claims"][0]["grounding"] == "supported")
        a = copy.deepcopy(self.state["answer_labels"][p["oracle_id"]])
        a["claims"][0]["answer_quote"] = "This quotation was never generated."
        with self.assertRaisesRegex(ValueError, "quotation"):
            self.score(p, a=a)
        a = copy.deepcopy(self.state["answer_labels"][p["oracle_id"]])
        a["claims"][0]["evidence_labels"] = ["E999"]
        with self.assertRaisesRegex(ValueError, "witness"):
            self.score(p, a=a)

    def test_raw_malformed_identifiers_cannot_receive_support(self):
        by_id = {p["oracle_id"]: p for p in self.packets}
        chosen = next(r for r in self.rows if r["invalid_emitted_ids"] and any(
            set(g["labels"]) & set(r["invalid_emitted_ids"])
            for c in self.state["answer_labels"][r["oracle_id"]]["claims"] for g in c["citation_groups"]))
        p = by_id[chosen["oracle_id"]]
        a = copy.deepcopy(self.state["answer_labels"][p["oracle_id"]])
        g = next(g for c in a["claims"] for g in c["citation_groups"] if set(g["labels"]) & set(chosen["invalid_emitted_ids"]))
        g["support"] = "supported"
        with self.assertRaisesRegex(ValueError, "Invalid citation identifier"):
            self.score(p, a=a)
        self.assertEqual(sum(bool(r["invalid_emitted_ids"]) for r in self.rows), 25)

    def test_main_comparisons_use_exactly_the_same_question_membership(self):
        main = load(BENCH / "supplementary_120_results_v1/per_response.json")
        for scope, rows in scorer.populations(self.rows).items():
            ids = {r["question_id"] for r in rows}
            selected = [r for r in main if r["question_id"] in ids and r["system"] in {"C", "D"}]
            self.assertEqual(len(selected), 2 * len(ids))
            measured = scorer.scoped_aggregate([*selected, *rows], scope)
            self.assertEqual(measured, self.report["matched_main_comparisons_descriptive"][scope])

    def test_ranking_and_negative_controls_are_not_misreported_as_zero(self):
        for row in self.rows:
            self.assertEqual(row["condition"], "gold_context")
            self.assertTrue(row["answerable"])
            self.assertEqual(row["system"], "ORACLE")
            for field in ("ndcg_at_10", "recall_at_5", "recall_at_10", "recall_at_20", "correct_abstention"):
                self.assertIsNone(row[field])
        self.assertEqual(self.report["negative_requests_not_applicable"], 24)
        self.assertEqual(self.report["new_generations"], 0)
        self.assertEqual(self.report["new_independent_questions"], 0)
        self.assertFalse(self.report["primary_main_results_changed"])

    def test_protected_results_and_published_outputs_are_immutable_on_rerun(self):
        check_protected(self.audit["input_files_sha256"])
        for name, digest in self.audit["output_files_sha256"].items():
            self.assertEqual(sha((scorer.OUT / name).read_bytes()), digest)
        before = {p: p.read_bytes() for p in scorer.OUT.rglob("*") if p.is_file()}
        scorer.run()
        self.assertEqual(before, {p: p.read_bytes() for p in scorer.OUT.rglob("*") if p.is_file()})


if __name__ == "__main__":
    unittest.main()
