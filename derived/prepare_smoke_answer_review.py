"""Render exact A-D smoke answers with mechanical evidence checks for review."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from candidate_pipeline import ART, HERE

RAW = ART / "qa" / "fact_described_smoke_11.json"
OUTPUT = HERE / "benchmark" / "initial_11_answer_review.md"


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def validate_answers(raw: dict) -> None:
    for row in raw["results"].values():
        for system, answer in row["answers"].items():
            if answer["corpus_hash"] != raw["corpus_hash"] or (system == "D" and
                    (answer["graph_hash"] != raw["graph_hash"] or
                     answer.get("graph_retrieval_policy") != raw.get("graph_retrieval_policy"))):
                raise RuntimeError("Answer run does not match saved corpus or graph policy")


def generate(raw_path: Path = RAW, title: str = "Eleven fact-described development questions — A–D answer review",
             systems: str = "ABCD", d_overlay: Path | None = None) -> bytes:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    drafts = {}
    for name in ("pilot_question_drafts.json", "development_question_drafts.json"):
        drafts.update({row["id"]: row for row in json.loads(
            (HERE / "benchmark" / name).read_text(encoding="utf-8"))["questions"]})
    rows = raw["results"]
    if len(rows) != 11 or any(not set(systems) <= set(row["answers"]) for row in rows.values()):
        raise RuntimeError("Requested answers must be saved for all eleven questions")
    validate_answers(raw)
    overlay = None
    if d_overlay is not None:
        if "D" not in systems:
            raise RuntimeError("A D overlay requires system D in the review")
        overlay = json.loads(d_overlay.read_text(encoding="utf-8"))
        validate_answers(overlay)
        if overlay["corpus_hash"] != raw["corpus_hash"] or set(overlay["results"]) != set(rows):
            raise RuntimeError("D overlay has a different corpus or question set")
        for qid, saved in rows.items():
            other = overlay["results"][qid]
            if (saved["question"] != other["question"] or
                    saved["source_case_ids"] != other["source_case_ids"] or
                    "D" not in other["answers"]):
                raise RuntimeError(f"D overlay does not match question {qid}")
    counts = {system: Counter() for system in systems}
    lines = [f"# {title}", "",
             "These are exact local model outputs from a development smoke run, not confirmed gold or automatic accuracy scores. Draft expected facts help a reader review the output. `Complete evidence` means the packed context contains one full draft evidence set; it does not establish that the answer used or cited that evidence correctly. The raw JSON contains exact chunk IDs, cited passages, model settings, and run IDs.", ""]
    if raw_path != RAW:
        lines += [f"**Run file:** `{raw_path.name}`; **graph hash:** `{raw['graph_hash']}`; **retrieval policy:** `{raw.get('graph_retrieval_policy')}`.", ""]
    if overlay is not None:
        lines += [f"**Latest D overlay:** `{d_overlay.name}`; **graph hash:** `{overlay['graph_hash']}`; **retrieval policy:** `{overlay.get('graph_retrieval_policy')}`. A–C remain from the base run; these are different development run versions, so this sheet is for answer inspection rather than a controlled head-to-head benchmark.", ""]
    for qid, saved in rows.items():
        draft = drafts[qid]
        target_docs = set(saved["source_case_ids"])
        gold_sets = [set(group) for group in draft["acceptable_evidence_sets"]]
        lines += [f"## {qid}", "", draft["question"], "",
                  "**Draft expected facts:** " + "; ".join(draft["expected_atomic_facts"]), "",
                  "**Required qualifications:** " + "; ".join(draft["required_qualifications"]), "",
                  "| System | Exact answer | Abstained | Target documents in context | Complete evidence in context | Citations |",
                  "|---|---|---:|---:|---:|---|"]
        for system in systems:
            answer = (overlay["results"][qid]["answers"]["D"]
                      if system == "D" and overlay is not None else saved["answers"][system])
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
    for system in systems:
        count = counts[system]
        lines.append(f"| {system} | {count['abstained']}/11 | {count['target_docs']}/11 | {count['complete_evidence']}/11 |")
    graph_status = (next(iter(overlay["results"].values()))["answers"]["D"]["graph_status"]
                    if overlay is not None else
                    next(iter(rows.values()))["answers"][systems[0]]["graph_status"])
    if graph_status == "author_reviewed":
        graph_note = "The graph used here is author-reviewed and already includes all eleven draft evidence sets as provenance anchors. "
    elif overlay is not None:
        graph_note = "The graph used for D here is provisional and already includes all eleven draft evidence sets as provenance anchors. "
    else:
        graph_note = "The graph used here is provisional and already includes all eleven draft evidence sets as provenance anchors. "
    lines += ["", graph_note +
              "This document is for manual answer and citation review; no system-level quality winner follows from this selected development set.", ""]
    return "\n".join(lines).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--input", type=Path, default=RAW)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--title", default="Eleven fact-described development questions — A–D answer review")
    parser.add_argument("--systems", choices=("ABCD", "D"), default="ABCD")
    parser.add_argument("--d-overlay", type=Path,
                        help="Use system D answers from a later run on the same corpus and questions")
    args = parser.parse_args()
    payload = generate(args.input, args.title, args.systems, args.d_overlay)
    if args.check:
        if not args.output.exists() or args.output.read_bytes() != payload:
            raise SystemExit("Answer review differs from raw runs or drafts")
    else:
        args.output.write_bytes(payload)
    print(json.dumps({"questions": 11, "systems": list(args.systems), "checked": args.check,
                      "path": str(args.output)}))
