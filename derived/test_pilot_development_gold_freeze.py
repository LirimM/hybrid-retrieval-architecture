"""Check final author confirmation, scoped changes, and combined inventory."""
import copy
import unittest

import freeze_pilot_development_gold as freeze


class FinalPilotDevelopmentGoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reviewed = freeze.read_json(freeze.reviewed.OUT / "pilot_development_gold_reviewed_40.json")
        cls.confirmation = freeze.read_json(freeze.CONFIRMATION)

    def test_confirmation_preserves_other_38_and_requested_substance(self):
        rows = freeze.confirm_records(self.reviewed, self.confirmation)
        original = {row["question_id"]: row for row in self.reviewed["records"]}
        self.assertTrue(all(row["author_gold_decision"] == "accept" for row in rows))
        for row in rows:
            qid = row["question_id"]
            if qid not in freeze.reviewed.REVISED:
                self.assertEqual(row, original[qid])
        by_id = {row["question_id"]: row for row in rows}
        self.assertEqual(len(by_id["dev_kosovo_003"]["atomic_facts"]), 1)
        self.assertEqual(len(by_id["dev_kosovo_005"]["atomic_facts"]), 3)

    def test_missing_pending_or_wrong_version_cannot_freeze(self):
        for mutation in ("missing", "pending", "wrong_version", "missing_property_right", "lost_registration_guard"):
            with self.subTest(mutation=mutation):
                confirmation = copy.deepcopy(self.confirmation)
                if mutation == "missing":
                    del confirmation["decisions"]["dev_kosovo_003"]
                elif mutation == "pending":
                    confirmation["decisions"]["dev_kosovo_003"]["decision"] = "pending"
                elif mutation == "wrong_version":
                    confirmation["review_hash"] = "0" * 64
                elif mutation == "missing_property_right":
                    confirmation["decisions"]["dev_kosovo_005"]["atomic_facts"].pop()
                else:
                    confirmation["decisions"]["dev_kosovo_003"]["required_qualifications"] = ["No scope guard"]
                with self.assertRaises(ValueError):
                    freeze.confirm_records(self.reviewed, confirmation)

    def test_combined_inventory_is_unique_and_pins_both_snapshots(self):
        inventory = freeze.read_json(freeze.INVENTORY)
        self.assertEqual(freeze.digest(freeze.canonical({key: value for key, value in inventory.items()
                                                       if key != "inventory_hash"})), inventory["inventory_hash"])
        ids = [qid for split in inventory["question_ids_by_split"].values() for qid in split]
        self.assertEqual(len(ids), 120)
        self.assertEqual(len(set(ids)), 120)
        self.assertEqual(inventory["counts"]["answerable"], 96)
        self.assertEqual(inventory["counts"]["corpus_relative_negatives"], 24)
        for artifact in inventory["gold_artifacts"]:
            gold = freeze.read_json(freeze.BENCH / artifact["file"])
            self.assertEqual(gold["gold_hash"], artifact["gold_hash"])
            self.assertEqual(freeze.digest(freeze.canonical({key: value for key, value in gold.items()
                                                           if key != "gold_hash"})), gold["gold_hash"])


if __name__ == "__main__":
    unittest.main()
