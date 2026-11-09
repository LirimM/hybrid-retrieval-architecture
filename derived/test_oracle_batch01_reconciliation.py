"""Integrity gates for proposals, immutable oracle witnesses and approved reuse."""
from __future__ import annotations

import copy
from pathlib import Path
import unittest

from diagnostic_review import main_inputs
from evaluation_core import ROOT, sha
from exploratory_review import check_protected, load
from prepare_oracle_review import OUT as ORACLE, parse_worksheet
from reconcile_oracle_batch01 import LOCKED, OUT, repair_context, source_signature, validate


class OracleReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold, *_ = main_inputs()
        cls.review = load(OUT / "reconciliation.json")
        cls.audit = load(OUT / "validation.json")
        cls.manifest = load(ORACLE / "_private/batch_01_manifest.json")
        stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
        cls.packets = {a: stored[e["oracle_id"]] for a, e in cls.manifest.items()}
        cls.original = parse_worksheet((ORACLE / "batch_01/02_answer_worksheet.md").read_text(encoding="utf-8"), "answers")

    def check_rows(self, contexts=None, answers=None):
        return validate(self.gold, self.manifest, self.packets,
                        contexts or self.review["proposed_contexts"],
                        answers or self.review["proposed_answers"], self.original)

    def test_format_repair_is_label_preserving_and_idempotent(self):
        text = (OUT / "inputs/oracle_batch_01_01_context_worksheet_completed.md").read_text(encoding="utf-8-sig")
        repaired, count = repair_context(text)
        self.assertEqual(count, 31)
        self.assertEqual(parse_worksheet(repaired, "contexts"), self.review["baseline_contexts"])
        self.assertEqual(repair_context(repaired), (repaired, 0))

    def test_proposed_markdown_round_trips_and_validates_all_actual_witnesses(self):
        for phase, filename, key in (
            ("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"),
            ("answers", "02_answer_worksheet_proposed.md", "proposed_answers"),
        ):
            self.assertEqual(parse_worksheet((OUT / filename).read_text(encoding="utf-8"), phase), self.review[key])
        self.assertEqual(self.check_rows(), self.audit["proposed_counts"])

    def test_reused_source_verdicts_are_fixed_but_context_is_new(self):
        for alias in LOCKED:
            self.assertEqual(source_signature(self.review["proposed_answers"][alias]), source_signature(self.original[alias]))
        changed = copy.deepcopy(self.review["proposed_answers"])
        changed["01.1"]["summary"]["F1"][0] = "missing"
        with self.assertRaisesRegex(ValueError, "reused source judgment"):
            self.check_rows(answers=changed)

    def test_raw_ids_cannot_gain_validity_by_matching_known_source_offsets(self):
        changed = copy.deepcopy(self.review["proposed_answers"])
        row = changed["21.1"]["citations"][0]
        self.assertTrue(row[1].startswith("oracle:"))
        self.assertEqual(row[2], "unsupported")
        row[2] = "supported"
        with self.assertRaisesRegex(ValueError, "Invalid citation"):
            self.check_rows(answers=changed)

    def test_nonliteral_claim_and_unemitted_citation_are_rejected(self):
        changed = copy.deepcopy(self.review["proposed_answers"])
        changed["03.1"]["claims"][0][1] = "invented quotation not in this answer"
        with self.assertRaisesRegex(ValueError, "Nonliteral"):
            self.check_rows(answers=changed)
        changed = copy.deepcopy(self.review["proposed_answers"])
        changed["03.1"]["citations"][0][1] = "E999"
        with self.assertRaisesRegex(ValueError, "not an emitted ID"):
            self.check_rows(answers=changed)

    def test_source_correctness_grounding_and_citation_remain_separate(self):
        a = self.review["proposed_answers"]
        self.assertEqual(a["21.1"]["claims"][0][3], "correct")
        self.assertEqual(a["21.1"]["claims"][0][5], "supported")
        self.assertEqual(a["21.1"]["citations"][0][2], "unsupported")
        self.assertEqual(a["24.1"]["claims"][2][3], "not_established")
        self.assertEqual(a["24.1"]["claims"][2][5], "supported")

    def test_original_packets_results_uploads_and_pending_labels_unchanged(self):
        check_protected(self.audit["protected_files_sha256"])
        for name, digest in self.audit["input_files_sha256"].items():
            self.assertEqual(sha((OUT / "inputs" / name).read_bytes()), digest)
        for name, digest in self.audit["output_files_sha256"].items():
            self.assertEqual(sha((OUT / name).read_bytes()), digest)
        self.assertEqual(self.audit["official_imports"], 0)
        self.assertEqual(self.audit["new_generations"], 0)
        self.assertEqual(self.audit["published_semantic_scores"], 0)
        self.assertEqual(self.review["status"], "pending_author_approval")


if __name__ == "__main__":
    unittest.main()
