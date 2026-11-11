"""Seal, verify and independently rescore the analysis handoff; never collect answers."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "derived/benchmark/reproducibility_handoff_v1"
ARCHIVE = ROOT / "derived/artifacts/reproducibility_handoff_v1/analysis_archive.zip"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise ValueError(f"Preserve existing handoff artifact: {path}")
    if not path.exists():
        path.write_text(text, encoding="utf-8", newline="\n")


def inside(root, name):
    # Paths in an archive/manifest must be portable and cannot escape the root.
    if not isinstance(name, str) or "\\" in name or ":" in name or not name or Path(name).is_absolute():
        raise ValueError("Nonportable archive path")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or ".." in Path(name).parts:
        raise ValueError("Manifest path escapes the intended root")
    return path


def verify(root=ROOT, handoff=None):
    handoff = handoff or root / "derived/benchmark/reproducibility_handoff_v1"
    manifest, validation = load(handoff / "manifest.json"), load(handoff / "validation.json")
    if digest(handoff / "manifest.json") != validation["manifest_sha256"]:
        raise ValueError("Handoff manifest identity changed")
    for name, item in manifest["files"].items():
        p = inside(root, name)
        if not p.is_file() or p.stat().st_size != item["bytes"] or digest(p) != item["sha256"]:
            raise ValueError(f"Missing or changed sealed file: {name}")
    counts = validation["population_counts"]
    if counts != {"questions": 120, "answerable": 96, "negative": 24, "main_answers": 480,
        "repeat_answers": 240, "oracle_answers": 96, "performance_responses": 160, "control_requests": 600, "generations": 976}:
        raise ValueError("Population boundary changed")
    return {"status": "verified", "files": len(manifest["files"]), "bytes": sum(x["bytes"] for x in manifest["files"].values()),
            "manifest_sha256": validation["manifest_sha256"], "services_required": False}


def rescore():
    """Fresh in-memory score computation from raw archives + approved labels."""
    from diagnostic_review import archive, main_inputs, repeat_inputs, research_inputs
    from evaluate_benchmark import score
    from evaluation_core import BENCH, aggregate
    from exploratory_review import native, subset, working
    from summarize_final_test import paired_secondary
    import compute_oracle_diagnostic as oracle

    gold, main, export, lock = main_inputs()
    supplement = load(BENCH / "supplementary_120_results_v1/metrics.json")
    all_rows = []
    for split in ("pilot", "development", "final_test"):
        rows, metrics = score(gold, subset(gold, main, split), native(split) if split == "final_test" else working(split))
        if rows != load(BENCH / f"supplementary_120_results_v1/splits/{split}/per_response.json"):
            raise ValueError(f"Recomputed {split} score differs")
        if split == "final_test":
            final = load(BENCH / "final_test_results_v1/summary.json")
            if rows != load(BENCH / "final_test_results_v1/per_response.json") or metrics["primary"] != final["primary"]:
                raise ValueError("Held-out scores or primary uncertainty differ")
            qids = [qid for qid, q in gold.questions.items() if q["split"] == "final_test" and q["answerable"]
                    and any(d.startswith("case_") for d in q["source_document_ids"])]
            if paired_secondary(gold, rows, qids) != final["secondary_kosovo_D_minus_C"]:
                raise ValueError("Secondary paired uncertainty differs")
        all_rows += rows
    if all_rows != load(BENCH / "supplementary_120_results_v1/per_response.json"):
        raise ValueError("All-120 per-response scores differ")
    if aggregate(all_rows) != supplement["groups"] or aggregate([{**r, "split": "combined_descriptive"} for r in all_rows]) != supplement["combined_descriptive"]:
        raise ValueError("Macro/micro aggregates differ")
    for number in (1, 2, 3):
        name = f"repeat_{number}"
        bundle = repeat_inputs(name, gold, export, lock)
        rows, metrics = score(gold, bundle, BENCH / f"repeat_label_reuse_v1/{name}/labels")
        if rows != load(BENCH / f"repeat_label_reuse_v1/{name}/scores/per_response.json") or metrics != load(BENCH / f"repeat_label_reuse_v1/{name}/scores/metrics.json"):
            raise ValueError(f"Recomputed {name} differs")
    _, _, oracle_rows, _, _, _ = oracle.input_data()
    if oracle_rows != load(oracle.OUT / "per_response.json"):
        raise ValueError("Oracle scores differ")
    for scope, rows in oracle.populations(oracle_rows).items():
        if oracle.scoped_aggregate(rows, scope)["ORACLE"] != load(oracle.OUT / "metrics.json")["groups"][scope]:
            raise ValueError("Oracle macro/micro metrics differ")
    _, controls = research_inputs(export, lock)
    research = BENCH / "final_experiment_v1/research"
    performance = archive(research / "performance.json.gz", load(research / "performance_summary.json"))
    if len(performance["records"]) != 160 or len(controls["records"]) != 600:
        raise ValueError("Performance/control population differs")
    return {"status": "exact_match", "main_scores_recomputed": 480, "repeat_scores_recomputed": 240, "oracle_scores_recomputed": 96,
        "primary_and_secondary_intervals_match": True, "control_requests_hash_verified": 600, "performance_records_hash_verified": 160,
        "performance_remeasured": False, "new_generations": 0, "labels_changed": 0, "published_results_written": False}


def build():
    if (OUT / "validation.json").exists():
        return verify()
    from build_thesis_presentation_v3 import verify_package, OUT as PRESENTATION
    from diagnostic_review import main_inputs
    verify_package(PRESENTATION)
    gold, _, export, lock = main_inputs()
    collection = load(ROOT / "derived/benchmark/final_experiment_summary_v1/summary.json")
    environment = {"schema": "analysis_handoff_environment_v1", "python_version": platform.python_version(),
        "platform": platform.system(), "release": platform.release(), "machine": platform.machine(),
        "analysis_dependencies": "Python standard library only; tested with site packages disabled",
        "figure_package_versions": load(ROOT / "derived/benchmark/thesis_results_v1/validation.json")["plotting_package_versions"],
        "generation_dependencies": {}, "generator_digest": lock["model_lock"]["generator"], "reranker": lock["model_lock"]["reranker"],
        "runtime_fingerprint": lock["configuration"]["runtime_fingerprint"],
        "runtime_artifacts": "Large model weights, Chroma persistence, exact vectors and live SQLite caches are not in the analysis archive; frozen manifests identify them."}
    for line in (ROOT / "derived/requirements.txt").read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            name = line.split("==")[0]
            try:
                environment["generation_dependencies"][name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                environment["generation_dependencies"][name] = "not installed in this analysis environment"
    write(OUT / "environment.json", environment)
    write(OUT / "requirements-figures.txt", "# Exact reported figure environment; install into an isolated target with --no-deps.\n" +
        "\n".join(f"{name}=={version}" for name, version in environment["figure_package_versions"].items()) + "\n")
    write(OUT / "artifact_map.md", """# Authoritative artifacts and their roles

