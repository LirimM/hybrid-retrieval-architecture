"""Boundary checks for blinded relevance packets and approved grade imports."""
from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import import_relevance_review_batch as importer
import prepare_relevance_review_batch as prepare
from evaluation_core import canonical, ndcg_at_10, sha


def sheet(grade="0", reason="Wrong case | no requested finding"):
    return ("## Question 01 · FT-B1-01\n\n| Passage | Grade | Reason |\n|---|---|---|\n"
            f"| 01.P01 | {grade} | {reason.replace('|', r'\|')} |\n"
            "| 01.P02 | 2 | Directly establishes the requested outcome. |\n")


def grade_fixture():
    labels = {"FT-B1-01": {"pool_hash": "pool-one", "origin": "human", "grades": {
        "a": {"grade": None, "reason": ""}, "b": {"grade": None, "reason": ""}}},
        "FT-B1-02": {"pool_hash": "pool-two", "origin": "human", "grades": {
            "c": {"grade": None, "reason": ""}}}}
    manifest = {"batch_id": "batch_01", "questions": {"FT-B1-01": {"pool_hash": "pool-one"}},
                "passages": {"01.P01": {"question_id": "FT-B1-01", "passage_id": "a"},
                             "01.P02": {"question_id": "FT-B1-01", "passage_id": "b"}}}
    return labels, manifest


