"""Summarize proposed Gemma fact labels without claiming full answer review."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from evaluation_core import binding
from prepare_context_review_batch import Gold


ROOT = Path(__file__).resolve().parent
BASE = ROOT / "benchmark/gemma_answer_review_batches_v1"
EXPERIMENT = ROOT / "artifacts/candidate/experiments/gemma_e2b_local_qwen_mode_main_20261221"
REVIEW = EXPERIMENT / "review"
GOLD = Gold(units_path=ROOT / "benchmark/final_test_atomic_units_v2.approved.json")
LABELS = ("correct", "missing", "contradicted", "pending")
GROUP_SIZES_08 = {
    "FT-B1-12": (4, 3),
    "FT-B1-15": (7,),
    "FT-B2-09": (7,),
    "FT-B2-10": (7,),
    "FT-B2-08": (3, 5, 1),
    "FT-B3-08": (4, 3, 2),
    "FT-B1-13": (4, 7),
}
FOCUSED_FACT_RESOLUTIONS = {
    ("FT-B4-01", "01.2", "F1"): "missing",
    ("FT-B4-09", "04.2", "F2"): "correct",
    ("FT-B1-10", "06.3", "F2"): "missing",
}


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def labeled_facts(cell: str, expected: int):
    if expected == 0:
        return []
    if cell.strip().lower() == "all missing":
        return ["missing"] * expected
    groups = re.split(r"\s*;\s*", cell)
    if re.search(r"\bF\d+\b", cell):
        result = ["pending"] * expected
        for group in groups:
            units = [int(number) - 1 for number in re.findall(r"\bF(\d+)\b", group)]
            labels = re.findall(r"\b(?:correct|missing|contradicted|pending)\b", group)
            if units and labels:
                for unit in units:
                    result[unit] = labels[-1]
        return result
    tokens = re.findall(r"\b(?:correct|missing|contradicted|pending|C|M|X)\b", cell)
    aliases = {"C": "correct", "M": "missing", "X": "contradicted"}
    result = [aliases.get(token, token) for token in tokens]
    if len(result) != expected:
        raise ValueError(f"Expected {expected} facts, found {result} in {cell!r}")
    return result


def main():
    packets = {p["sample_id"]: p for p in read(REVIEW / "answer_packets.json")}
    system_by_sample = {}
    for record in read(EXPERIMENT / "run/responses.json")["records"]:
        system_by_sample["S" + binding(GOLD, record)[:16]] = record["run"]["system"]
    if len(system_by_sample) != 480:
        raise ValueError("Expected 480 bound run responses")
    normalized = []
    for batch_number in range(1, 11):
        batch = f"batch_{batch_number:02}"
        mapping = read(REVIEW / "batches" / batch / "mapping_private.json")
        aliases = {alias: (qid, value["sample_id"])
                   for qid, entries in mapping.items() for alias, value in entries.items()}
        rows = {}
        for line in (BASE / batch / "worksheet_proposed.md").read_text(encoding="utf-8").splitlines():
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            for cell_index in (0, 1):
                if cell_index < len(cells) and cells[cell_index] in aliases:
                    alias = cells[cell_index]
                    if alias in rows:
                        raise ValueError(f"Duplicate proposal alias {batch}/{alias}")
                    rows[alias] = cells
                    break
        if set(rows) != set(aliases):
            raise ValueError(f"Proposal alias mismatch in {batch}: {set(rows) ^ set(aliases)}")
        for alias, (qid, sample_id) in aliases.items():
            packet = packets[sample_id]
            count = len(packet["atomic_facts"])
            cells = rows[alias]
            if batch_number <= 7:
                fact_cells = [cells[1]] if count else []
            elif batch_number == 8:
                sizes = GROUP_SIZES_08.get(qid, ())
                if count and sum(sizes) != count:
                    raise ValueError(f"Fact group lengths for {qid}")
                fact_cells = cells[1:1 + len(sizes)] if count else []
            else:
                fact_cells = [cells[2]] if count else []
            if batch_number == 8:
                fact_labels = [label for cell, size in zip(fact_cells, GROUP_SIZES_08.get(qid, ()))
                               for label in labeled_facts(cell, size)]
            else:
                fact_labels = labeled_facts(fact_cells[0], count) if count else []
            if len(fact_labels) != count:
                raise ValueError(f"Fact count mismatch {batch}/{alias}")
            for index, fact in enumerate(packet["atomic_facts"]):
                resolution = FOCUSED_FACT_RESOLUTIONS.get((qid, alias, fact["fact_id"]))
                if resolution is not None:
                    if fact_labels[index] != "pending":
                        raise ValueError(f"Focused resolution no longer applies: {qid}/{alias}")
                    fact_labels[index] = resolution
            normalized.append({"batch": batch, "question_id": qid, "alias": alias,
                               "sample_id": sample_id, "system": system_by_sample[sample_id],
                               "answerable": packet["answerable"], "fact_labels": fact_labels,
                               "provenance": "author_approved_answer_level" if batch_number <= 6
                               else "assistant_auto_approved_answer_level"})
    if len(normalized) != 480:
        raise ValueError("Expected all 480 answer-level proposals")
    output = BASE / "normalized_answer_level_assessments.json"
    output.write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8")

    groups = defaultdict(list)
    for row in normalized:
        if row["question_id"].startswith("FT-") and row["answerable"]:
            groups[row["system"]].append(row)
    summary = {}
    for system, rows in sorted(groups.items()):
        if len(rows) != 64:
            raise ValueError(f"Expected 64 final-test answerable rows for {system}")
        lower = sum(sum(x == "correct" for x in row["fact_labels"]) / len(row["fact_labels"])
                    for row in rows) / len(rows)
        upper = sum(sum(x in {"correct", "pending"} for x in row["fact_labels"]) / len(row["fact_labels"])
                    for row in rows) / len(rows)
        summary[system] = {"n_questions": len(rows), "fact_recall_lower": lower,
                           "fact_recall_upper": upper,
                           "pending_fact_labels": sum(x == "pending" for row in rows for x in row["fact_labels"])}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
