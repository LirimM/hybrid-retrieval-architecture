"""Integrity checks for pending-label refusal, response binding and publication gates."""
from __future__ import annotations

import subprocess
import sys
import unittest

from evaluation_core import binding, semantic
from exploratory_review import HANDOFF, ROOT, batch_dir, inputs, load, readiness, subset
from import_exploratory_review import context_annotation, stage, worksheet
from summarize_benchmark_120 import require_complete


class ExploratoryReviewIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold,cls.bundle=inputs()
        cls.manifest=load(HANDOFF/"_private/pilot_manifest.json")
        cls.context=(batch_dir("pilot")/"01_contexts/worksheet.md").read_text(encoding="utf-8")

    def test_context_aliases_bind_all_48_saved_samples(self):
        rows=worksheet(self.context,"contexts")
        self.assertEqual(set(rows),set(self.manifest["contexts"]))
        self.assertEqual(len(rows),48)
        for alias,entry in self.manifest["contexts"].items():
            self.assertEqual(rows[alias]["question_id"],entry["question_id"])

    def test_pending_contexts_cannot_be_imported(self):
        with self.assertRaises(ValueError):
            stage(self.gold,self.bundle,"pilot","contexts",self.context)

    def test_pending_answers_cannot_be_imported(self):
        text=(batch_dir("pilot")/"02_answers/worksheet.md").read_text(encoding="utf-8")
        self.assertEqual(len(worksheet(text,"answers")),80)
        with self.assertRaises(ValueError):
            stage(self.gold,self.bundle,"pilot","answers",text)

    def test_pending_relevance_is_not_grade_zero(self):
        text=(batch_dir("pilot")/"03_relevance/worksheet.md").read_text(encoding="utf-8")
        self.assertEqual(len(worksheet(text,"relevance")),299)
        with self.assertRaises(ValueError):
            stage(self.gold,self.bundle,"pilot","relevance",text)

    def test_short_fact_aliases_preserve_approved_native_ids(self):
        alias,entry=next(iter(self.manifest["contexts"].items()))
        rows=worksheet(self.context,"contexts")[alias]
        for key in rows["summary"]:rows["summary"][key]=["unsupported","","Synthetic structural test only"]
        label=context_annotation(entry,rows)
        self.assertEqual(set(label["facts"]),set(entry["facts"].values()))
        self.assertTrue(all(unit.startswith("pilot_") for unit in label["facts"]))
        record=next(r for r in subset(self.gold,self.bundle,"pilot")["records"]
                    if "S"+binding(self.gold,r)[:16]==entry["sample_id"])
        self.assertEqual(semantic(self.gold,record,context=label)["context_sufficient"],0)

    def test_support_requires_actual_supplied_E_labels(self):
        alias,entry=next(iter(self.manifest["contexts"].items()))
        rows=worksheet(self.context,"contexts")[alias]
        for key in rows["summary"]:rows["summary"][key]=["supported","E999","Synthetic invalid E test"]
        label=context_annotation(entry,rows)
        record=next(r for r in subset(self.gold,self.bundle,"pilot")["records"]
                    if "S"+binding(self.gold,r)[:16]==entry["sample_id"])
        with self.assertRaises(ValueError):semantic(self.gold,record,context=label)

    def test_changed_question_is_not_silently_rebound(self):
        first_q=next(iter(self.manifest["contexts"].values()))["question_id"]
        changed=self.context.replace(first_q,"other_question",1)
        with self.assertRaises(ValueError):stage(self.gold,self.bundle,"pilot","contexts",changed)

    def test_duplicate_or_wrong_phase_sections_are_rejected(self):
        with self.assertRaises(ValueError):worksheet(self.context+"\n### Context 01.1\n","contexts")
        with self.assertRaises(ValueError):worksheet(self.context.replace("### Context","### Response"),"contexts")

    def test_supplementary_report_refuses_pending_readiness(self):
        # This refusal must remain testable after the real review is completed.
        state={"status":"awaiting_adjudication","supplementary_120_semantic_results_available":False}
        with self.assertRaises(ValueError):require_complete(state)

    def test_existing_final_test_folder_cannot_be_a_supplementary_target(self):
        result=subprocess.run([sys.executable,str(ROOT/"derived/summarize_benchmark_120.py"),
                               "--output",str(ROOT/"derived/benchmark/final_test_results_v1")],
                              capture_output=True,text=True,encoding="utf-8")
        self.assertNotEqual(result.returncode,0)
        self.assertIn("Refusing an existing folder",result.stderr)


if __name__=="__main__":
    unittest.main()
