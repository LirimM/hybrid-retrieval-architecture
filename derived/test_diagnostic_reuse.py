"""Reject changed review inputs and verify isolated repeat/oracle provenance."""
from __future__ import annotations

import copy
from collections import Counter
import unittest
from unittest.mock import patch

from diagnostic_review import main_inputs,research_inputs,source_labels
from evaluation_core import BENCH,binding,canonical,semantic,sha
from exploratory_review import check_protected,load
from prepare_oracle_review import OUT as ORACLE,context_view,parse_worksheet,record_packet,reuse
from reuse_repeat_labels import OUT as REPEATS,rebind,require_same


class DiagnosticReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold,cls.main,export,lock=main_inputs()
        _,controls=research_inputs(export,lock)
        cls.oracle=[r for r in controls["records"] if r["response"].get("generation")]
        cls.repeat_validation=load(REPEATS/"validation.json")
        cls.oracle_validation=load(ORACLE/"preparation_validation.json")

    def test_changed_answer_or_citation_cannot_inherit_labels(self):
        source=self.main["records"][0]
        for field,value in (("answer","Different answer"),("raw_citations",["E999"])):
            target=copy.deepcopy(source);target["run"][field]=value
            with self.assertRaisesRegex(ValueError,"review inputs differ"):require_same(source,target)

    def test_changed_model_or_evidence_order_cannot_inherit_labels(self):
        source=next(r for r in self.main["records"] if len(r["run"]["evidence"])>1)
        target=copy.deepcopy(source);target["run"]["generator_options"]["temperature"]=1
        with self.assertRaises(ValueError):require_same(source,target)
        target=copy.deepcopy(source);target["run"]["evidence_trace"]["stages"]["final_context"].reverse()
        with self.assertRaises(ValueError):require_same(source,target)

    def test_operational_changes_get_a_new_binding_without_new_verdicts(self):
        source=next(r for r in self.main["records"] if self.gold.questions[r["question_id"]]["split"]=="final_test")
        target=copy.deepcopy(source);target["run"]["run_id"]+="_synthetic_test"
        target["run"]["latency_seconds"]+=1
        require_same(source,target)
        _,_,old,ctx=source_labels(self.gold,source)
        sb,tb=binding(self.gold,source),binding(self.gold,target)
        self.assertNotEqual(sb,tb)
        rebound=rebind(old,sb,tb,{"test_only":True});context=rebind(ctx,sb,tb,{"test_only":True})
        self.assertEqual(semantic(self.gold,target,rebound,context),semantic(self.gold,source,old,ctx))
        self.assertEqual(old["binding"],sb)
        with self.assertRaises(ValueError):rebind(old,"wrong_source_binding",tb,{})

    def test_all_repeat_labels_are_complete_with_explicit_provenance(self):
        v=self.repeat_validation
        self.assertEqual((v["responses_reused"],v["contexts_reused"],v["relevance_grade_slots_reused"]),(240,162,852))
        self.assertEqual(v["additional_independent_questions"],0)
        self.assertTrue(v["all_non_timing_scores_equal_main"])
        for run in ("repeat_1","repeat_2","repeat_3"):
            labels=load(REPEATS/run/"labels/answer_labels.json")
            self.assertEqual(len(labels),80)
            self.assertTrue(all(a["status"]=="complete" and a["reuse_provenance"]["source_run"]=="main" for a in labels.values()))

    def test_oracle_differences_do_not_become_automatic_grounding(self):
        packets=load(ORACLE/"_private/packets.json");labels=load(ORACLE/"_private/answer_labels.json")
        self.assertEqual(Counter(p["reuse"] for p in packets),{"new_prose":91,"source_only_reused":4,"fully_reused":1})
        full=next(p for p in packets if p["reuse"]=="fully_reused")
        self.assertEqual(full["question_id"],"FT-B3-14")
        self.assertEqual(labels[full["oracle_id"]]["status"],"complete")
        for packet in (p for p in packets if p["reuse"]=="source_only_reused"):
            label=labels[packet["oracle_id"]]
            self.assertEqual(label["status"],"pending")
            self.assertTrue(label["claim_inventory_complete"])
            self.assertTrue(all(c["grounding"]=="pending" for c in label["claims"]))
            self.assertTrue(all(g["support"]=="pending" for c in label["claims"] for g in c["citation_groups"]))

    def test_oracle_trailing_newline_difference_is_explicitly_not_normalized(self):
        for qid in ("pilot_comparative_001","pilot_comparative_002","dev_comparative_001","dev_comparative_002"):
            row=next(r for r in self.oracle if r["request"]["question_id"]==qid)
            source=next(r for r in self.main["records"] if r["question_id"]==qid and r["run"]["system"]=="C")
            a,b=context_view(source["run"])[0],context_view(row["response"])[0]
            self.assertEqual(a["end"],b["end"]+1)
            self.assertEqual(a["text"],b["text"]+"\n")

    def test_context_reuse_is_checked_independently_of_answer_prose(self):
        matches=[]
        for row in self.oracle:
            qid=row["request"]["question_id"]
            view=context_view(row["response"])
            if any(context_view(r["run"])==view for r in self.main["records"] if r["question_id"]==qid):
                matches.append(qid)
        self.assertEqual(matches,["FT-B3-14"])

    def test_conflicting_source_verdicts_do_not_select_a_favorable_oracle_donor(self):
        row=self.oracle[0];packet=record_packet(self.gold,row)
        def inconsistent(gold,record):
            folder,sid,answer,context=source_labels(gold,record)
            answer=copy.deepcopy(answer)
            if record["run"]["system"]=="D":next(iter(answer["facts"].values()))["label"]="contradicted"
            return folder,sid,answer,context
        with patch("prepare_oracle_review.source_labels",side_effect=inconsistent):
            kind,answer,_,_=reuse(self.gold,row,packet,self.main)
        self.assertEqual(kind,"matching_prose_source_disagreement")
        self.assertEqual(answer["status"],"pending")

    def test_only_95_oracle_questions_are_present_in_new_worksheets(self):
        ids=[]
        for i,n in ((1,32),(2,32),(3,31)):
            folder=ORACLE/f"batch_{i:02d}"
            contexts=parse_worksheet((folder/"01_context_worksheet.md").read_text(encoding="utf-8"),"contexts")
            answers=parse_worksheet((folder/"02_answer_worksheet.md").read_text(encoding="utf-8"),"answers")
            self.assertEqual((len(contexts),len(answers)),(n,n))
            ids.extend(r["question_id"] for r in answers.values())
            self.assertNotIn("Saved oracle answer",(folder/"01_context_reading.md").read_text(encoding="utf-8"))
        self.assertEqual(len(set(ids)),95)
        self.assertNotIn("FT-B3-14",ids)
        self.assertFalse((ORACLE/"metrics.json").exists())

    def test_all_closed_main_and_original_repeat_artifacts_remain_unchanged(self):
        check_protected(self.repeat_validation["source_files_sha256"])
        check_protected(self.oracle_validation["input_files_sha256"])
        for root,key,data in ((REPEATS,"output_files_sha256",self.repeat_validation),
                              (ORACLE,"output_files_sha256",self.oracle_validation)):
            for name,digest in data[key].items():self.assertEqual(sha((root/name).read_bytes()),digest)


if __name__=="__main__":unittest.main()
