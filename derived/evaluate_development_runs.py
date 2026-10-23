"""Reproducible mechanical diagnostics for the eleven development smoke questions.

This deliberately does not score factual correctness or citation support.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

from candidate_pipeline import ART, HERE

BASELINE = ART / "qa" / "fact_described_smoke_11_v3_retrieval.json"
BUNDLED = ART / "qa" / "fact_described_smoke_11_v5_source_complete.json"
OUTPUT = HERE / "benchmark" / "development_context_diagnostics.csv"

FIELDS = ("question_id", "system", "query_style", "category", "gold_status",
          "graph_hash", "graph_retrieval_policy", "model_digest",
          "target_docs_in_context", "complete_draft_evidence_in_context",
          "minimum_missing_draft_spans", "context_spans", "context_token_estimate",
          "citation_ids_valid", "cited_draft_evidence_spans", "abstained",
          "answer_evidence_policy", "generator_latency_seconds",
          "api_processing_latency_seconds", "run_id")


def drafts() -> dict[str, dict]:
    rows = {}
    for name in ("pilot_question_drafts.json", "development_question_drafts.json"):
        for row in json.loads((HERE / "benchmark" / name).read_text(encoding="utf-8"))["questions"]:
            rows[row["id"]] = row
    return rows


def load_run(path: Path) -> dict:
    run = json.loads(path.read_text(encoding="utf-8"))
    if run.get("status") != "development_smoke_not_gold" or len(run.get("results", {})) != 11:
        raise ValueError(f"Expected eleven development smoke questions: {path}")
    return run


def evaluate(baseline: dict, bundled: dict) -> list[dict]:
    if baseline["corpus_hash"] != bundled["corpus_hash"]:
        raise ValueError("Corpus changed between runs")
    if bundled.get("graph_answer_evidence_policy") != "candidate-assessment-bundles-v1":
        raise ValueError("Bundled run has a different answer packing policy")
    if set(baseline["results"]) != set(bundled["results"]):
        raise ValueError("Question sets differ")
    source = drafts()
    rows = []
    generator_digests = set()
    for qid, old in baseline["results"].items():
        new = bundled["results"][qid]
        draft = source[qid]
        if old["question"] != new["question"] or old["question"] != draft["question"]:
            raise ValueError(f"Question wording changed: {qid}")
        gold_sets = [set(group) for group in draft["acceptable_evidence_sets"]]
        if not gold_sets or any(not group for group in gold_sets):
            raise ValueError(f"No complete draft evidence set: {qid}")
        target_docs = set(draft.get("source_case_ids") or [draft["case_id"]])
        for system in "ABCD":
            answer = (new if system == "D" else old)["answers"][system]
            if answer["system"] != system or answer["question"] != draft["question"]:
                raise ValueError(f"Answer identity mismatch: {qid} {system}")
            if answer["corpus_hash"] != baseline["corpus_hash"]:
                raise ValueError(f"Corpus mismatch: {qid} {system}")
            if system == "D" and (answer["graph_hash"] != bundled["graph_hash"] or
                    answer.get("graph_retrieval_policy") != bundled["graph_retrieval_policy"] or
                    answer.get("evidence_policy") != bundled["graph_answer_evidence_policy"]):
                raise ValueError(f"D graph or packing mismatch: {qid}")
            generator_digests.add(answer["model_digest"])
            evidence = answer["evidence"]
            ids = [item["id"] for item in evidence]
            if len(ids) != len(set(ids)) or len(ids) > 8 or answer["evidence_token_estimate"] > 3000:
                raise ValueError(f"Evidence budget or duplicate violation: {qid} {system}")
            citations = answer["citations"]
            valid_labels = {f"E{i}" for i in range(1, len(evidence) + 1)}
            cited_ids = {evidence[int(label[1:]) - 1]["id"] for label in citations
                         if label in valid_labels}
            rows.append({
                "question_id": qid, "system": system,
                "query_style": draft["query_style"], "category": draft["category"],
                "graph_hash": answer.get("graph_hash") or "",
                "graph_retrieval_policy": answer.get("graph_retrieval_policy") or "",
                "model_digest": answer["model_digest"],
                "gold_status": "source_conflict_hold" if draft.get("source_internal_discrepancy")
                               else "draft_not_frozen",
                "target_docs_in_context": target_docs <= {item["doc_id"] for item in evidence},
                "complete_draft_evidence_in_context": any(group <= set(ids) for group in gold_sets),
                "minimum_missing_draft_spans": min(len(group - set(ids)) for group in gold_sets),
                "context_spans": len(ids),
                "context_token_estimate": answer["evidence_token_estimate"],
                "citation_ids_valid": len(citations) == len(set(citations)) and
                                      all(label in valid_labels for label in citations),
                "cited_draft_evidence_spans": max(len(group & cited_ids) for group in gold_sets),
                "abstained": bool(answer["abstained"]),
                "answer_evidence_policy": answer["evidence_policy"],
                "generator_latency_seconds": answer["latency_seconds"],
                "api_processing_latency_seconds": answer.get("total_latency_seconds", ""),
                "run_id": answer["run_id"],
            })
    if len(generator_digests) != 1:
        raise ValueError("Generator digest differs across compared answers")
    return rows


def render(rows: list[dict]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--bundled", type=Path, default=BUNDLED)
    parser.add_argument("--run", type=Path,
                        help="Score A-D mechanical diagnostics from one complete fresh run")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    baseline = bundled = load_run(args.run) if args.run else None
    if args.run is None:
        baseline, bundled = load_run(args.baseline), load_run(args.bundled)
    rows = evaluate(baseline, bundled)
    payload = render(rows)
    if args.check:
        if not args.output.exists() or args.output.read_bytes() != payload:
            raise SystemExit("Development context diagnostics differ from saved runs")
    else:
        args.output.write_bytes(payload)
    counts = {system: Counter({"complete": sum(row["complete_draft_evidence_in_context"]
                                  for row in rows if row["system"] == system),
                               "target_docs": sum(row["target_docs_in_context"]
                                  for row in rows if row["system"] == system)})
              for system in "ABCD"}
    print(json.dumps({"rows": len(rows), "systems": counts, "checked": args.check,
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
