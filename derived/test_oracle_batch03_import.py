"""Final authorized closure, exact receipts and earlier judgment preservation."""
from collections import Counter
import unittest

import import_oracle_batch03 as importer
from evaluation_core import canonical, sha
from exploratory_review import check_protected, load
from oracle_review_history import check_review_snapshot
from prepare_oracle_review import OUT as ORACLE


class OracleBatch03ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = load(importer.STATE)
        cls.audit = load(importer.CLOSED / "validation.json")

    def test_all_96_pairs_closed_with_explicit_focused_approval(self):
        self.assertEqual(set(self.state["closed_batches"]), {"batch_01", "batch_02", "batch_03"})
        for phase in ("answer_labels", "context_labels"):
            self.assertEqual(Counter(x["status"] for x in self.state[phase].values()), {"complete": 96})
        receipt = self.state["closed_batches"]["batch_03"]
        self.assertEqual((receipt["imported_answers"], receipt["imported_contexts"], receipt["material_claims"], receipt["citation_groups"]), (31, 31, 91, 91))
        self.assertEqual(receipt["approval"]["basis"], "explicit_user_instruction")
        self.assertTrue(receipt["approval"]["focused_judgments_accepted"])
        self.assertFalse(receipt["approval"]["independent_annotation_pass"])
        self.assertEqual(receipt, load(importer.CLOSED / "closure.json"))

    def test_prior_65_pairs_and_source_reuse_proofs_are_identical(self):
        before = load(importer.CLOSED / "before_state/state.json")
        admitted = {e["oracle_id"] for e in self.state["closed_batches"]["batch_03"]["entries"]}
        self.assertEqual(len(admitted), 31)
        for phase in ("answer_labels", "context_labels"):
            others = set(before[phase]) - admitted
            self.assertEqual(len(others), 65)
            for oid in others:
                self.assertEqual(canonical(before[phase][oid]), canonical(self.state[phase][oid]))
        for batch in ("batch_01", "batch_02"):
            self.assertEqual(before["closed_batches"][batch], self.state["closed_batches"][batch])

    def test_every_new_label_is_pinned_by_receipt(self):
        for entry in self.state["closed_batches"]["batch_03"]["entries"]:
            for phase, field in (("answer_labels", "answer_label_sha256"), ("context_labels", "context_label_sha256")):
                self.assertEqual(sha(canonical(self.state[phase][entry["oracle_id"]])), entry[field])
        self.assertEqual(sha(importer.STATE.read_bytes()), self.audit["state_sha256"])

    def test_reuploaded_inputs_match_reconciled_originals(self):
        comparison = load(importer.CLOSED / "attachment_comparison.json")
        self.assertEqual(len(comparison), 5)
        for name, item in comparison.items():
            original = ORACLE / "received_batch_03_v1/inputs" / item["identical_to_reconciled_input"]
            copy = importer.CLOSED / "approval_attachments" / name
            self.assertEqual(copy.read_bytes(), original.read_bytes())
            self.assertEqual(sha(copy.read_bytes()), item["sha256"])

    def test_import_is_idempotent_and_keeps_published_status(self):
        paths = [importer.STATE, ORACLE / "current_status_v1.json", ORACLE / "current_status_v1.md"]
        before = {p: p.read_bytes() for p in paths}
        staged, receipt, _ = importer.stage()
        self.assertEqual(staged, self.state)
        self.assertEqual(receipt, self.state["closed_batches"]["batch_03"])
        importer.run(apply=True)
        self.assertEqual(before, {p: p.read_bytes() for p in paths})
        self.assertTrue(load(paths[1])["oracle_aggregate_published"])

    def test_main_results_proposals_and_historical_checkpoints_are_unchanged(self):
        check_protected(self.audit["protected_files_sha256"])
        check_review_snapshot(load(importer.PROPOSALS / "validation.json")["protected_files_sha256"])
        for name, digest in self.audit["closure_files_sha256"].items():
            self.assertEqual(sha((importer.CLOSED / name).read_bytes()), digest)
        self.assertEqual(self.audit["remaining_oracle_pairs"], 0)
        self.assertEqual(self.audit["new_generations"], 0)


if __name__ == "__main__":
    unittest.main()