All paths below are relative to the repository/archive root. Historical preparation files remain unchanged; their pending status is not the current review status.

| Role | Location | Status / boundary |
|---|---|---|
| Current thesis presentation | [thesis_results_v3](../thesis_results_v3/README.md) | 14 tables, 7 figures, integrated prose; v1/v2 preserved |
| Held-out primary results | [final_test_results_v1](../final_test_results_v1/README.md) | 80 questions; F1 on 64 answerable, 16 negatives separate; primary Kosovo n=52 |
| Split and combined main results | [supplementary_120_results_v1](../supplementary_120_results_v1/interpretation.md) | All 120 adjudicated; combined reporting descriptive |
| Readable main answers | [main_answers.md](../final_experiment_v1/main_answers.md) | Original A-D outputs with pilot/development/final headings |
| Main/repeat raw bundles and lock | `derived/benchmark/final_experiment_v1/{main,repeat_1,repeat_2,repeat_3}.json.gz`, `main_lock.json` | 480 main + 240 repeats, same 20 stability questions |
| Final labels | `derived/benchmark/final_experiment_v1/reviews/main/final_test/` | Bound answer/context/relevance labels plus private mappings |
| Pilot/development accepted labels | `derived/benchmark/exploratory_review_v1/_private/working_labels/{pilot,development}/` | Native pending templates are historical; these are accepted imports |
| Repeat labels and scores | [repeat_label_reuse_v1](../repeat_label_reuse_v1/README.md) | Exact-input reuse with source/target proofs; no extra independent observations |
| Oracle labels | `derived/benchmark/oracle_review_v1/working_labels_v1/state.json` | All 96 pairs complete; three approval/closure receipts |
| Oracle results and answers | [oracle_diagnostic_v1](../oracle_diagnostic_v1/README.md), [scored prose](../oracle_diagnostic_v1/answers_with_scores.md) | Separate reference-fed diagnostic; 24 negative requests N/A |
| Control/performance archive | `derived/benchmark/final_experiment_v1/research/` | Controls 600, performance 160; research lock and archive digests |
| Timing and control report | [final_experiment_summary_v1](../final_experiment_summary_v1/README.md) | Retained collection snapshot; later semantic closure supersedes pending entries |
| Benchmark/gold/scoring identity | `derived/benchmark/benchmark_gold_120_manifest.json`, `final_test_atomic_units_v2.approved.json` | Approved inventory, 239 final-test fact units + 78 pilot/development units |
| Original PDF archive / adjusted texts | `resources/`, `derived/adjusted_sources/candidate_text/` | Source bytes preserved; adjusted text hashes and exact character offsets retained |
| Graph provenance | `derived/review/reviewed_graph_freeze.json`, reviewed coverage, ontology/SHACL files | 46 Kosovo judgments, selected issues; original 20 constitutions remain vector sources |

