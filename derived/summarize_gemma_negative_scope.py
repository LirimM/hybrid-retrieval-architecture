"""Summarize focused correct abstention on the held-out negative questions."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE = ROOT / "benchmark/gemma_answer_review_batches_v1"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def proposal_status(row):
    batch = int(row["batch"][-2:])
    alias = row["alias"]
    if batch == 1:
        return "correct" if alias == "04.3" else "pending"
    if batch == 3:
        if alias in {"04.1", "04.2", "04.3"}:
            return "correct"
        if alias in {"03.3", "04.4"}:
            return "pending"
        return "incorrect"
    if batch not in {7, 8}:
        raise ValueError(f"Unexpected final-test negative batch {batch}")
    text = (BASE / row["batch"] / "worksheet_proposed.md").read_text(encoding="utf-8")
    pattern = r"^\| " + re.escape(row["question_id"]) + r" \| " + re.escape(alias) + r" \|"
    matches = [line for line in text.splitlines() if re.match(pattern, line)]
    if len(matches) != 1:
        raise ValueError(f"Missing unique negative proposal {row['question_id']}/{alias}")
    cells = [cell.strip() for cell in matches[0].strip("|").split("|")]
    return cells[3].split("/")[-1].strip()


def main():
    rows = read(BASE / "normalized_answer_level_assessments.json")
    selection = set(read(BASE / "stratified_60_screen_selection.json")["question_ids"])
    output = {"schema": "gemma_focused_negative_scope_v1",
              "policy": "Unscoped model-knowledge abstentions are incorrect under the indexed-source-scope Q1; see focused_sensitivity_adjudication.md",
              "responses": []}
    for row in rows:
        if row["question_id"].startswith("FT-") and not row["answerable"]:
            original = proposal_status(row)
            resolved = "incorrect" if original == "pending" else original
            output["responses"].append({"question_id": row["question_id"],
                                        "alias": row["alias"], "system": row["system"],
                                        "original": original, "resolved": resolved,
                                        "correct_abstention": int(resolved == "correct"),
                                        "in_60_screen": row["question_id"] in selection})
    if len(output["responses"]) != 64:
        raise ValueError("Expected 16 final-test negatives × four systems")
    totals = defaultdict(lambda: {"full_80": 0, "screen_60": 0})
    for row in output["responses"]:
        totals[row["system"]]["full_80"] += row["correct_abstention"]
        if row["in_60_screen"]:
            totals[row["system"]]["screen_60"] += row["correct_abstention"]
    output["totals"] = dict(sorted(totals.items()))
    (BASE / "focused_negative_scope_counts.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output["totals"], indent=2))


if __name__ == "__main__":
    main()
