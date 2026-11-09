"""Reconciliation boundaries: prose completeness, actual witnesses and no import."""
from __future__ import annotations

import copy
from collections import Counter
import re
import unittest

from diagnostic_review import main_inputs
from evaluation_core import ROOT, sha
from exploratory_review import check_protected, load
from oracle_review_history import artifact_at_hash, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE, parse_worksheet
from reconcile_oracle_batch02 import OUT, INTAKE, normalize_context, references, validate


class OracleBatch02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold, *_ = main_inputs()
        cls.review = load(OUT / "reconciliation.json")
        cls.audit = load(OUT / "validation.json")
        cls.manifest = load(ORACLE / "_private/batch_02_manifest.json")
        stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
        cls.packets = {a: stored[e["oracle_id"]] for a, e in cls.manifest.items()}

    def check_rows(self, contexts=None, answers=None):
        return validate(self.gold, self.manifest, self.packets,
                        contexts or self.review["proposed_contexts"], answers or self.review["proposed_answers"])

    def test_all_partial_resolutions_are_explicit_and_rubric_compatible(self):
        resolutions = self.review["partial_resolutions"]
        self.assertEqual(len(resolutions), 20)
        self.assertEqual(Counter(x["after"] for x in resolutions), {"correct": 8, "missing": 11, "contradicted": 1})
        self.assertTrue(all(x["reason"] and x["reason"] != "partial maps to missing" for x in resolutions))
        answers = copy.deepcopy(self.review["proposed_answers"])
        answers["02.1"]["summary"]["F2"][0] = "partial"
        with self.assertRaisesRegex(ValueError, "Unresolved answer fact"):
            self.check_rows(answers=answers)

    def test_partial_grounding_is_resolved_at_material_claim_boundary(self):
        claims = {r[0]: r for r in self.review["proposed_answers"]["01.1"]["claims"]}
        self.assertEqual((claims["C1"][3], claims["C1"][5]), ("correct", "supported"))
        self.assertEqual((claims["C3"][3], claims["C3"][5]), ("not_established", "unsupported"))
        self.assertIn("where she upheld", claims["C3"][1])
        self.assertNotIn("where she upheld", claims["C1"][1])
        answers = copy.deepcopy(self.review["proposed_answers"])
        answers["01.1"]["claims"][0][5] = "partial"
        with self.assertRaisesRegex(ValueError, "Unresolved grounding"):
            self.check_rows(answers=answers)

    def test_omitted_second_paragraphs_are_restored_without_erasing_errors(self):
        a = self.review["proposed_answers"]
        self.assertEqual(len(a["26.1"]["claims"]), 7)
        self.assertTrue(all(a["26.1"]["summary"][f"F{i}"][0] == "correct" for i in range(3, 7)))
        self.assertEqual(len(a["31.1"]["claims"]), 6)
        self.assertTrue(all(a["31.1"]["summary"][f"F{i}"][0] == "correct" for i in range(3, 6)))
        czech_error = next(r for r in a["31.1"]["claims"] if r[0] == "C3")
        self.assertEqual((czech_error[3], czech_error[5]), ("incorrect", "unsupported"))
        self.assertIn("36(2)", czech_error[1])
        self.assertEqual(a["26.1"]["summary"]["F7"][0], "missing")

    def test_context_role_and_coverage_judgments_are_not_gold_repairs(self):
        contexts = self.review["proposed_contexts"]
        self.assertEqual(contexts["26.1"]["summary"]["F7"][0], "unsupported")
        self.assertEqual(contexts["25.1"]["summary"]["Q1"][:2], ["supported", "E1,E2"])
        self.assertEqual(contexts["32.1"]["summary"]["Q1"][:2], ["supported", "E2"])
        changed = copy.deepcopy(contexts)
        changed["04.1"]["summary"]["F1"][1] = "E999"
        with self.assertRaisesRegex(ValueError, "Invalid context"):
            self.check_rows(contexts=changed)

    def test_citation_ids_stay_emitted_and_invalid_ids_cannot_gain_support(self):
        for alias, answer in self.review["proposed_answers"].items():
            actual = set(self.packets[alias]["emitted_citations"])
            given = {r["label"] for r in self.packets[alias]["supplied_evidence"]}
            used = {s.strip() for row in answer["citations"] for s in row[1].split(",")}
            self.assertEqual(used, actual)
            for row in answer["citations"]:
                if row[2] == "supported":
                    self.assertTrue(set(row[1].replace(" ", "").split(",")) <= given)
        changed = copy.deepcopy(self.review["proposed_answers"])
        row = changed["23.1"]["citations"][0]
        self.assertEqual(row[1], "KI161-25")
        row[2] = "supported"
        with self.assertRaisesRegex(ValueError, "Invalid citation"):
            self.check_rows(answers=changed)

    def test_joint_groups_and_full_reference_numbering_are_preserved(self):
        a = self.review["proposed_answers"]
        groups = a["28.1"]["citations"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0][:3], ["C1", "E1,E2", "supported"])
        p = self.packets["01.1"]
        self.assertGreater(len(references(p)), len(p["source_reference_sets"][0]["spans"]))
        for span in references(p).values():
            self.gold.span(span)

    def test_material_claim_quotes_and_rendered_worksheets_match_saved_prose(self):
        self.assertEqual(self.check_rows(), self.audit["proposed_counts"])
        for phase, filename, key in (("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"),
                                     ("answers", "02_answer_worksheet_proposed.md", "proposed_answers")):
            self.assertEqual(parse_worksheet((OUT / filename).read_text(encoding="utf-8"), phase), self.review[key])
        changed = copy.deepcopy(self.review["proposed_answers"])
        changed["26.1"]["claims"][-1][1] = "The award was paid after the judgment."
        with self.assertRaisesRegex(ValueError, "nonliteral"):
            self.check_rows(answers=changed)

    def test_reference_separator_repairs_add_no_witnesses_or_labels(self):
        original = parse_worksheet((INTAKE / "inputs/oracle_batch_02_01_context_worksheet_completed.md").read_text(encoding="utf-8-sig"), "contexts")
        normalized, repairs = normalize_context(original)
        self.assertEqual(normalized, self.review["baseline_contexts"])
        self.assertEqual(len(repairs), 17)
        for alias, row in original.items():
            for unit, value in row["summary"].items():
                repaired = normalized[alias]["summary"][unit]
                self.assertEqual(value[0], repaired[0])
                self.assertEqual(re.findall(r"E\d+", value[1]), re.findall(r"E\d+", repaired[1]))

    def test_batch01_and_all_closed_results_are_unchanged_and_no_import_occurred(self):
        check_review_snapshot(self.audit["protected_files_sha256"])
        for name, digest in self.audit["input_files_sha256"].items():
            self.assertEqual(sha((OUT / "inputs" / name).read_bytes()), digest)
        for name, digest in self.audit["output_files_sha256"].items():
            self.assertEqual(sha((OUT / name).read_bytes()), digest)
        name = "derived/benchmark/oracle_review_v1/working_labels_v1/state.json"
        state = load(artifact_at_hash(name, self.audit["protected_files_sha256"][name]))
        self.assertEqual(set(state["closed_batches"]), {"batch_01"})
        self.assertEqual(Counter(v["status"] for v in state["answer_labels"].values()), {"complete": 33, "pending": 63})
        self.assertEqual((self.audit["official_imports"], self.audit["new_generations"], self.audit["published_semantic_scores"]), (0, 0, 0))
        self.assertEqual(self.review["status"], "pending_author_approval")


if __name__ == "__main__":
    unittest.main()
