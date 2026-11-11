"""Archive provenance and offline rescoring checks."""
import copy
import json
from pathlib import Path
import re
import tempfile
import unittest

import reproducibility_handoff as handoff


class FinalHandoffTests(unittest.TestCase):
    def test_every_local_document_link_resolves(self):
        broken = []
        paths = [*handoff.OUT.glob("*.md"), handoff.ROOT / "derived/architecture_notes.md"]
        for path in paths:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                link = link.strip("<>").split("#")[0]
                if link and not link.startswith(("http:", "https:")) and not (path.parent / link).exists():
                    broken.append((path.name, link))
        self.assertEqual(broken, [])

    def test_handoff_contains_raw_bundles_gold_labels_sources_and_current_outputs(self):
        manifest = handoff.OUT / "manifest.json"
        seal = handoff.load(handoff.OUT / "validation.json")
        self.assertEqual(handoff.digest(manifest), seal["manifest_sha256"])
        m = handoff.load(manifest)
        self.assertGreater(len(m["files"]), 1200)
        self.assertEqual(m["source_document_count"], 66)
        for name in ("derived/evaluation_core.py", "derived/compute_oracle_diagnostic.py",
            "derived/benchmark/final_experiment_v1/main.json.gz", "derived/benchmark/final_experiment_v1/research/controls.json.gz",
            "derived/benchmark/final_experiment_v1/research/performance.json.gz", "derived/benchmark/final_experiment_v1/main_lock.json",
            "derived/benchmark/oracle_review_v1/working_labels_v1/state.json", "derived/benchmark/final_test_atomic_units_v2.approved.json",
            "derived/benchmark/final_test_results_v1/summary.json", "derived/benchmark/supplementary_120_results_v1/metrics.json",
            "resources/constitutional_court_decisions/KI02-23.pdf", "derived/adjusted_sources/candidate_text/case_ki02_23.txt"):
            self.assertIn(name, m["files"])
        self.assertFalse(any(n.startswith((".git/", "derived/.venv/", "derived/models/")) for n in m["files"]))

    def test_verification_rejects_edited_bytes_and_escape_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            folder = root / "derived/benchmark/reproducibility_handoff_v1"
            folder.mkdir(parents=True)
            file = root / "input.txt"
            file.write_bytes(b"original")
            manifest = {"files": {"input.txt": {"sha256": handoff.digest(file), "bytes": file.stat().st_size}}}
            (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            validation = copy.deepcopy(handoff.load(handoff.OUT / "validation.json"))
            validation["manifest_sha256"] = handoff.digest(folder / "manifest.json")
            (folder / "validation.json").write_text(json.dumps(validation), encoding="utf-8")
            self.assertEqual(handoff.verify(root)["files"], 1)
            file.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "changed sealed file"):
                handoff.verify(root)
            for bad in ("../outside", "C:/outside", "/outside", "derived/../../outside", "derived\\outside"):
                with self.assertRaises(ValueError):
                    handoff.inside(root, bad)

    def test_fresh_in_memory_scores_match_main_repeats_oracle_and_uncertainty(self):
        result = handoff.rescore()
        self.assertEqual(result["status"], "exact_match")
        self.assertEqual((result["main_scores_recomputed"], result["repeat_scores_recomputed"], result["oracle_scores_recomputed"]), (480, 240, 96))
        self.assertTrue(result["primary_and_secondary_intervals_match"])
        self.assertFalse(result["published_results_written"])
        self.assertEqual(result["new_generations"], 0)

    def test_sealed_archive_and_clean_directory_receipts_agree(self):
        receipt = handoff.load(handoff.OUT / "archive_receipt.json")
        self.assertEqual(receipt["manifest_sha256"], handoff.digest(handoff.OUT / "manifest.json"))
        self.assertEqual(receipt["members"], len(handoff.archive_members()))
        self.assertTrue(receipt["all_archived_members_verified"])
        roundtrip = handoff.load(handoff.OUT / "roundtrip_validation.json")
        self.assertEqual(roundtrip["status"], "passed")
        self.assertTrue(roundtrip["site_packages_disabled"])
        self.assertFalse(roundtrip["model_services_started"])
        self.assertEqual(roundtrip["archive_sha256"], receipt["sha256"])
        self.assertEqual(roundtrip["verification"]["rescore"]["status"], "exact_match")


if __name__ == "__main__":
    unittest.main()
