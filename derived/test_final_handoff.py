"""Presentation conservation, honest scopes, archive integrity and offline rescoring."""
import copy
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

import build_thesis_presentation_v3 as presentation
import reproducibility_handoff as handoff


class FinalHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = presentation.verify_package(presentation.OUT)
        cls.tables = presentation.base.load(presentation.OUT / "table_data.json")
        cls.oracle = presentation.base.load(presentation.BENCH / "oracle_diagnostic_v1/metrics.json")

    def test_all_published_table_cells_and_first_six_figures_are_identical(self):
        old = presentation.base.load(presentation.PREVIOUS / "table_data.json")
        self.assertEqual(self.tables[:11], old)
        self.assertEqual(len(self.tables), 14)
        for table in old:
            for ext in ("md", "tex"):
                name = f"tables/{table['id']}.{ext}"
                self.assertEqual((presentation.OUT / name).read_bytes(), (presentation.PREVIOUS / name).read_bytes())
        for target, source in self.audit["copied_figures"].items():
            self.assertEqual((handoff.ROOT / target).read_bytes(), (handoff.ROOT / source).read_bytes())
        self.assertEqual(len(self.audit["copied_figures"]), 12)

    def test_added_cells_and_plot_values_come_from_published_diagnostic(self):
        supplement = presentation.base.load(presentation.BENCH / "supplementary_120_results_v1/metrics.json")
        self.assertEqual(self.tables[11:], presentation.new_tables(self.oracle, supplement))
        plot = presentation.base.load(presentation.OUT / "figure_data.json")
        self.assertEqual(plot["preserved_v2"], presentation.base.load(presentation.PREVIOUS / "figure_data.json"))
        self.assertEqual(len(plot["oracle_panels"]), 6)
        for p in plot["oracle_panels"]:
            values = self.oracle["matched_main_comparisons_descriptive"][p["scope"]]
            self.assertEqual(p["percentages"], [100*values[s][p["metric"]]["macro"] for s in p["systems"]])

    def test_vector_figure_preserves_readable_text_and_original_counts(self):
        svg = ET.parse(presentation.OUT / "figures/07_gold_context_diagnostic.svg").getroot()
        text = " ".join(t.text or "" for t in svg.findall(".//{http://www.w3.org/2000/svg}text"))
        for label in ("77.7%", "80.2%", "18/52", "25/64", "Rows overlap."):
            self.assertIn(label, text)
        self.assertEqual(len(presentation.base.load(presentation.OUT / "figure_captions.json")), 7)

    def test_current_documents_do_not_leave_old_review_work_pending(self):
        scope = (presentation.OUT / "reporting_scope.md").read_text(encoding="utf-8")
        self.assertIn("All planned semantic reviews are complete", scope)
        self.assertIn("976 saved generations", scope)
        self.assertIn("52 answerable Kosovo", scope)
        draft = (presentation.OUT / "results_draft.md").read_text(encoding="utf-8")
        self.assertNotIn("remain pending", draft)
        self.assertNotIn("pending scoring", draft)
        self.assertIn("single-author", draft.lower())
        self.assertIn("not an independent", draft)
        self.assertFalse(self.audit["primary_and_secondary_uncertainty_changed"])
        self.assertEqual(self.audit["pending_evaluation_batches"], 0)

    def test_every_local_document_link_resolves(self):
        broken = []
        for folder in (presentation.OUT, handoff.OUT):
            for path in folder.rglob("*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                    link = link.strip("<>").split("#")[0]
                    if link and not link.startswith(("http:", "https:")) and not (path.parent / link).exists():
                        broken.append((path.name, link))
        self.assertEqual(broken, [])

    def test_handoff_contains_raw_bundles_gold_labels_sources_and_current_outputs(self):
        verified = handoff.verify()
        self.assertGreater(verified["files"], 1200)
        m = handoff.load(handoff.OUT / "manifest.json")
        self.assertEqual(m["source_document_count"], 66)
        for name in ("derived/evaluation_core.py", "derived/compute_oracle_diagnostic.py",
            "derived/benchmark/final_experiment_v1/main.json.gz", "derived/benchmark/final_experiment_v1/research/controls.json.gz",
            "derived/benchmark/final_experiment_v1/research/performance.json.gz", "derived/benchmark/final_experiment_v1/main_lock.json",
            "derived/benchmark/oracle_review_v1/working_labels_v1/state.json", "derived/benchmark/final_test_atomic_units_v2.approved.json",
            "derived/benchmark/thesis_results_v3/README.md", "derived/benchmark/thesis_results_v1/README.md",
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
        handoff.verify()

    def test_zip_and_clean_directory_offline_rescore_receipt(self):
        receipt = handoff.load(handoff.OUT / "archive_receipt.json")
        self.assertEqual(handoff.digest(handoff.ARCHIVE), receipt["sha256"])
        with zipfile.ZipFile(handoff.ARCHIVE) as z:
            self.assertEqual(z.namelist(), handoff.archive_members())
            for name, item in handoff.load(handoff.OUT / "manifest.json")["files"].items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), item["sha256"])
        roundtrip = handoff.load(handoff.OUT / "roundtrip_validation.json")
        self.assertEqual(roundtrip["status"], "passed")
        self.assertTrue(roundtrip["site_packages_disabled"])
        self.assertFalse(roundtrip["model_services_started"])
        self.assertEqual(roundtrip["archive_sha256"], receipt["sha256"])
        self.assertEqual(roundtrip["verification"]["rescore"]["status"], "exact_match")


if __name__ == "__main__":
    unittest.main()
