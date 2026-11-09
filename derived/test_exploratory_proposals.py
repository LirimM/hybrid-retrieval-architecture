"""Read-only checks for source-bound proposals and the adjudication boundary."""
from __future__ import annotations

import unittest

from evaluation_core import binding, semantic, sha
from exploratory_review import inputs, load, native, subset
from import_exploratory_review import stage, worksheet
from review_exploratory_outputs import OUT


class ExploratoryProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold,cls.bundle=inputs()
        cls.material=load(OUT/"review_material.json")
        cls.validation=load(OUT/"validation.json")

    def test_full_scope_is_proposed_not_imported(self):
        self.assertEqual(len(self.material),40)
        self.assertEqual(self.validation["answers"],160)
        self.assertEqual(self.validation["imports_performed"],0)
        self.assertFalse(self.validation["supplementary_metrics_certified"])
        for name in ("source_review.json","answer_review.json"):
            self.assertEqual(load(OUT/name)["origin"],"agent_proposal")

    def test_all_six_worksheets_validate_against_original_saved_bindings(self):
        expected={"pilot":(48,80,299),"development":(48,80,269)}
        for split,counts in expected.items():
            for phase,filename,n in zip(("contexts","answers","relevance"),
                                       ("01_contexts_proposed.md","02_answers_proposed.md","03_relevance_proposed.md"),counts):
                text=(OUT/split/filename).read_text(encoding="utf-8")
                self.assertEqual(len(worksheet(text,phase)),n)
                stage(self.gold,self.bundle,split,phase,text)

    def test_proposal_origin_cannot_be_scored_as_human(self):
        text=(OUT/"pilot/02_answers_proposed.md").read_text(encoding="utf-8")
        _,labels,_=stage(self.gold,self.bundle,"pilot","answers",text)
        sid,label=next(iter(labels.items()))
        label["origin"]="agent_proposal"
        record=next(r for r in subset(self.gold,self.bundle,"pilot")["records"]
                    if "S"+binding(self.gold,r)[:16]==sid)
        with self.assertRaisesRegex(ValueError,"Automated suggestions"):
            semantic(self.gold,record,review=label)

    def test_gold_evidence_is_not_substituted_for_missing_context(self):
        text=(OUT/"pilot/01_contexts_proposed.md").read_text(encoding="utf-8")
        rows=worksheet(text,"contexts")
        for alias in ("03.1","03.2","03.3"):
            self.assertEqual(rows[alias]["summary"]["F1"][0],"unsupported")
            self.assertEqual(rows[alias]["summary"]["F1"][1],"")

    def test_citation_subset_does_not_inherit_uncited_date_support(self):
        text=(OUT/"pilot/02_answers_proposed.md").read_text(encoding="utf-8")
        row=worksheet(text,"answers")["10.1"]
        self.assertEqual(row["claims"][0][5],"supported")
        citation=next(c for c in row["citations"] if c[0]=="C1")
        self.assertEqual(citation[2],"unsupported")

    def test_original_pending_templates_and_proposals_remain_byte_identical(self):
        from pathlib import Path
        for name,digest in self.validation["working_label_files_sha256"].items():
            old=Path(name)
            # Working labels legitimately change at approved import; the original
            # native templates must retain the pre-import bytes recorded here.
            self.assertEqual(sha((native(old.parent.name)/old.name).read_bytes()),digest)
        for name,digest in self.validation["proposal_files_sha256"].items():
            self.assertEqual(sha((OUT/name).read_bytes()),digest)


if __name__=="__main__":
    unittest.main()