Private mapping here means system-blinding/annotation provenance, not a fresh independent review. The archive contains public-source legal materials and review histories; decide which source PDFs may be redistributed under their original terms before public deposit. No license is granted by this handoff.
""")
    write(OUT / "README.md", """# Final reproducibility handoff v1

The complete declared evaluation is closed: 120 main questions, their prescribed repeats and the separate gold-context diagnostic. All responses, accepted judgments, score populations and published uncertainty are preserved. The current thesis package is [presentation v3](../thesis_results_v3/README.md); [artifact_map.md](artifact_map.md) identifies authoritative labels and historical templates.

## Verify and recompute without model services

Extract the analysis archive to a new folder and run these commands from its root. Use Python 3.12 (the exact captured version is in [environment.json](environment.json)). `-B -S` disables bytecode writing and site packages. Ollama, Chroma, GPU drivers and third-party Python packages are not needed for this route.

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --verify
py -3.12 -B -S derived/reproducibility_handoff.py --verify --rescore
```

The first command checks every manifest file byte-for-byte. The second freshly recomputes 480 main, 240 repeat and 96 oracle score rows from raw saved responses and accepted labels in memory; checks macro/micro aggregates and the original primary/secondary uncertainty; and verifies 600 control and 160 performance records by certified archive hash. It never writes scores, changes judgments, measures new latency or generates answers. Exact original performance measurements are retained, not simulated. A mismatch fails the command rather than replacing a published result.

## Archive and inspect

From the original complete checkout:

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --archive
py -3.12 -B -S derived/reproducibility_handoff.py --roundtrip
```

The archive is written to `derived/artifacts/reproducibility_handoff_v1/analysis_archive.zip` with a separate SHA-256 file. It includes repository-relative source PDFs, adjusted texts, code, frozen locks, original saved response archives, accepted labels, review provenance, previous reports and current presentation. It excludes `.git`, virtual environments, runtime model weights and live databases. Its manifest and seal validation are included. The later archive/roundtrip receipts are external to the archive to avoid circular hashes. The roundtrip extracts to a fresh temporary directory and runs verification plus score recomputation with site packages disabled. [archive_receipt.json](archive_receipt.json) and [roundtrip_validation.json](roundtrip_validation.json) record the actual outcome once executed.

