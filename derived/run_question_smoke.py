"""Development-only A-D smoke run for the eleven fact-described draft questions.

The questions and source anchors stay evaluator-side. This is not a gold benchmark.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

from candidate_pipeline import ART, HERE
from local_http import json_request

BASE = os.environ.get("THESIS_API_URL", "http://127.0.0.1:8001").rstrip("/")
OUTPUT = ART / "qa" / "fact_described_smoke_11.json"


def call(path: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    for attempt in range(3):
        try:
            return json_request(BASE + path, body, timeout=900)
        except urllib.error.HTTPError as error:
            if error.code not in {500, 502, 503, 504} or attempt == 2:
                raise
            print(f"{path} returned HTTP {error.code}; retrying ({attempt + 1}/2)", flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Unreachable request retry state")


def questions() -> list[dict]:
    rows = []
    for name in ("pilot_question_drafts.json", "development_question_drafts.json"):
        rows.extend(json.loads((HERE / "benchmark" / name).read_text(encoding="utf-8"))["questions"])
    return [row for row in rows if row["track"] == "kosovo" and
            row["answerable"] and row["query_style"] == "fact_described"]


def write(data: dict) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    global OUTPUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT,
                        help="Separate result file for a new graph or retrieval policy")
    parser.add_argument("--generation-ids", nargs="*", default=None,
                        help="Question IDs to send through A-D answer generation (default: all eleven)")
    parser.add_argument("--systems", nargs="*", choices=list("ABCD"), default=list("ABCD"),
                        help="Systems to generate for selected questions (default: A B C D)")
    args = parser.parse_args()
    OUTPUT = args.output
    health = call("/health")
    if health.get("profile") != "candidate" or health.get("graph_status") not in {
            "provisional_development", "author_reviewed"}:
        raise RuntimeError("Start the candidate API with a development or reviewed graph for this smoke run")
    corpus_hash = health["corpus_hash"]
    rows = questions()
    if len(rows) != 11:
        raise RuntimeError("Expected exactly eleven fact-described answerable drafts")
    generation_ids = set(args.generation_ids if args.generation_ids is not None else
                         (row["id"] for row in rows))
    unknown_ids = generation_ids - {row["id"] for row in rows}
    if unknown_ids:
        raise ValueError(f"Unknown question IDs: {sorted(unknown_ids)}")
    result = {"status": "development_smoke_not_gold", "started_utc": datetime.now(timezone.utc).isoformat(),
              "corpus_hash": corpus_hash, "graph_hash": health["graph_hash"],
              "graph_retrieval_policy": health.get("graph_retrieval_policy"),
              "graph_answer_evidence_policy": health.get("graph_answer_evidence_policy"),
              "query_count": len(rows), "results": {}}
    if OUTPUT.exists():
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if (previous.get("corpus_hash") == corpus_hash and
                previous.get("graph_hash") == health["graph_hash"] and
                previous.get("graph_retrieval_policy") == health.get("graph_retrieval_policy") and
                previous.get("graph_answer_evidence_policy") == health.get("graph_answer_evidence_policy")):
            result["results"] = previous.get("results", {})
            result["started_utc"] = previous.get("started_utc", result["started_utc"])
            if not previous.get("completed_utc"):
                result["last_resumed_utc"] = datetime.now(timezone.utc).isoformat()
    for row in rows:
        qid = row["id"]
        if qid in result["results"] and result["results"][qid]["question"] != row["question"]:
            del result["results"][qid]
        entry = result["results"].setdefault(qid, {"question": row["question"],
            "query_style": row["query_style"], "expected_atomic_facts": row["expected_atomic_facts"],
            "required_qualifications": row["required_qualifications"],
            "source_case_ids": row.get("source_case_ids") or [row["case_id"]],
            "retrieval": {}, "answers": {}})
        entry["question"] = row["question"]
        entry["required_qualifications"] = row["required_qualifications"]
        gold_sets = [set(group) for group in row["acceptable_evidence_sets"]]
        for system, mode in (("B", "dense"), ("C", "hybrid"), ("D", "graph")):
            if system in entry["retrieval"] and entry["retrieval"][system].get("rerank_applied") is False:
                continue
            found = call("/search", {"query": row["question"], "mode": mode,
                "jurisdiction": "Kosovo", "top_k": 20, "rerank": False,
                "corpus_hash": corpus_hash})
            hits = found["results"]
            ids = [hit["id"] for hit in hits]
            docs = [hit["doc_id"] for hit in hits]
            target = set(entry["source_case_ids"])
            entry["retrieval"][system] = {"mode": mode, "rerank_applied": False,
                "top20_chunk_ids": ids, "top20_doc_ids": docs,
                "all_target_docs_at_20": target.issubset(set(docs)),
                "all_gold_chunks_at_20": any(group.issubset(set(ids)) for group in gold_sets),
                "all_gold_chunks_at_8": any(group.issubset(set(ids[:8])) for group in gold_sets),
                "reranker_status": found.get("reranker_status")}
            write(result)
            print(f"{qid} {system}: target_docs={entry['retrieval'][system]['all_target_docs_at_20']} "
                  f"gold@20={entry['retrieval'][system]['all_gold_chunks_at_20']}", flush=True)
        if not args.retrieval_only and qid in generation_ids:
            for system in args.systems:
                if system in entry["answers"]:
                    continue
                answer = call("/answer", {"question": row["question"], "system": system,
                    "jurisdiction": "Kosovo", "corpus_hash": corpus_hash})
                entry["answers"][system] = answer
                write(result)
                print(f"{qid} {system} answer: abstained={answer['abstained']} "
                      f"evidence={len(answer['evidence'])} latency={answer['latency_seconds']}s", flush=True)
    result["completed_utc"] = datetime.now(timezone.utc).isoformat()
    write(result)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
