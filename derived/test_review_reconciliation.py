"""Review import must remain source-bound and must never invent missing scores."""
import copy
import unittest

import reconcile_benchmark_review as r
from evaluation_core import Gold, load, semantic, verify_hash


class ReviewReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold = Gold()
        cls.inputs = load(r.OUTPUT / "supplied_reviews.json")
        cls.tables = cls.inputs["tables"]
        cls.candidate = load(r.BENCH / "final_test_atomic_units_v1.candidate.json")
        cls.bundle = r.reviewed_bundle(cls.gold)

    def test_revision_is_lossless_and_keeps_the_violation_guard(self):
        value = r.split_units(self.candidate)
        verify_hash(value, "units_hash")
        self.assertEqual(value["counts"]["fact_units"], 239)
        row = value["questions"]["FT-B3-08"]
        self.assertEqual([a["fact_id"] for a in row["atomic_facts"]][-3:], ["F7", "F8a", "F8b"])
        self.assertEqual(row["required_qualifications"], self.candidate["questions"]["FT-B3-08"]["required_qualifications"])
        self.assertEqual("".join(a["reference_quote"] for a in row["atomic_facts"]), row["approved_reference"])
        for qid, record in value["questions"].items():
            self.assertEqual(record["question_hash"], self.candidate["questions"][qid]["question_hash"])
        approved = Gold(units_path=r.UNITS_V2)
        self.assertEqual(sum(len(x) for x in approved.units.values()), 239)

    def test_external_id_alias_is_exact_and_cannot_change_the_fact(self):
        self.assertEqual(r.unit_alias("FT-B3-08", "FT-B3-08-F08"), "F8")
        with self.assertRaises(ValueError):
            r.unit_alias("FT-B3-08", "FT-B2-03-F08")
        changed = copy.deepcopy(self.tables)
        changed["facts"][0]["proposed_fact"] = "Different legal finding"
        with self.assertRaisesRegex(ValueError, "fact text differs"):
            r.validate_unit_review(self.gold, self.candidate, changed)

    def test_stale_unit_hash_and_duplicate_records_rejected(self):
        changed = copy.deepcopy(self.tables)
        changed["decisions"][0]["candidate_units_hash"] = "different"
        with self.assertRaises(ValueError):
            r.validate_unit_review(self.gold, self.candidate, changed)
        changed = copy.deepcopy(self.tables)
        changed["answer_facts"].append(changed["answer_facts"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            r.validate_calibration(self.gold, self.bundle, changed)

    def test_wrong_sample_question_or_totals_rejected(self):
        for field, value in (("sample_id", "historical-sample"), ("question_id", "dev_kosovo_003"), ("required_fact_count", "99")):
            changed = copy.deepcopy(self.tables)
            changed["answers"][0][field] = value
            with self.assertRaises(ValueError):
                r.validate_calibration(self.gold, self.bundle, changed)

    def test_atomic_recall_and_missing_claim_metrics_have_explicit_denominators(self):
        metrics, labels = r.calibration_reconciliation(self.gold, self.bundle, self.tables)
        self.assertEqual(metrics["fact_label_counts"], {"correct": 36, "missing": 8, "contradicted": 8})
        self.assertEqual([metrics["systems"][s]["correct_facts"] for s in "ABCD"], [2, 10, 11, 13])
        self.assertEqual([metrics["systems"][s]["macro_fact_recall"] for s in "ABCD"], [.08, .6, .7, 1])
        self.assertIsNone(metrics["systems"]["D"]["fact_f1"])
        self.assertTrue(all(v["status"] == "pending" and not v["claim_inventory_complete"] for v in labels.values()))

    def test_context_associations_reproduce_all_fifteen_supplied_judgments(self):
        contexts = r.linked_context_reviews(self.gold, self.bundle, self.tables)
        values = [semantic(self.gold, record, context=contexts["S" + r.binding(self.gold, record)[:16]])
                  for record in self.bundle["records"]]
        applicable = [v for v in values if v["context_review_status"] == "complete"]
        self.assertEqual(len(applicable), 15)
        self.assertEqual(sum(v["context_sufficient"] for v in applicable), 11)

    def test_true_grounded_uncited_claim_and_qualification_are_separate(self):
        _, partial = r.calibration_reconciliation(self.gold, self.bundle, self.tables)
        contexts = r.linked_context_reviews(self.gold, self.bundle, self.tables)
        native = r.native_schema_examples(self.gold, self.bundle, partial, self.tables, contexts)
        self.assertEqual(len(native["answers"]), 7)
        record = next(x for x in self.bundle["records"] if x["question_id"] == "dev_kosovo_005" and x["run"]["system"] == "D")
        sample = "S" + r.binding(self.gold, record)[:16]
        metrics = semantic(self.gold, record, native["answers"][sample], native["contexts"][sample])
        self.assertEqual(metrics["fact_recall"], 1)
        self.assertEqual(metrics["factual_precision"], 1)
        self.assertEqual(metrics["faithfulness"], 1)
        self.assertEqual(metrics["citation_coverage"], .75)
        self.assertEqual(metrics["strict_answer_success"], 0)

    def test_reconciliation_is_reproducible(self):
        metrics, units = r.reconcile(self.inputs, check=True)
        self.assertEqual(units["status"], "author_approved")
        self.assertEqual(metrics["qualification_summary_resolutions"], 3)


if __name__ == "__main__":
    unittest.main()