class WorksheetBoundaryTests(unittest.TestCase):
    def test_zero_is_a_grade_and_escaped_reasons_survive(self):
        rows = importer.worksheet_rows(sheet())
        self.assertEqual(rows["01.P01"]["grade"], 0)
        self.assertEqual(rows["01.P01"]["reason"], "Wrong case | no requested finding")

    def test_pending_invalid_numeric_or_unexplained_rows_are_rejected(self):
        for grade in ("pending", "", "True", "1.0", "01", "3", "-1"):
            with self.subTest(grade=grade), self.assertRaises(ValueError):
                importer.worksheet_rows(sheet(grade))
        with self.assertRaises(ValueError):
            importer.worksheet_rows(sheet(reason=""))

    def test_duplicate_and_misplaced_rows_are_rejected(self):
        for text in (sheet() + "| 01.P01 | 1 | Duplicate. |\n",
                     sheet().replace("01.P02", "02.P02"), sheet().replace("01.P02", "01.P002")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                importer.worksheet_rows(text)

    def test_exact_membership_and_question_binding_required(self):
        labels, manifest = grade_fixture()
        for mutation in ("missing", "extra", "wrong question", "boolean"):
            rows = importer.worksheet_rows(sheet())
            if mutation == "missing":
                rows.pop("01.P02")
            elif mutation == "extra":
                rows["01.P03"] = rows["01.P02"]
            elif mutation == "wrong question":
                rows["01.P01"]["question_id"] = "FT-B1-02"
            else:
                rows["01.P01"]["grade"] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                importer.stage_judgments(manifest, rows, labels)

    def test_staging_preserves_originals_and_refuses_changed_adjudications(self):
        labels, manifest = grade_fixture()
        original = copy.deepcopy(labels)
        rows = importer.worksheet_rows(sheet())
        staged = importer.stage_judgments(manifest, rows, labels)
        self.assertEqual(labels, original)
        self.assertEqual(set(staged), {"FT-B1-01"})
        self.assertEqual(staged["FT-B1-01"]["grades"]["a"]["grade"], 0)
        merged = {**labels, **staged}
        self.assertEqual(importer.stage_judgments(manifest, rows, merged), staged)
        with self.assertRaises(ValueError):
            importer.stage_judgments(manifest, importer.worksheet_rows(sheet("1")), merged)
        self.assertIsNone(ndcg_at_10(["a", "b"], ["a", "b"], {"a": 0, "b": None}))
        self.assertIsNone(ndcg_at_10(["a", "b"], ["a", "b"], {"a": 0, "b": 0}))


class ImportBoundaryTests(unittest.TestCase):
    def test_dry_run_approval_apply_and_idempotency(self):
        labels, manifest = grade_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = root / "batch_01"
            batch.mkdir()
            review = root / "native"
            review.mkdir()
            path = review / "relevance_labels.json"
            path.write_text(json.dumps(labels), encoding="utf-8")
            (root / "review_guide.md").write_text(prepare.GUIDE, encoding="utf-8")
            (batch / "batch_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            completed = root / "completed.md"
            completed.write_text(sheet(), encoding="utf-8")
            reading = batch / "passages_part_01.md"
            reading.write_text("Frozen passage text.\n", encoding="utf-8")
            inputs = {"bundle_hash": "locked-run", "inventory_hash": "locked-gold"}
            argv = ["import_relevance_review_batch.py", "--batch", "01", "--worksheet", str(completed)]
            with patch.multiple(importer, BATCH_ROOT=root, REVIEW=review), \
                    patch.object(importer, "load_inputs", side_effect=lambda: (None, {}, json.loads(path.read_bytes()), inputs)), \
                    patch.object(importer, "batch_manifest", return_value=manifest), \
                    patch.object(importer, "render_batch", return_value={"passages_part_01.md": "Frozen passage text.\n"}), redirect_stdout(io.StringIO()):
                before = path.read_bytes()
                with patch("sys.argv", argv):
                    importer.main()
                self.assertEqual(path.read_bytes(), before)
                self.assertFalse((batch / "import_receipt.json").exists())
                with patch("sys.argv", argv + ["--apply"]):
                    importer.main()
                result = json.loads(path.read_bytes())
                self.assertEqual(result["FT-B1-02"], labels["FT-B1-02"])
                self.assertEqual(result["FT-B1-01"]["grades"]["a"]["grade"], 0)
                self.assertTrue((batch / "import_receipt.json").exists())
                approved = path.read_bytes()
                receipt = (batch / "import_receipt.json").read_bytes()
                with patch("sys.argv", argv + ["--apply"]):
                    importer.main()
                self.assertEqual(path.read_bytes(), approved)
                self.assertEqual((batch / "import_receipt.json").read_bytes(), receipt)
                reading.write_text("Altered passage text.\n", encoding="utf-8")
                with patch("sys.argv", argv), self.assertRaises(ValueError):
                    importer.main()
                reading.write_text("Frozen passage text.\n", encoding="utf-8")
                with patch.object(importer, "load_inputs", return_value=(None, {}, labels, inputs)), \
                        patch("sys.argv", argv), self.assertRaises(ValueError):
                    importer.main()
                self.assertEqual(path.read_bytes(), approved)
                (batch / "batch_manifest.json").write_text(json.dumps({**manifest, "batch_id": "other"}), encoding="utf-8")
                with patch("sys.argv", argv), self.assertRaises(ValueError):
                    importer.main()
                self.assertEqual(path.read_bytes(), approved)


class PoolProvenanceTests(unittest.TestCase):
    def setUp(self):
        qid = "FT-B1-01"
        self.qid = qid
        passages = {key: {"id": key, "doc_id": "doc", "start": index, "end": index + 1,
                          "text": key, "page": 1, "text_sha256": sha(key.encode())}
                    for index, key in enumerate("abc")}

        def span(row, require_text=False):
            if row != passages[row["id"]]:
                raise ValueError("Modified frozen text")
            return row["text"]

        self.gold = SimpleNamespace(questions={qid: {"question": "Target?", "split": "final_test", "answerable": True}},
                                    manifest={"inventory_hash": "inventory"}, span=span)
        self.bundle = {"records": [{"question_id": qid, "run": {"system": system, "question": "Target?",
                        "evidence_trace": {"stages": {"reranked_candidates": ranking}, "passages": passages}}}
                        for system, ranking in (("B", ["a", "b"]), ("C", ["b", "c"]), ("D", ["a", "c"]))]}
        self.packets = [{"question_id": qid, "question": "Target?", "passages": list(passages.values())}]
        self.labels = {qid: {"pool_hash": sha(canonical(passages)), "origin": "human", "grades": {
            key: {"grade": None, "reason": ""} for key in passages}}}
        self.private = {"bundle_hash": sha(canonical(self.bundle)), "inventory_hash": "inventory",
                        "pooled_passages": {qid: sorted(passages)}, "pool_hashes": {qid: sha(canonical(passages))}}

    def test_actual_union_not_only_one_system_or_final_context(self):
        self.assertEqual(set(prepare.verify_pools(self.gold, self.bundle, self.packets,
                                                self.labels, self.private)), {self.qid})
        changed = copy.deepcopy(self.packets)
        changed[0]["passages"].pop()
        with self.assertRaises(ValueError):
            prepare.verify_pools(self.gold, self.bundle, changed, self.labels, self.private)

    def test_source_tampering_rejected_even_with_recomputed_pool_hash(self):
        bundle, packets = copy.deepcopy(self.bundle), copy.deepcopy(self.packets)
        for record in bundle["records"]:
            record["run"]["evidence_trace"]["passages"]["a"]["text"] = "X"
        packets[0]["passages"][0]["text"] = "X"
        pool = {p["id"]: p for p in packets[0]["passages"]}
        labels = copy.deepcopy(self.labels)
        labels[self.qid]["pool_hash"] = sha(canonical(pool))
        private = {**self.private, "bundle_hash": sha(canonical(bundle)),
                   "pool_hashes": {self.qid: sha(canonical(pool))}}
        with self.assertRaises(ValueError):
            prepare.verify_pools(self.gold, bundle, packets, labels, private)

    def test_question_partition_covers_all_and_is_input_order_independent(self):
        questions = {}
        for category in prepare.CATEGORIES:
            for index in range(13):
                questions[f"K-{category}-{index}"] = {"track": "Kosovo answerable", "category": category}
        for category in ("single-country", "two-country"):
            for index in range(6):
                questions[f"C-{category}-{index}"] = {"track": "Constitution answerable", "category": category}
        gold = SimpleNamespace(questions=questions)
        first = prepare.partitions(gold, questions)
        self.assertEqual(first, prepare.partitions(gold, list(reversed(questions))))
        self.assertEqual(len({q for values in first.values() for q in values}), 64)


if __name__ == "__main__":
    unittest.main()
