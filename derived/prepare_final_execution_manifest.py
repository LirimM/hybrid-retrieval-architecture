"""Link prepared main/research locks and pre-run evidence without collecting answers."""
import argparse
import json
from pathlib import Path

from evaluation_core import ROOT, BENCH, Gold, canonical, load, sha
from run_experiment import verify_lock, health, file_hash
from run_research_measurements import check, safe_folder


def prepare(main_folder, research_name, output):
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    main = load(main_folder / "experiment_lock.json")
    research_folder = safe_folder(research_name)
    research = load(research_folder / "research_lock.json")
    verify_lock(gold, main, health()); check(gold, research)
    if main["scope"] != "main" or research["base_experiment_lock"]["scope"] != "main" or main["configuration"] != research["base_experiment_lock"]["configuration"]:
        raise ValueError("Main and research configurations differ")
    if output.exists() or not output.resolve().is_relative_to((ROOT / "derived").resolve()):
        raise ValueError("Use a new output directory under derived")
    if (main_folder / "run").exists() or any(main_folder.glob("repeat_*")) or any((research_folder / s).exists() for s in ("controls", "performance")):
        raise ValueError("This manifest must be prepared before final collection")
    primary = [q for q in gold.questions.values() if q["split"] == "final_test" and q["answerable"] and "kosovo" in q["track"].lower()]
    if len(primary) != 52 or len(main["schedule"]) != 480:
        raise ValueError("Frozen primary/main populations changed")
    output.mkdir(parents=True)
    for target, source in (("main_lock.json", main_folder / "experiment_lock.json"), ("research_lock.json", research_folder / "research_lock.json")):
        (output / target).write_bytes(source.read_bytes())
    inputs = [BENCH / "research_environment_v1.json", BENCH / "curation_effort_v1.json", BENCH / "calibration_mappings_v1/answer_mappings.json",
              BENCH / "research_calibration_v1/validation.json", BENCH / "research_setup_readiness_v1.md",
              BENCH / "evaluation_controls_supplement_v1.md", BENCH / "final_test_atomic_units_v2.approved.json",
              ROOT / "derived/prepare_final_execution_manifest.py", ROOT / "derived/profile_construction_external.py"]
    manifest = {"schema": "final_execution_readiness_v1", "status": "configuration_prepared_no_final_answers",
                "inventory_hash": gold.manifest["inventory_hash"], "scoring_units_hash": gold.units_hash,
                "main_lock_hash": main["lock_hash"], "research_lock_hash": research["lock_hash"],
                "main_working_directory": main_folder.relative_to(ROOT).as_posix(),
                "research_working_directory": research_folder.relative_to(ROOT).as_posix(),
                "main_responses_planned": len(main["schedule"]), "additional_stability_responses_planned": len(main["stability_question_ids"]) * 4 * 3,
                "control_requests_planned": len(research["control_schedule"]),
                "oracle_answers_planned": sum(gold.questions[r["question_id"]]["answerable"] for r in research["control_schedule"] if r["generate"]),
                "performance_responses_planned": len(research["performance_question_ids"]) * 4 * 2,
                "primary": {"contrast": "D minus C AllEvidence@3000", "answerable_kosovo_final_questions": 52},
                "software_tests_passed": 49, "new_unresolved_calibration_judgments": [],
                "historical_manual_curation_minutes": None,
                "input_sha256": {p.relative_to(ROOT).as_posix(): file_hash(p) for p in inputs}}
    manifest["manifest_hash"] = sha(canonical(manifest))
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    main_arg = main_folder.relative_to(ROOT).as_posix()
    readme = f"""# Prepared final execution

The two linked configurations are frozen; **zero final answers collected**.
All 120 question/reference records and the approved 239-unit final-test sidecar
remain unchanged. The primary contrast is D−C AllEvidence@3000 on 52 answerable
Kosovo final questions. Report pilot/development/final and negatives separately.

- Main: 480 new answers (120 × A–D).
- Stability: three additional 80-response bundles, not independent questions.
- Research: {manifest['control_requests_planned']} control requests, of which
  {manifest['oracle_answers_planned']} generate oracle answers; negatives have no oracle generation.
- Performance: 160 fresh responses, model-cold/warm on 20 prespecified questions × A–D.

This is a collection/analysis workload, not a request for more question or PDF
eligibility review. New answer, context and pooled-relevance labels are supplied
after collection. Unrecorded human effort remains unknown. Calibration outputs
never substitute for main answers. Run phases sequentially.

## Main collection (PowerShell from repository root)

```powershell
.\\derived\\.venv\\Scripts\\python.exe derived/run_experiment.py check --experiment {main_arg} --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\\derived\\.venv\\Scripts\\python.exe derived/run_experiment.py collect --experiment {main_arg} --units derived/benchmark/final_test_atomic_units_v2.approved.json
# Use --resume only for an interrupted ordered prefix under this same lock.
# Then collect repetitions 1, 2 and 3 in separate bundles:
.\\derived\\.venv\\Scripts\\python.exe derived/run_experiment.py collect --experiment {main_arg} --units derived/benchmark/final_test_atomic_units_v2.approved.json --repetition 1
```

For research controls, explicitly enable the final oracle after locking by
setting the API's `ENABLE_FINAL_RESEARCH` to this inventory hash:
`{gold.manifest['inventory_hash']}` and restart using
`derived/start-local.ps1 -Corpus candidate -EvaluationControls`.
The normal A–D main route does not depend on that flag.

```powershell
.\\derived\\.venv\\Scripts\\python.exe derived/run_research_measurements.py check --experiment {research_name} --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\\derived\\.venv\\Scripts\\python.exe derived/run_research_measurements.py controls --experiment {research_name} --units derived/benchmark/final_test_atomic_units_v2.approved.json
.\\derived\\.venv\\Scripts\\python.exe derived/run_research_measurements.py performance --experiment {research_name} --units derived/benchmark/final_test_atomic_units_v2.approved.json
```

Software/source checks and the fresh component studies are documented in
[the calibration report](../research_calibration_v1/README.md). Its separate
control/performance locks disclose the bounded unload-readiness correction;
the final research lock includes that corrected setup from the outset.
"""
    (output / "README.md").write_text(readme, encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("status", "main_responses_planned", "additional_stability_responses_planned", "control_requests_planned", "performance_responses_planned")}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--main-experiment", type=Path, required=True)
    p.add_argument("--research-experiment", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(); prepare(a.main_experiment.resolve(), a.research_experiment, a.output.resolve())
