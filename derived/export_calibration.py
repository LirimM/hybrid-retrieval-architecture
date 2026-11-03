"""Create durable fresh-calibration evidence and convenient blinded review sheets."""
from __future__ import annotations

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

from evaluation_core import Gold, canonical, load, sha
from evaluate_benchmark import prepare_reviews, score, validate_bundle, write_json, write_scores
from run_experiment import verify_lock


def source_links(packet):
    return sorted({f"{s['doc_id']} PDF pp. {','.join(map(str, s['pdf_pages']))}; adjusted [{s['start']},{s['end']})"
                   for group in packet["source_reference_sets"] for s in group["spans"]})


def export(experiment, output):
    gold = Gold()
    lock = load(experiment / "experiment_lock.json")
    verify_lock(gold, lock)
    bundle = load(experiment / "run/responses.json")
    if lock["scope"] != "calibration" or bundle["experiment_id"] != lock["experiment_id"]:
        raise ValueError("Export is only for a fresh calibration experiment")
    actual = [{"question_id": r["question_id"], "system": r["run"]["system"]} for r in bundle["records"]]
    if actual != lock["schedule"]:
        raise ValueError("Calibration does not cover the locked schedule")
    validate_bundle(gold, bundle, lock)
    reviews = experiment / "reviews"
    if not reviews.exists():
        prepare_reviews(gold, bundle, reviews)
    rows, summary = score(gold, bundle, reviews)
    write_scores(experiment / "scores", rows, summary)
    output.mkdir(parents=True, exist_ok=True)
    encoded = canonical(bundle)
    compressed = gzip.compress(encoded, mtime=0)
    archive = output / "responses.json.gz"
    if archive.exists() and archive.read_bytes() != compressed:
        raise ValueError("Refusing to replace a different calibration archive")
    archive.write_bytes(compressed)
    write_json(output / "experiment_lock.json", lock, protect=True)
    write_scores(output, rows, summary)
    manifest = {"schema": "fresh_calibration_archive_v1", "experiment_id": lock["experiment_id"],
                "lock_hash": lock["lock_hash"], "bundle_sha256": sha(encoded), "archive_sha256": sha(compressed),
                "responses": len(rows), "questions": lock["question_ids"],
                "per_system": dict(Counter(r["system"] for r in rows)),
                "all_prior_experiments_excluded": True, "final_test_responses": 0,
                "generation_parse_errors": sum(bool(r["run"]["generation_parse_error"]) for r in bundle["records"]),
                "generation_limit_hits": sum(r["run"]["ollama_timings"].get("done_reason") == "length" for r in bundle["records"]),
                "reviews": str(reviews), "semantic_scores": "pending human calibration; not inferred from retrieval",
                "warmup_excluded": True}
    write_json(output / "manifest.json", manifest, protect=True)
    # Keep IDs blinded in the review sheet; do not include private mappings here.
    answer_packets, context_packets = load(reviews / "answer_packets.json"), load(reviews / "context_packets.json")
    for name, packets, context_only in (("answers_blinded.md", answer_packets, False),
                                        ("contexts_blinded.md", context_packets, True)):
        lines = ["# Fresh calibration — " + ("context review first" if context_only else "answer review second"), "",
                 "System identities are hidden. Use the pending JSON labels in the working reviews folder.",
                 "Read the context sheet before the answer sheet. Score source correctness and supplied-context grounding separately.", ""]
        for packet in packets:
            lines += [f"## {packet['sample_id']}", "", packet["question"], "",
                      "**Approved reference:** " + str(packet["approved_reference"]), "",
                      "**Required units:**"]
            lines += [f"- {a['fact_id']}: {a['text']}" for a in packet["atomic_facts"]]
            lines += ["", "**Qualifications:**"] + [f"- {key}: {value}" for key, value in packet["qualifications"].items()]
            if packet.get("precisely_missing_fact"):
                lines += ["", "**Corpus-relative missing fact:** " + packet["precisely_missing_fact"]]
            lines += ["", "**Original reference locations:**"] + ["- " + link for link in source_links(packet)]
            if not context_only:
                lines += ["", "**Generated answer:**", "", packet["answer"], "",
                          "**Emitted citation labels:** " + json.dumps(packet["emitted_citations"])]
            lines += ["", "**Supplied context:**", ""]
            for passage in packet["supplied_evidence"]:
                lines += [f"### {passage['label']} — {passage['doc_id']}, p.{passage.get('page')}, [{passage['start']},{passage['end']})",
                          "", passage["text"], ""]
        (output / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    lines = ["# Fresh calibration — system-labelled answers", "",
             "Consult after blinded assessment. These are exact saved answers, not correctness judgments.", ""]
    for qid in lock["question_ids"]:
        lines += ["## " + qid, "", gold.questions[qid]["question"], ""]
        for record in sorted((r for r in bundle["records"] if r["question_id"] == qid), key=lambda r: r["run"]["system"]):
            run = record["run"]
            lines += [f"### System {run['system']}", "", run["answer"], "",
                      f"Reported abstention: {run['abstained']}. Emitted citations: {run['raw_citations']}. Run: `{run['run_id']}`.", ""]
    (output / "answers_by_system.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export(args.experiment, args.output)
