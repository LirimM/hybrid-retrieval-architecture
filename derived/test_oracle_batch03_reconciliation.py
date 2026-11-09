"""Final proposal validity and separation from the two admitted oracle batches."""
from __future__ import annotations

import copy
from collections import Counter
import unittest

from diagnostic_review import main_inputs
from evaluation_core import sha
from exploratory_review import load
from oracle_review_history import artifact_at_hash, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE, parse_worksheet
from reconcile_oracle_batch03 import OUT
from reconcile_oracle_batch02 import validate


class OracleBatch03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold, *_ = main_inputs()
        cls.audit = load(OUT / "validation.json")
        cls.review = load(OUT / "reconciliation.json")
        cls.manifest = load(ORACLE / "_private/batch_03_manifest.json")
        stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
        cls.packets = {a: stored[e["oracle_id"]] for a, e in cls.manifest.items()}

    def check_rows(self, answers=None, contexts=None):
        return validate(self.gold, self.manifest, self.packets, contexts or self.review["proposed_contexts"], answers or self.review["proposed_answers"])

    def test_all_thirty_one_cases_round_trip_with_no_partial_vocabulary(self):
        self.assertEqual(len(self.manifest), 31)
        self.assertNotIn("FT-B3-14", {p["question_id"] for p in self.packets.values()})
        self.assertEqual(self.check_rows(), self.audit["proposed_counts"])
        for phase, name, key in (("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"), ("answers", "02_answer_worksheet_proposed.md", "proposed_answers")):
            self.assertEqual(parse_worksheet((OUT / name).read_text(encoding="utf-8"), phase), self.review[key])
        self.assertEqual(Counter(x["after"] for x in self.review["partial_resolutions"]), {"correct": 2, "missing": 8, "contradicted": 2})
        self.assertEqual(Counter(x["after"] for x in self.review["grounding_partial_resolutions"]), {"supported": 5, "unsupported": 6})

    def test_translation_equivalence_does_not_excuse_an_invented_institution(self):
        a = self.review["proposed_answers"]
        self.assertEqual(a["03.1"]["summary"]["F3"][0], "correct")
        self.assertEqual(a["03.1"]["claims"][2][3:4], ["correct"])
        self.assertEqual(a["01.1"]["summary"]["F1"][0], "contradicted")
        self.assertEqual(a["01.1"]["claims"][0][3], "incorrect")

    def test_omission_is_separate_from_truth_and_a_general_rule_from_occurrence(self):
        a = self.review["proposed_answers"]
        self.assertEqual(a["04.1"]["summary"]["F1"][0], "missing")
        self.assertEqual(a["04.1"]["claims"][0][3], "correct")
        self.assertEqual(a["10.1"]["summary"]["F5"][0], "missing")
        self.assertEqual(a["10.1"]["claims"][5][3], "correct")
        self.assertEqual(a["07.1"]["summary"]["Q1"][0], "satisfied")
        self.assertEqual(a["07.1"]["claims"][3][3:6:2], ["not_established", "unsupported"])
        self.assertTrue(all(a["07.1"]["claims"][i][3] == "correct" for i in (4, 5, 6)))

    def test_contradictory_required_fact_and_scoped_guards_are_distinct(self):
        a = self.review["proposed_answers"]
        self.assertEqual(a["31.1"]["summary"]["F1"][0], "contradicted")
        self.assertEqual(a["11.1"]["summary"]["F1"][0], "contradicted")
        self.assertEqual(a["11.1"]["summary"]["Q1"][0], "satisfied")
        self.assertEqual(a["11.1"]["claims"][1][3], "incorrect")

    def test_context_gap_and_danish_scope_are_not_filled_from_question_premises(self):
        c, a = self.review["proposed_contexts"], self.review["proposed_answers"]
        self.assertEqual(c["26.1"]["summary"]["F3"][0], "unsupported")
        self.assertEqual(a["26.1"]["summary"]["F3"][0], "missing")
        self.assertEqual(a["29.1"]["summary"]["F2"][0], "missing")
        self.assertEqual(a["29.1"]["summary"]["F6"][0], "missing")
        self.assertEqual(c["29.1"]["summary"]["Q1"][:2], ["supported", "E1"])

    def test_extra_pinpoint_error_does_not_discard_correct_publicity_rule(self):
        claims = {c[0]: c for c in self.review["proposed_answers"]["30.1"]["claims"]}
        self.assertEqual((claims["C1"][3], claims["C1"][5]), ("correct", "supported"))
        self.assertEqual((claims["C4"][3], claims["C4"][5]), ("incorrect", "unsupported"))
        self.assertIn("laymen", claims["C4"][1])
        changed = copy.deepcopy(self.review["proposed_answers"])
        changed["30.1"]["claims"][-1][1] = "A fabricated claim never generated."
        with self.assertRaisesRegex(ValueError, "nonliteral"):
            self.check_rows(answers=changed)

    def test_every_citation_targets_one_existing_claim_and_only_actual_emitted_ids(self):
        for alias, row in self.review["proposed_answers"].items():
            self.assertTrue(all("," not in c[0] for c in row["citations"]))
            emitted = set(self.packets[alias]["emitted_citations"])
            self.assertEqual({x.strip() for c in row["citations"] for x in c[1].split(",")}, emitted)
        changed = copy.deepcopy(self.review["proposed_answers"])
        row = changed["12.1"]["citations"][0]
        self.assertEqual(row[1], "KI129-22")
        row[2] = "supported"
        with self.assertRaisesRegex(ValueError, "Invalid citation"):
            self.check_rows(answers=changed)

    def test_prior_batches_main_results_inputs_and_pending_state_are_unchanged(self):
        check_review_snapshot(self.audit["protected_files_sha256"])
        for name, digest in self.audit["input_files_sha256"].items():
            self.assertEqual(sha((OUT / "inputs" / name).read_bytes()), digest)
        for name, digest in self.audit["output_files_sha256"].items():
            self.assertEqual(sha((OUT / name).read_bytes()), digest)
        name = "derived/benchmark/oracle_review_v1/working_labels_v1/state.json"
        state = load(artifact_at_hash(name, self.audit["protected_files_sha256"][name]))
        self.assertEqual(set(state["closed_batches"]), {"batch_01", "batch_02"})
        self.assertEqual(Counter(v["status"] for v in state["answer_labels"].values()), {"complete": 65, "pending": 31})
        self.assertEqual((self.audit["official_imports"], self.audit["new_generations"], self.audit["published_semantic_scores"]), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
