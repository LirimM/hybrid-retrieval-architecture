"""Mutation checks for the author gate and immutable final-test gold freeze."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import freeze_final_test_gold as freeze


class FinalGoldFreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = freeze.read_json(freeze.INPUT / freeze.SOURCE_FILES[0])
        cls.decisions = freeze.read_csv(freeze.text_bytes(freeze.INPUT / freeze.SOURCE_FILES[2]))
        cls.focus = freeze.read_csv(freeze.text_bytes(freeze.INPUT / freeze.SOURCE_FILES[3]))
        cls.register = freeze.read_json(freeze.BENCH / "final_test_candidate_register.json")
        cls.checked = freeze.read_json(freeze.PREPARED / "final_test_all80_repository_checked.json")

    def test_pending_altered_or_duplicate_decisions_are_rejected(self):
        for mutation in ("pending", "question", "qualification", "duplicate", "reference_hash"):
            with self.subTest(mutation=mutation):
                manifest, decisions, focus = copy.deepcopy((self.manifest, self.decisions, self.focus))
                if mutation == "pending":
                    decisions[0]["final_author_decision"] = "pending"
                elif mutation == "question":
                    focus[0]["question"] += " Changed."
                elif mutation == "qualification":
                    decisions[0]["mandatory_qualifications_and_error_guards"] = ""
                elif mutation == "duplicate":
                    decisions[-1] = decisions[0]
                else:
                    manifest["source_reconciliation_file_sha256"] = "0" * 64
                with self.assertRaises(ValueError):
                    freeze.validate_decisions(manifest, decisions, focus, self.register, self.checked)

    def test_changed_source_bytes_are_rejected(self):
        source = freeze.read_json(freeze.ROOT / "derived/artifacts/candidate/source_manifest.json")[0]
        target = freeze.ROOT / source["path"]
        original = Path.read_bytes

        def read_bytes(path):
            value = original(path)
            return value + b"changed" if path == target else value

        with patch.object(Path, "read_bytes", read_bytes):
            with self.assertRaisesRegex(ValueError, "Frozen source or adjusted text changed"):
                freeze.prepare()

    def test_conflicting_freeze_blocks_all_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            existing, missing = Path(directory) / "existing.json", Path(directory) / "new.json"
            existing.write_bytes(b"original\n")
            with self.assertRaisesRegex(ValueError, "Refusing to replace"):
                freeze.write_immutable({missing: b"new\n", existing: b"different\n"}, check=False)
            self.assertFalse(missing.exists())
            self.assertEqual(existing.read_bytes(), b"original\n")

    def test_saved_freeze_reproduces_with_current_sources(self):
        outputs, summary = freeze.prepare()
        freeze.write_immutable(outputs, check=True)
        self.assertEqual(summary["questions"], 80)
        self.assertEqual(summary["complete_evidence_sets"], 76)


if __name__ == "__main__":
    unittest.main()
