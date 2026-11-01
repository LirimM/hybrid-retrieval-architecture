"""Guard the 38 accepted records while applying the two requested revisions."""
import copy
import unittest

import apply_pilot_development_gold_review as review


class ReviewedGoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = review.read_json(review.BASE / "pilot_development_gold_candidates_40_repository_checked.json")
        cls.package = review.read_json(review.INPUT / review.FILES[2])
        cls.signoffs = review.read_csv(review.text_bytes(review.INPUT / review.FILES[4]))
        cls.negatives = review.read_csv(review.text_bytes(review.INPUT / review.FILES[0]))
        cls.rubric = (review.INPUT / review.FILES[1]).read_text(encoding="utf-8")

    def test_requested_changes_leave_other_records_intact(self):
        rows = copy.deepcopy(self.base["records"])
        original = {row["question_id"]: copy.deepcopy(row) for row in rows}
        incoming = {row["question_id"]: row for row in self.package["records"]}
        review.apply_requested_changes(rows, incoming)
        for row in rows:
            qid = row["question_id"]
            if qid not in review.REVISED:
                self.assertEqual(row, original[qid])
        trademark = next(row for row in rows if row["question_id"] == "dev_kosovo_003")
        self.assertEqual(len(trademark["atomic_facts"]), 1)
        self.assertEqual(trademark["required_qualifications"], original["dev_kosovo_003"]["required_qualifications"])
        property_case = next(row for row in rows if row["question_id"] == "dev_kosovo_005")
        self.assertIn("which constitutional rights", property_case["question"])
        self.assertIn("Article 46", property_case["atomic_facts"][2]["text"])

    def test_unrequested_question_or_fact_changes_are_rejected(self):
        for field in ("question", "atomic_facts"):
            with self.subTest(field=field):
                package = copy.deepcopy(self.package)
                if field == "question":
                    package["records"][0][field] += " Changed."
                else:
                    package["records"][0][field][0]["text"] = "Different legal outcome"
                with self.assertRaises(ValueError):
                    review.validate_inputs(package, self.signoffs, self.negatives, self.base, self.rubric)

    def test_changed_rubric_or_missing_negative_cannot_be_approved(self):
        with self.assertRaises(ValueError):
            review.validate_inputs(self.package, self.signoffs, self.negatives, self.base,
                                   self.rubric.replace("3,000", "6,000"))
        negatives = copy.deepcopy(self.negatives)
        negatives[-1] = negatives[0]
        with self.assertRaises(ValueError):
            review.validate_inputs(self.package, self.signoffs, negatives, self.base, self.rubric)


if __name__ == "__main__":
    unittest.main()
