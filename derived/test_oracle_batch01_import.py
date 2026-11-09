"""Approved oracle import boundaries, reuse integrity and next-batch isolation."""
from __future__ import annotations

import copy
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import import_oracle_batch01 as importer
from diagnostic_review import main_inputs
from evaluation_core import ROOT, sha
from exploratory_review import check_protected, load
from oracle_review_history import artifact_at_hash
from prepare_oracle_review import OUT as ORACLE, core_verdict
from reconcile_oracle_batch01 import LOCKED, OUT as PROPOSALS


class OracleImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = load(importer.CLOSED / "validation.json")
        cls.state_path = artifact_at_hash(importer.STATE.relative_to(ROOT).as_posix(), cls.audit["state_sha256"])
        cls.state = load(cls.state_path)
        cls.native = importer.native_labels()
        cls.manifest = load(ORACLE / "_private/batch_01_manifest.json")
        cls.review = load(PROPOSALS / "reconciliation.json")

    def test_both_phases_closed_only_for_approved_batch_and_full_reuse(self):
        self.assertEqual(set(self.state["closed_batches"]), {"batch_01"})
        for phase in ("answer_labels", "context_labels"):
            self.assertEqual(Counter(x["status"] for x in self.state[phase].values()), {"complete": 33, "pending": 63})
        closed = self.state["closed_batches"]["batch_01"]
        self.assertEqual((closed["imported_answers"], closed["imported_contexts"], closed["material_claims"], closed["citation_groups"]), (32, 32, 83, 108))
        self.assertEqual(closed["approval"]["basis"], "explicit_user_instruction")
        self.assertFalse(closed["approval"]["independent_annotation_pass"])

    def test_all_other_original_pending_and_fully_reused_labels_preserved(self):
        admitted = {e["oracle_id"] for e in self.manifest.values()}
        for phase in self.native:
            for oid in set(self.native[phase]) - admitted:
                self.assertEqual(self.state[phase][oid], self.native[phase][oid])

    def test_four_reused_source_fields_and_proofs_preserved_exactly(self):
        for alias in LOCKED:
            oid = self.manifest[alias]["oracle_id"]
            old, new = self.native["answer_labels"][oid], self.state["answer_labels"][oid]
            self.assertEqual(core_verdict(old), core_verdict(new))
            for key in ("facts", "qualifications", "answer_behavior", "negative_scope", "claim_inventory_complete", "reuse_provenance"):
                self.assertEqual(old[key], new[key])
            for a, b in zip(old["claims"], new["claims"], strict=True):
                for key in ("claim_id", "answer_quote", "text", "correctness", "source_spans", "reason"):
                    self.assertEqual(a[key], b[key])
                self.assertNotEqual(b["grounding"], "pending")

    def test_incompatible_reuse_verdict_is_rejected(self):
        gold, *_ = main_inputs()
        packet = next(p for p in load(ORACLE / "_private/packets.json") if p["question_id"] == "pilot_comparative_001")
        old = copy.deepcopy(self.native["answer_labels"][packet["oracle_id"]])
        next(iter(old["facts"].values()))["label"] = "missing"
        with self.assertRaisesRegex(ValueError, "Reused source verdict diverged"):
            importer.annotations(gold, packet, self.review["proposed_contexts"]["01.1"], self.review["proposed_answers"]["01.1"], old, {})

    def test_raw_citations_are_not_rewritten_or_credited_during_import(self):
        oid = self.manifest["21.1"]["oracle_id"]
        answer = self.state["answer_labels"][oid]
        groups = [g for c in answer["claims"] for g in c["citation_groups"]]
        self.assertTrue(all(g["labels"][0].startswith("oracle:") and g["support"] == "unsupported" for g in groups))
        self.assertTrue(all(c["grounding"] == "supported" and c["correctness"] == "correct" for c in answer["claims"]))

    def test_repeat_staging_is_idempotent(self):
        # Exercise the historical Batch 01 checkpoint after later authorized
        # imports; current state is allowed to advance, never the checkpoint.
        before = importer.STATE.read_bytes()
        with patch.object(importer, "STATE", self.state_path):
            staged, receipt, _ = importer.stage()
        self.assertEqual(staged, self.state)
        self.assertEqual(receipt, self.state["closed_batches"]["batch_01"])
        self.assertEqual(importer.STATE.read_bytes(), before)

    def test_atomic_commit_rejects_concurrent_change_without_replacing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_bytes(b"changed concurrently")
            with patch.object(importer, "STATE", path):
                with self.assertRaisesRegex(ValueError, "changed concurrently"):
                    importer.atomic_state({"must_not_be_written": True}, b"expected old state")
            self.assertEqual(path.read_bytes(), b"changed concurrently")
            self.assertEqual(list(Path(directory).glob("*.tmp")), [])

    def test_batch02_is_received_not_approved_and_invalid_vocabulary_is_visible(self):
        intake = load(importer.INTAKE / "intake.json")
        self.assertEqual(intake["status"], "received_pending_reconciliation")
        self.assertEqual((intake["contexts"], intake["answers"], intake["imported_labels"]), (32, 32, 0))
        self.assertEqual(intake["author_approval_applies_to"], "batch_01_only")
        self.assertEqual(Counter(i["label"] for i in intake["schema_issues"]), {"partial": 21, "incorrect": 1})
        for name, digest in intake["input_files_sha256"].items():
            self.assertEqual(sha((importer.INTAKE / "inputs" / name).read_bytes()), digest)

    def test_closed_results_and_original_oracle_preparation_unchanged(self):
        check_protected(self.audit["protected_files_sha256"])
        for name, digest in self.audit["closure_files_sha256"].items():
            self.assertEqual(sha((importer.CLOSED / name).read_bytes()), digest)
        self.assertEqual(sha(self.state_path.read_bytes()), self.audit["state_sha256"])
        self.assertEqual(self.audit["new_generations"], 0)
        self.assertFalse(self.audit["oracle_aggregate_published"])
        self.assertFalse((ORACLE / "metrics.json").exists())


if __name__ == "__main__":
    unittest.main()