On another computer, compare the ZIP SHA-256 with the separately supplied checksum before extraction, then run the verification command. Git line-ending conversion can invalidate byte-level hashes; use the supplied archive to preserve exact bytes rather than normalizing locked files or recertifying them automatically. The archive is a preservation/analysis bundle, not a public redistribution license.

## Figures and full pipeline reproduction

Pre-rendered PNG/SVG figures and Markdown/LaTeX tables are included. To generate the new figure in a fresh copy with the v3 output directory absent, install [requirements-figures.txt](requirements-figures.txt) with `--no-deps --target derived/artifacts/reporting_dependencies_v1` in an isolated environment, then run `derived/build_thesis_presentation_v3.py`. An existing v3 publication is verified without rewriting. Rendering can vary across platforms/fonts; the exact supplied figure bytes remain archived.

```powershell
py -3.12 -m pip install --no-deps --target derived/artifacts/reporting_dependencies_v1 -r derived/benchmark/reproducibility_handoff_v1/requirements-figures.txt
py -3.12 derived/build_thesis_presentation_v3.py
```

The analysis archive can verify saved-response scoring; it does not demonstrate byte-identical model re-generation on a second machine. A full service build additionally requires the original Ollama generator/embedding digests, pinned reranker revision/weights, dependencies in `derived/requirements.txt` and frozen source/graph artifacts. The lock's `data_files_sha256` and runtime fingerprint identify those assets. Preserve the existing runtime cache separately if full offline re-execution is needed; large caches are omitted here. Do not update a tag/lock or overwrite the saved experiment to make a future run fit. Use a separate declared experiment for new execution. Local start/stop and build instructions remain in `derived/README.md`; the handoff never starts those services.

## Evaluation status and remaining thesis work

Main: 480 answer/citation reviews, 288 contexts and 1,605 pooled grades complete. Repeats: 240 answers, 162 contexts and 852 reused grade slots, with no added independent questions. Oracle: 96 pairs complete, 24 negative requests N/A; 91/96 contexts semantically sufficient and 41/96 strict answers. All 976 planned generations and 600 control requests are saved. No further evaluation review batch is pending.

The 80-question final test remains primary; pilot/development and combined 120-question views are descriptive. The primary D-C AllEvidence@3000 result on 52 Kosovo questions and its original paired uncertainty are unchanged. Gold context is a separate diagnostic, not a replacement for D or a guaranteed ceiling. Preserve the five accepted coverage limitations, conditional metric denominators, source/citation distinctions and assisted single-author annotation provenance.

