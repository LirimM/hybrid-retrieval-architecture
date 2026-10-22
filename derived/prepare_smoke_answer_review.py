"""Render exact A-D smoke answers with mechanical evidence checks for review."""
from __future__ import annotations

import argparse
import json
from collections import Counter

from candidate_pipeline import ART, HERE

RAW = ART / "qa" / "fact_described_smoke_11.json"
OUTPUT = HERE / "benchmark" / "initial_11_answer_review.md"


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def generate() -> bytes:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    drafts = {}
    for name in ("pilot_question_drafts.json", "development_question_drafts.json"):
        drafts.update({row["id"]: row for row in json.loads(
            (HERE / "benchmark" / name).read_text(encoding="utf-8"))["questions"]})
    rows = raw["results"]
    if len(rows) != 11 or any(set(row["answers"]) != set("ABCD") for row in rows.values()):
        raise RuntimeError("All eleven A-D answers must be saved before rendering")
    counts = {system: Counter() for system in "ABCD"}
    lines = ["# Eleven fact-described development questions — A–D answer review", "",
             "These are exact local model outputs from a development smoke run, not confirmed gold or automatic accuracy scores. Draft expected facts help a reader review the output. `Complete evidence` means the packed context contains one full draft evidence set; it does not establish that the answer used or cited that evidence correctly. The raw JSON contains exact chunk IDs, cited passages, model settings, and run IDs.", ""]
    for qid, saved in rows.items():
        draft = drafts[qid]
        target_docs = set(saved["source_case_ids"])
        gold_sets = [set(group) for group in draft["acceptable_evidence_sets"]]
        lines += [f"## {qid}", "", draft["question"], "",
                  "**Draft expected facts:** " + "; ".join(draft["expected_atomic_facts"]), "",
                  "**Required qualifications:** " + "; ".join(draft["required_qualifications"]), "",
                  "| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |",
                  "|---|---|---:|---:|---:|---|"]
        for system in "ABCD":
            answer = saved["answers"][system]
            evidence = answer["evidence"]
            chunk_ids = {item["id"] for item in evidence}
            all_docs = target_docs.issubset({item["doc_id"] for item in evidence})
            complete = any(group.issubset(chunk_ids) for group in gold_sets)
            abstained = bool(answer["abstained"])
            counts[system]["abstained"] += abstained
            counts[system]["target_docs"] += all_docs
            counts[system]["complete_evidence"] += complete
            values = (system, answer["answer"] or "[empty answer]", abstained,
                      all_docs, complete, ", ".join(answer["citations"]) or "—")
            lines.append("| " + " | ".join(cell(value) for value in values) + " |")
        lines += ["", ""]
    lines += ["## Mechanical summary", "",
              "| System | Abstentions | All target documents in packed context | Complete draft evidence in packed context |",
              "|---|---:|---:|---:|"]
    for system in "ABCD":
        count = counts[system]
        lines.append(f"| {system} | {count['abstained']}/11 | {count['target_docs']}/11 | {count['complete_evidence']}/11 |")
    lines += ["", "The graph used here is provisional and already includes all eleven draft evidence sets as provenance anchors. This document is for manual answer and citation review; no system-level quality winner follows from this selected development set.", ""]
    return "\n".join(lines).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != payload:
            raise SystemExit("Answer review differs from raw runs or drafts")
    else:
        OUTPUT.write_bytes(payload)
    print(json.dumps({"questions": 11, "systems": list("ABCD"), "checked": args.check,
                      "path": str(OUTPUT)}))
