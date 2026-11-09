"""Post-import validation for the approved, separate 120-question report."""
from __future__ import annotations

from collections import Counter
from statistics import mean
import unittest

from evaluation_core import BENCH,canonical,load,sha
from exploratory_review import HANDOFF,check_protected,native,readiness,working
from review_exploratory_outputs import OUT,build_proposals
from summarize_benchmark_120 import require_complete,validate_receipts


class SupplementaryResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output=BENCH/"supplementary_120_results_v1"
        cls.rows=load(cls.output/"per_response.json")
        cls.metrics=load(cls.output/"metrics.json")
        cls.proposal=load(OUT/"validation.json")

    def test_approval_binds_every_import_to_the_exact_proposed_worksheet(self):
        approval=load(HANDOFF/"author_approval.json")
        self.assertEqual(approval["status"],"approved")
        self.assertEqual(approval["proposal_validation_sha256"],sha((OUT/"validation.json").read_bytes()))
        self.assertEqual(approval["focused_judgments_sha256"],sha((OUT/"approval_points.md").read_bytes()))
        for split in ("pilot","development"):
            for phase,name in (("contexts","01_contexts_proposed.md"),("answers","02_answers_proposed.md"),("relevance","03_relevance_proposed.md")):
                key=f"{split}/{name}"
                receipt=load(HANDOFF/"_private"/f"{split}_{phase}_import_receipt.json")
                self.assertEqual(receipt["worksheet_sha256"],approval["approved_worksheets_sha256"][key])
                self.assertEqual(receipt["worksheet_sha256"],sha((OUT/key).read_bytes()))
                self.assertEqual(receipt["origin"],"author_adjudicated")
        validate_receipts()

    def test_all_480_main_responses_are_scored_without_duplicates(self):
        self.assertEqual(len(self.rows),480)
        self.assertEqual(len({(r["question_id"],r["system"]) for r in self.rows}),480)
        self.assertEqual(Counter(r["system"] for r in self.rows),{s:120 for s in "ABCD"})
        self.assertEqual(Counter(r["split"] for r in self.rows),{"pilot":80,"development":80,"final_test":320})
        self.assertTrue(all(r["answer_review_status"]=="complete" for r in self.rows))
        self.assertEqual(Counter(r["context_review_status"] for r in self.rows),{"complete":288,"not_applicable":192})
        require_complete(readiness())

    def test_all_final_test_rows_and_primary_inference_are_unchanged(self):
        original=load(BENCH/"final_test_results_v1/per_response.json")
        self.assertEqual([r for r in self.rows if r["split"]=="final_test"],original)
        self.assertEqual(self.metrics["primary"],load(BENCH/"final_test_results_v1/metrics.json")["primary"])
        check_protected(self.proposal["input_files_sha256"])

    def test_macro_and_micro_denominators_remain_separate(self):
        for system in "ABCD":
            positive=[r for r in self.rows if r["system"]==system and r["answerable"]]
            negative=[r for r in self.rows if r["system"]==system and not r["answerable"]]
            group=self.metrics["combined_descriptive"][f"combined_descriptive/{system}/answerable"]
            neg=self.metrics["combined_descriptive"][f"combined_descriptive/{system}/negative"]
            self.assertEqual((len(positive),len(negative)),(96,24))
            self.assertAlmostEqual(group["fact_f1"]["macro"],mean(r["fact_f1"] for r in positive))
            self.assertEqual(group["fact_f1"]["n_scored"],96)
            self.assertEqual(neg["correct_abstention"]["n_scored"],24)
            counts=group["micro_answer"]["counts"]
            self.assertEqual(counts["required_facts"],317)
            self.assertEqual(counts["claims"],sum(r["counts"]["claims"] for r in positive))
            self.assertEqual(counts["correct_facts"],sum(r["counts"]["correct_facts"] for r in positive))

    def test_imported_labels_are_separate_from_original_pending_templates(self):
        for split in ("pilot","development"):
            self.assertTrue(all(v["status"]=="pending" for v in load(native(split)/"answer_labels.json").values()))
            self.assertTrue(all(v["status"]=="complete" for v in load(working(split)/"answer_labels.json").values()))
        for key,digest in self.metrics["input_labels_sha256"].items():
            split,name=key.split("/")
            folder=native(split) if split=="final_test" else working(split)
            self.assertEqual(sha((folder/name).read_bytes()),digest)

    def test_approved_proposals_cannot_be_regenerated(self):
        with self.assertRaisesRegex(ValueError,"Approved proposals are sealed"):
            build_proposals()


if __name__=="__main__":
    unittest.main()
