"""Initialize a workload ledger or append an explicitly sourced time estimate."""
import argparse
import json
from pathlib import Path

from evaluation_core import BENCH, ROOT, Gold, canonical, load, sha, verify_hash
from run_experiment import file_hash


def template():
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    graph = load(ROOT / "derived/review/reviewed_graph_freeze.json")
    return {"schema": "manual_curation_effort_v1", "inventory_hash": gold.manifest["inventory_hash"],
            "tasks": {
                "source_verification_cleanup": {"workload_count": len(gold.docs), "unit": "documents", "artifact_hash": gold.manifest["corpus_hash"]},
                "graph_annotation_review": {"workload_count": graph["author_accepted_review_entries"], "unit": "review entries", "artifact_hash": graph["graph_hash"]},
                "question_gold_review": {"workload_count": len(gold.questions), "unit": "questions", "artifact_hash": gold.manifest["inventory_hash"]},
                "scoring_unit_review": {"workload_count": sum(len(gold.atoms(q)) for q in gold.questions.values()), "unit": "atomic facts", "artifact_hash": gold.units_hash}},
            "entries": [], "total_recorded_minutes": None,
            "status": "time_not_recorded", "note": "Counts are not time measurements. Missing hours are not zero. Record incremental sessions, avoid overlapping task estimates, and identify retrospective estimates."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "append"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--task")
    parser.add_argument("--minutes", type=float)
    parser.add_argument("--basis", choices=("timed_session", "retrospective_estimate"))
    parser.add_argument("--note")
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to((ROOT / "derived").resolve()) or args.output.exists():
        raise ValueError("Use a new output file under derived; previous ledgers are preserved")
    if args.action == "init":
        result = template()
    else:
        if not args.input or not args.task or args.minutes is None or args.minutes <= 0 or not args.basis or not args.note:
            raise ValueError("Supply input, task, positive minutes, basis and explanation")
        result = load(args.input); verify_hash(result, "ledger_hash"); result.pop("ledger_hash")
        if args.task not in result["tasks"]:
            raise ValueError("Task is not in this ledger")
        result["previous_ledger_sha256"] = file_hash(args.input)
        result["entries"].append({"task": args.task, "minutes": args.minutes, "basis": args.basis, "note": args.note})
        result["total_recorded_minutes"] = sum(row["minutes"] for row in result["entries"])
        result["status"] = "partial_recorded_effort_not_complete_historical_cost"
    result["ledger_hash"] = sha(canonical(result))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"status": result["status"], "total_recorded_minutes": result["total_recorded_minutes"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
