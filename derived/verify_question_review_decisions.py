"""Check the 40-question review ledger without treating revisions as gold approval."""
from __future__ import annotations

import csv
import json
from collections import Counter

from candidate_pipeline import HERE

FOLDER = HERE / "benchmark"


def check() -> dict:
    expected = {q["id"] for name in ("pilot_question_drafts.json",
                                      "development_question_drafts.json")
                for q in json.loads((FOLDER / name).read_text(encoding="utf-8"))["questions"]}
    with (FOLDER / "question_review_decisions.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["question_id", "decision", "comment"]:
            raise RuntimeError("Question review ledger schema differs")
        rows = list(reader)
    if len(rows) != 40 or {row["question_id"] for row in rows} != expected:
        raise RuntimeError("Question review ledger does not match all 40 drafts")
    counts = Counter()
    for row in rows:
        decision = row["decision"]
        if decision not in {"pending", "accept", "revise", "reject"}:
            raise RuntimeError(f"Invalid review decision: {row['question_id']}")
        if decision != "pending" and not row["comment"].strip():
            raise RuntimeError(f"Completed review lacks a reason: {row['question_id']}")
        counts[decision] += 1
    return {"questions": 40, **{name: counts[name] for name in
                              ("pending", "accept", "revise", "reject")},
            "gold_frozen": False}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
