"""Admitted Batch 02 labels, prior-state checkpoints and pending Batch 03."""
from __future__ import annotations

from collections import Counter
import unittest
from unittest.mock import patch

import import_oracle_batch02 as importer
from evaluation_core import ROOT, canonical, sha
from exploratory_review import check_protected, load
from oracle_review_history import artifact_at_hash, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE


class OracleBatch02ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = load(importer.CLOSED / "validation.json")
        cls.state_path = artifact_at_hash(importer.STATE.relative_to(ROOT).as_posix(), cls.audit["state_sha256"])
        cls.state = load(cls.state_path)
        cls.manifest = load(ORACLE / "_private/batch_02_manifest.json")

    def test_both_approved_batches_closed_and_last_batch_pending(self):
        self.assertEqual(set(self.state["closed_batches"]), {"batch_01", "batch_02"})
        for phase in ("answer_labels", "context_labels"):
            self.assertEqual(Counter(x["status"] for x in self.state[phase].values()), {"complete": 65, "pending": 31})
        receipt = self.state["closed_batches"]["batch_02"]
        self.assertEqual((receipt["imported_answers"], receipt["imported_contexts"], receipt["material_claims"], receipt["citation_groups"]), (32, 32, 92, 97))
        self.assertTrue(receipt["approval"]["focused_26_1_context_judgment_accepted"])

    def test_all_prior_labels_and_reuse_proofs_remain_identical(self):
        old = load(importer.CLOSED / "before_state/state.json")
        batch = {e["oracle_id"] for e in self.manifest.values()}
        for phase in ("answer_labels", "context_labels"):
            for oid, label in old[phase].items():
                if oid not in batch:
                    self.assertEqual(self.state[phase][oid], label)
        self.assertEqual(self.state["closed_batches"]["batch_01"], old["closed_batches"]["batch_01"])

    def test_every_admitted_label_matches_its_immutable_receipt(self):
        for entry in self.state["closed_batches"]["batch_02"]["entries"]:
            oid = entry["oracle_id"]
            self.assertEqual(sha(canonical(self.state["answer_labels"][oid])), entry["answer_label_sha256"])
            self.assertEqual(sha(canonical(self.state["context_labels"][oid])), entry["context_label_sha256"])
        oid = self.manifest["26.1"]["oracle_id"]
        packet = next(p for p in load(ORACLE / "_private/packets.json") if p["oracle_id"] == oid)
        fact = packet["atomic_facts"][6]["fact_id"]
        self.assertEqual(self.state["context_labels"][oid]["facts"][fact]["label"], "unsupported")

    def test_old_proposal_protections_resolve_only_approved_state_checkpoints(self):
        audit = load(importer.PROPOSALS / "validation.json")
        check_review_snapshot(audit["protected_files_sha256"])
        for name, item in self.audit["superseded_artifacts"].items():
            self.assertEqual(artifact_at_hash(name, item["sha256"]), ROOT / item["snapshot"])
        with self.assertRaisesRegex(ValueError, "without a matching approved checkpoint"):
            artifact_at_hash("derived/benchmark/oracle_review_v1/working_labels_v1/state.json", "0" * 64)
        with self.assertRaises(ValueError):
            artifact_at_hash("derived/evaluation_core.py", "0" * 64)

    def test_import_stage_is_idempotent_and_does_not_write(self):
        before = importer.STATE.read_bytes()
        with patch.object(importer, "STATE", self.state_path):
            staged, receipt, _ = importer.stage()
        self.assertEqual(staged, self.state)
        self.assertEqual(receipt, self.state["closed_batches"]["batch_02"])
        self.assertEqual(importer.STATE.read_bytes(), before)

    def test_reapplying_closed_batch_does_not_rewind_later_review_metadata(self):
        paths = [importer.STATE, ORACLE / "current_status_v1.json", ORACLE / "current_status_v1.md"]
        before = {p: p.read_bytes() for p in paths}
        importer.run(apply=True)
        self.assertEqual({p: p.read_bytes() for p in paths}, before)

    def test_raw_results_and_closure_snapshots_are_unchanged(self):
        check_protected(self.audit["protected_files_sha256"])
        for name, digest in self.audit["closure_files_sha256"].items():
            self.assertEqual(sha((importer.CLOSED / name).read_bytes()), digest)
        intake = load(importer.INTAKE / "intake.json")
        self.assertEqual((intake["contexts"], intake["answers"], intake["imported_labels"]), (31, 31, 0))
        for name, digest in intake["input_files_sha256"].items():
            self.assertEqual(sha((importer.INTAKE / "inputs" / name).read_bytes()), digest)
        self.assertFalse(self.audit["oracle_aggregate_published"])
        self.assertEqual(self.audit["new_generations"], 0)


if __name__ == "__main__":
    unittest.main()