Remaining work: insert the results and methods into the thesis; check final Word/LaTeX layout, captions and bibliography; choose permitted supplementary files for submission/public deposit. LaTeX compilation and a second-machine model execution have not been claimed. Manual curation time is unmeasured. No additional tuning or answer generation is needed for this closeout.
""")
    # Git supplies only the established tracked scope; explicit additions cover
    # this new handoff, its builder/tests and the new presentation before commit.
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
    tracked = subprocess.check_output([*git, "ls-files", "-z"], cwd=ROOT).decode("utf-8").split("\0")
    candidates = {inside(ROOT, name) for name in tracked if name}
    candidates.update((ROOT / "derived/benchmark/thesis_results_v3").rglob("*"))
    candidates.update(OUT.rglob("*"))
    candidates.update(ROOT / "derived" / n for n in ("build_thesis_presentation_v3.py", "reproducibility_handoff.py", "test_final_handoff.py"))
    candidates.update(ROOT / doc["path"] for doc in gold.docs.values())
    candidates.update(ROOT / doc["canonical_text_path"] for doc in gold.docs.values())
    registry = {}
    for path in sorted(p for p in candidates if p.is_file()):
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("No symlink or outside file can enter the archive")
        registry[name] = {"sha256": digest(path), "bytes": path.stat().st_size}
    write(OUT / "manifest.json", {"schema": "final_analysis_handoff_manifest_v1", "purpose": "preserve_and_recompute_saved_response_scores",
        "base_git_commit": subprocess.check_output([*git, "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_snapshot": True, "files": registry, "source_document_count": len(gold.docs),
        "inventory_hash": gold.manifest["inventory_hash"], "scoring_units_hash": gold.units_hash,
        "main_lock_hash": lock["lock_hash"], "research_lock_hash": export["research_lock_hash"],
        "excluded_assets": [".git", "virtual environments", "large model weights", "live databases/index caches"],
        "scope_note": "Historical development artifacts are retained for provenance; current authoritative artifacts are identified in artifact_map.md."})
    write(OUT / "validation.json", {"schema": "final_analysis_handoff_seal_v1", "status": "sealed",
        "manifest_sha256": digest(OUT / "manifest.json"), "population_counts": {"questions": 120, "answerable": 96,
            "negative": 24, "main_answers": collection["main_responses"], "repeat_answers": collection["repeat_responses"],
            "oracle_answers": collection["oracle_generations"], "performance_responses": collection["performance_responses"],
            "control_requests": collection["control_requests"], "generations": collection["generation_count"]},
        "new_generations": 0, "labels_changed": 0, "published_results_changed": False,
        "independent_annotation_pass": False, "remaining_manual_evaluation_batches": 0})
    return verify()


def archive_members():
    manifest = load(OUT / "manifest.json")
    return sorted([*manifest["files"], *(p.relative_to(ROOT).as_posix() for p in (OUT / "manifest.json", OUT / "validation.json"))])


def make_archive():
    verify()
    members = archive_members()
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.exists():
        temp = ARCHIVE.with_suffix(".building")
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name in members:
                info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, inside(ROOT, name).read_bytes())
        os.replace(temp, ARCHIVE)
    with zipfile.ZipFile(ARCHIVE) as archive:
        if archive.namelist() != members:
            raise ValueError("Existing archive has different members")
        for name in members:
            if hashlib.sha256(archive.read(name)).hexdigest() != digest(inside(ROOT, name)):
                raise ValueError(f"Archive member differs: {name}")
    receipt = {"schema": "final_analysis_archive_receipt_v1", "archive": ARCHIVE.relative_to(ROOT).as_posix(),
        "sha256": digest(ARCHIVE), "bytes": ARCHIVE.stat().st_size, "members": len(members),
        "manifest_sha256": digest(OUT / "manifest.json"), "all_archived_members_verified": True}
    write(OUT / "archive_receipt.json", receipt)
    write(ARCHIVE.with_suffix(".sha256.txt"), receipt["sha256"] + "  analysis_archive.zip\n")
    return receipt


def roundtrip():
    receipt = make_archive()
    with tempfile.TemporaryDirectory(prefix="hrr-handoff-") as directory:
        destination = Path(directory).resolve()
        if not destination.is_relative_to(Path(tempfile.gettempdir()).resolve()):
            raise ValueError("Unexpected extraction/cleanup root")
        with zipfile.ZipFile(ARCHIVE) as archive:
            for name in archive.namelist():
                inside(destination, name)
            archive.extractall(destination)
        command = [sys.executable, "-B", "-S", "derived/reproducibility_handoff.py", "--verify", "--rescore"]
        result = subprocess.run(command, cwd=destination, capture_output=True, text=True, encoding="utf-8", check=True)
        verified = json.loads(result.stdout)
    outcome = {"schema": "final_analysis_roundtrip_v1", "status": "passed", "archive_sha256": receipt["sha256"],
        "manifest_sha256": receipt["manifest_sha256"], "fresh_directory": True, "site_packages_disabled": True,
        "model_services_started": False, "new_generations": 0, "verification": verified}
    write(OUT / "roundtrip_validation.json", outcome)
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--verify", action="store_true", help="Verify every file in the extracted historical snapshot")
    parser.add_argument("--rescore", action="store_true", help="Recompute saved scores from the current directory's experiment artifacts")
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--roundtrip", action="store_true")
    args = parser.parse_args()
    result = {}
    if args.build:
        result["build"] = build()
    if args.verify or not any(vars(args).values()):
        result["verification"] = verify()
    if args.rescore:
        result["rescore"] = rescore()
        if args.verify:
            verify()
    if args.archive:
        result["archive"] = make_archive()
    if args.roundtrip:
        result["roundtrip"] = roundtrip()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
