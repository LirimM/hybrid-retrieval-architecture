"""Apply the thesis author's four-batch final-test decisions to the separate ledger."""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REVIEW = ROOT / "benchmark"
INPUTS = REVIEW / "review_inputs" / "final_test_author_2026-10-31"
NOTES = (
    INPUTS / "author_adjudication_batch1.md",
    INPUTS / "author_adjudication_batches_2_3_4.md",
)
LEDGER = REVIEW / "final_test_author_decisions.csv"
REGISTER = REVIEW / "final_test_candidate_register.json"
REVIEW_DATE = "2026-10-31"


def read_notes() -> dict[str, tuple[str, str, str | None]]:
    decisions: dict[str, tuple[str, str, str | None]] = {}
    for path in NOTES:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("| FT-B"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 3:
                raise ValueError(f"Unexpected review row in {path.name}: {line}")
            match = re.fullmatch(r"(FT-B[1-4]-\d{2})(?:\s*/\s*([A-Z0-9-]+))?", cells[0])
            if not match:
                raise ValueError(f"Unexpected slot/candidate in {path.name}: {cells[0]}")
            slot_id, candidate_id = match.groups()
            decision = cells[1].replace("*", "").strip().lower()
            if decision not in {"accept", "revise", "reject"}:
                raise ValueError(f"Invalid decision for {slot_id}: {decision}")
            if slot_id in decisions:
                raise ValueError(f"Duplicate decision for {slot_id}")
            decisions[slot_id] = decision, cells[2], candidate_id
    if len(decisions) != 80 or Counter(x[0] for x in decisions.values()) != {"accept": 65, "revise": 15}:
        raise ValueError("Review notes do not contain the expected 80 decisions")
    return decisions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--reopen-balanced-negatives", action="store_true",
                        help="Mark adapted Kosovo negative stems for author wording review")
    args = parser.parse_args()
    notes = read_notes()
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    base_hash = json.loads((REVIEW / "review_inputs" / "final_test_2026-10-31" /
                            "author_revision_overrides.json").read_text(encoding="utf-8"))[
                                "base_candidate_register_sha256"]
    final_review = json.loads((REVIEW / "review_inputs" / "final_test_author_2026-11-01" /
                               "negative_wording_adjudication.json").read_text(encoding="utf-8"))
    current_hash = register["candidate_register_sha256"]
    migrated = current_hash != base_hash
    finalized = current_hash not in {base_hash, final_review["previous_candidate_register_sha256"]}
    slots = {row["slot_id"]: row for row in register["slots"]}
    if finalized:
        assert all(slots[slot_id]["question"] == item["question"]
                   for slot_id, item in final_review["corrected"].items())
    with LEDGER.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = list(reader)
    expected_fields = ["slot_id", "candidate_id", "decision", "correction", "reviewed_on",
                       "candidate_register_sha256"]
    if fields != expected_fields or len(rows) != 80 or set(slots) != set(notes):
        raise ValueError("Ledger schema, row count, or note/register slot IDs differ")
    changed = False
    for row in rows:
        slot_id = row["slot_id"]
        decision, reason, noted_candidate = notes[slot_id]
        candidate_id = slots[slot_id]["candidate_id"]
        if (row["candidate_id"] != candidate_id or
                (noted_candidate is not None and noted_candidate != candidate_id) or
                row["candidate_register_sha256"] != register["candidate_register_sha256"]):
            raise ValueError(f"Candidate identity or fingerprint mismatch: {slot_id}")
        correction = reason if decision == "revise" else ""
        expected_decision = ("accept" if finalized else
                             decision if not migrated or candidate_id.startswith("NEG-K") else "accept")
        expected_date = (final_review["reviewed_on"] if finalized and candidate_id.startswith("NEG-K")
                         else REVIEW_DATE)
        expected = (expected_decision, correction, expected_date)
        present = (row["decision"], row["correction"], row["reviewed_on"])
        if present != expected:
            if (args.reopen_balanced_negatives and migrated and not finalized and candidate_id.startswith("NEG-K")
                    and present == ("accept", correction, REVIEW_DATE)):
                row["decision"] = "revise"
                changed = True
                continue
            if migrated:
                raise ValueError(f"Migrated author decision differs: {slot_id}")
            if present != ("pending", "", ""):
                raise ValueError(f"Existing author decision differs: {slot_id}")
            if args.check:
                raise ValueError(f"Unapplied author decision: {slot_id}")
            row["decision"], row["correction"], row["reviewed_on"] = expected
            changed = True
    if changed:
        temp = LEDGER.with_suffix(".csv.tmp")
        with temp.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=expected_fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp, LEDGER)
    print(f"Author notes: 65 accept, 15 revise; ledger migrated={migrated}; "
          f"final negative review={finalized}; changed={changed}; checked={args.check}")


if __name__ == "__main__":
    main()
