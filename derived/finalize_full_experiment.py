"""Validate and export the locked campaign; leave new semantic judgments pending."""
from __future__ import annotations

import gzip
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from evaluation_core import ROOT, BENCH, Gold, canonical, load, sha, verify_hash
from evaluate_benchmark import prepare_reviews, score, validate_bundle, write_json, write_scores
from run_experiment import file_hash, verify_lock, health, schedule
from run_research_measurements import check, control_metric, export as export_research

BASE = ROOT / "derived/artifacts/candidate/experiments"
OUT = BENCH / "final_experiment_v1"
UNITS = BENCH / "final_test_atomic_units_v2.approved.json"


def archive(path, value):
    content = gzip.compress(canonical(value), mtime=0)
    if path.exists() and path.read_bytes() != content:
        raise ValueError(f"Refusing to replace export: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return {"archive_sha256": file_hash(path), "bundle_sha256": sha(canonical(value)),
            "records": len(value["records"])}


def archive_campaign_code():
    path = OUT / "campaign_source_snapshot.zip"
    names = ("run_final_campaign.py", "finalize_full_experiment.py", "watch_final_campaign.py")
    pins = {name: file_hash(ROOT / "derived" / name) for name in names}
    if path.exists():
        with zipfile.ZipFile(path) as previous:
            if json.loads(previous.read("manifest.json")) != pins:
                raise ValueError("Campaign source export differs")
        return file_hash(path)
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as output:
        for name in names:
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, (ROOT / "derived" / name).read_bytes())
        output.writestr(zipfile.ZipInfo("manifest.json", (1980, 1, 1, 0, 0, 0)), canonical(pins))
    return file_hash(path)


def readable(gold, bundle, path):
    by_question = {}
    for record in bundle["records"]:
        by_question.setdefault(record["question_id"], {})[record["run"]["system"]] = record["run"]
    lines = ["# Fresh A–D answers", "", "System identities are visible here. Use the separate blinded packets for scoring.", ""]
    for qid, runs in by_question.items():
        q = gold.questions[qid]
        lines.extend([f"## {qid} — {q['split']}", "", q["question"], ""])
        for system, run in sorted(runs.items()):
            lines.extend([f"### System {system}", "", run["answer"], "",
                          f"Run `{run['run_id']}`. API seconds: {run['total_latency_seconds']}. "
                          f"Evidence tokens: {run['evidence_token_estimate']}.", ""])
    content = "\n".join(lines)
    if path.exists() and path.read_text(encoding="utf-8") != content:
        raise ValueError(f"Refusing to replace answer reader: {path}")
    path.write_text(content, encoding="utf-8", newline="\n")


