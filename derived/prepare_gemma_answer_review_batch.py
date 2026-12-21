"""Prepare a blinded, local Gemma answer-review packet from frozen results."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPERIMENT = ROOT / "artifacts/candidate/experiments/gemma_e2b_local_qwen_mode_main_20261221"
REVIEW = EXPERIMENT / "review"
PUBLIC = ROOT / "benchmark/gemma_answer_review_batches_v1"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def quote(lines: list[str], value: str):
    if value is None:
        lines.append("> No reference answer is provided for this corpus-relative negative question.")
        lines.append("")
        return
    lines.extend(f"> {line}" if line else ">" for line in value.splitlines())
    lines.append("")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--questions", type=int, default=12)
    parser.add_argument("--group", choices=["final", "exploratory"], default="final")
    args = parser.parse_args()
    batch_name = f"batch_{args.batch:02}"
    public_dir = PUBLIC / batch_name
    private_dir = REVIEW / "batches" / batch_name
    if public_dir.exists() or private_dir.exists():
        raise SystemExit(f"Refusing to overwrite {batch_name}")

    units = read(ROOT / "benchmark/final_test_atomic_units_v2.approved.json")
    records = read(EXPERIMENT / "run/responses.json")["records"]
    text_to_id = {v["question"]: key for key, v in units["questions"].items()}
    text_to_id.update({r["run"]["question"]: r["question_id"] for r in records})
    used = set()
    for mapping_path in (REVIEW / "batches").glob("batch_*/mapping_private.json"):
        used.update(read(mapping_path))
    eligible = [(qid, value) for qid, value in units["questions"].items() if qid not in used]
    eligible.sort(key=lambda item: (len(item[1]["atomic_facts"]), item[0]))
    if args.group == "exploratory":
        final_ids = set(units["questions"]) | set(units["negative_question_ids"])
        exploratory = {r["question_id"] for r in records if r["question_id"] not in final_ids}
        chosen = sorted(exploratory - used)[:args.questions]
    elif args.batch >= 7:
        negative = sorted(qid for qid in units["negative_question_ids"] if qid not in used)
        negative_count = max(args.questions - len(eligible),
                             min((args.questions + 1) // 2, len(negative)))
        chosen = [qid for qid, _ in eligible[:args.questions - negative_count]]
        chosen += negative[:negative_count]
    else:
        chosen = [qid for qid, _ in eligible[:args.questions]]
    if len(chosen) != args.questions:
        raise SystemExit("Not enough unused questions in selected group")

    packets = {qid: [] for qid in chosen}
    for packet in read(REVIEW / "answer_packets.json"):
        qid = text_to_id.get(packet["question"])
        if qid in packets:
            packets[qid].append(packet)
    if any(len(group) != 4 for group in packets.values()):
        raise SystemExit("A selected question does not have four answer packets")

    public_dir.mkdir(parents=True)
    private_dir.mkdir(parents=True)
    mapping = {}
    group_label = "pilot/development" if args.group == "exploratory" else "final-test"
    worksheet = [f"# Gemma answer review · Batch {args.batch:02} ({args.questions} {group_label} questions)", "",
                 "Assistant labels are proposed separately; this sheet records author corrections.", ""]
    index = [f"# Gemma batch {args.batch:02} — author review", "",
             f"{args.questions} {group_label} questions; four blinded answers per question.",
             "Review the answer-level proposal alongside these reading parts.", ""]
    for number, qid in enumerate(chosen, 1):
        ordered = sorted(packets[qid], key=lambda p: p["sample_id"])
        mapping[qid] = {}
        part = [f"# Question {number:02} · {qid}", "", ordered[0]["question"], "",
                f"**Answerable:** {ordered[0]['answerable']}", "", "## Required facts", ""]
        part.extend(f"- {f['fact_id']}: {f['text']}" for f in ordered[0]["atomic_facts"])
        part.extend(["", "## Qualifications", ""])
        part.extend(f"- {key}: {value}" for key, value in ordered[0]["qualifications"].items())
        part.extend(["", "## Approved reference", ""])
        quote(part, ordered[0]["approved_reference"])
        part.extend(["## Source excerpts", ""])
        for source in ordered[0]["source_reference_sets"]:
            for span in source["spans"]:
                part.extend([f"### {source['set_id']}: {span['doc_id']} · {span['start']}–{span['end']}", ""])
                quote(part, span["text"])
        for answer_number, packet in enumerate(ordered, 1):
            alias = f"{number:02}.{answer_number}"
            mapping[qid][alias] = {"sample_id": packet["sample_id"]}
            part.extend([f"## Response {alias}", ""])
            quote(part, packet["answer"])
            part.extend(["**Emitted citations:** " + (", ".join(packet["emitted_citations"]) or "none"),
                         "", "### Supplied evidence", ""])
            for evidence in packet["supplied_evidence"]:
                part.extend([f"#### {evidence['label']} · {evidence['doc_id']}", ""])
                quote(part, evidence["text"])
            worksheet.extend([f"## Response {alias} · {qid}", "",
                              "| Item | Label | Reason |", "|---|---|---|"])
            worksheet.extend(f"| {fact['fact_id']} | pending |  |" for fact in packet["atomic_facts"])
            worksheet.extend(f"| {key} | pending |  |" for key in packet["qualifications"])
            worksheet.append("| Answer behavior | pending |  |")
            if not packet["answerable"]:
                worksheet.append("| Negative scope | pending |  |")
            worksheet.extend(["| Claim inventory complete | pending |  |", "",
                              "| Claim ID | Exact quote | Claim | Source correctness | Source references | Grounding | Evidence labels | Reason |",
                              "|---|---|---|---|---|---|---|---|",
                              "| C1 |  |  | pending |  | pending |  |  |", "",
                              "| Claim ID or unassigned | Citations | Support | Reason |",
                              "|---|---|---|---|", "|  |  | pending |  |", ""])
        (public_dir / f"responses_part_{number:02}.md").write_text("\n".join(part), encoding="utf-8")
        index.append(f"{number}. [{qid}](responses_part_{number:02}.md)")
    index.extend(["", "The private system mapping is withheld during review. Exact claim and citation",
                  "judgments must be approved before labels enter the evaluator.", ""])
    (public_dir / "README.md").write_text("\n".join(index), encoding="utf-8")
    (public_dir / "worksheet.md").write_text("\n".join(worksheet), encoding="utf-8")
    (private_dir / "mapping_private.json").write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {batch_name}: {len(chosen)} questions, {4 * len(chosen)} answers")


if __name__ == "__main__":
    main()