def main():
    gold = Gold(units_path=UNITS)
    main_dir, research_dir = BASE / "final_main_v1", BASE / "final_research_v1"
    main_lock, research_lock = load(main_dir / "experiment_lock.json"), load(research_dir / "research_lock.json")
    verify_lock(gold, main_lock, health())
    check(gold, research_lock)
    expected_configuration = main_lock["configuration"]
    if expected_configuration != research_lock["base_experiment_lock"]["configuration"]:
        raise ValueError("Main and research configurations differ")
    OUT.mkdir(exist_ok=True)
    index = {"schema": "fresh_full_experiment_export_v1", "inventory_hash": gold.manifest["inventory_hash"],
             "scoring_units_hash": gold.units_hash, "main_lock_hash": main_lock["lock_hash"],
             "research_lock_hash": research_lock["lock_hash"], "bundles": {},
             "semantic_accuracy_status": "pending_new_answer_adjudication", "controls_generated_answers": 96}
    write_json(OUT / "main_lock.json", main_lock, protect=True)
    for repetition in (0, 1, 2, 3):
        name = f"repeat_{repetition}" if repetition else "main"
        folder = main_dir / (name if repetition else "run")
        bundle = load(folder / "responses.json")
        validate_bundle(gold, bundle, main_lock)
        plan = main_lock["schedule"] if not repetition else schedule(main_lock["stability_question_ids"], repetition)
        actual = [{"question_id": r["question_id"], "system": r["run"]["system"]} for r in bundle["records"]]
        if actual != plan or bundle["repetition"] != repetition:
            raise ValueError(f"Incomplete or reordered {name}")
        index["bundles"][name] = archive(OUT / f"{name}.json.gz", bundle)
        readable(gold, bundle, OUT / f"{name}_answers.md")
        # Each split and repetition gets a distinct bound annotation packet.
        for split in ("pilot", "development", "final_test"):
            records = [r for r in bundle["records"] if gold.questions[r["question_id"]]["split"] == split]
            if not records:
                continue
            subset = {**bundle, "records": records}
            review = OUT / "reviews" / name / split
            if not (review / "mapping_private.json").exists():
                prepare_reviews(gold, subset, review)
            # Blank labels leave correctness, grounding, sufficiency and nDCG null.
            rows, metrics = score(gold, subset, review)
            write_scores(OUT / "metrics" / name / split, rows, metrics)
    controls = load(research_dir / "controls/completed.json")
    if controls["lock_hash"] != research_lock["lock_hash"] or len(controls["records"]) != 600:
        raise ValueError("Incomplete control study")
    ids, generated = set(), 0
    for item, record in zip(research_lock["control_schedule"], controls["records"]):
        if record["request"] != item or record["experiment_id"] != research_lock["experiment_id"]:
            raise ValueError("Control schedule changed")
        response = record["response"]
        if response["run_id"] in ids:
            raise ValueError("Duplicate control response")
        ids.add(response["run_id"])
        control_metric(gold, item["question_id"], response)
        generated += response["generation"] is not None
    if generated != 96:
        raise ValueError("Wrong oracle generation count")
    performance = load(research_dir / "performance/completed.json")
    if performance["lock_hash"] != research_lock["lock_hash"] or len(performance["records"]) != 160:
        raise ValueError("Incomplete performance study")
    export_path = OUT / "research"
    if not (export_path / "performance_summary.json").exists():
        export_research(research_dir, export_path)
    snapshot = OUT / "source_snapshot.zip"
    if not snapshot.exists():
        subprocess.run([sys.executable, str(ROOT / "derived/archive_research_code.py"), "--lock",
                        str(research_dir / "research_lock.json"), "--output", str(snapshot)], check=True, cwd=ROOT)
    index["source_snapshot_sha256"] = file_hash(snapshot)
    index["campaign_source_snapshot_sha256"] = archive_campaign_code()
    index["generation_count"] = sum(x["records"] for x in index["bundles"].values()) + generated + 160
    index["performance_records"] = 160
    index["control_requests"] = 600
    index["export_hash"] = sha(canonical(index))
    write_json(OUT / "manifest.json", index, protect=True)
    content = """# Full fresh experiment

All 480 main A–D answers, 240 stability responses, 96 oracle generations and
160 controlled-performance responses were freshly collected under the prepared
locks. Retrieval controls contain 600 requests, including 24 negative oracle
requests with no generated answer. Excluded warmups remain in the working archive.

Read `main_answers.md` to compare each question's A–D prose. `main.json.gz` and
`repeat_1.json.gz` through `repeat_3.json.gz` preserve complete native records.
`research/` contains raw control/performance archives and operational summaries.
`source_snapshot.zip` preserves the exact locked source bytes.

Blinded annotation packets are separated under `reviews/main/pilot`,
`reviews/main/development`, and `reviews/main/final_test`; repeats have separate
packets. Review contexts before generated answers. Keep `mapping_private.json`
hidden during review. No identity or review-date fields are required.

Mechanical evidence/timing results are in matching `metrics/` directories.
Correctness, grounding, context sufficiency and nDCG remain null until new labels
are adjudicated. The primary retrieval comparison uses only the 52 answerable
Kosovo final-test questions; repeated responses do not add independent questions.
Do not pool pilot/development with held-out estimates.
"""
    (OUT / "README.md").write_text(content, encoding="utf-8", newline="\n")
    progress = ROOT / "plan_progress.md"
    lines = progress.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith("| Final benchmark measurement |"):
            lines[i] = ("| Final benchmark measurement | `██████████` Collection 100% | "
                        "480 fresh main answers, 240 repeats, 600 controls (96 oracle generations) and "
                        "160 performance responses exported; semantic accuracy and relevance remain pending "
                        "new adjudication. See `derived/benchmark/final_experiment_v1/README.md` |")
    progress.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"complete": True, "generations": index["generation_count"], "output": str(OUT)}))


if __name__ == "__main__":
    main()
