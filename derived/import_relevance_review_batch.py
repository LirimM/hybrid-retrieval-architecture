"""Validate pooled-relevance worksheets; import only after explicit approval."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from evaluation_core import canonical, load, sha
from import_context_review_batch import replace_labels
from prepare_context_review_batch import protect_write
from prepare_relevance_review_batch import (BATCH_NUMBERS, BATCH_ROOT, GUIDE, REVIEW,
                                            batch_manifest, load_inputs, render_batch)


def worksheet_rows(text):
    rows = {}
    question = None
    number = None
    for line in text.replace("\r\n", "\n").splitlines():
        heading = re.fullmatch(r"## Question (\d{2}) · (FT-B\d+-\d+)", line)
        if heading:
            number, question = heading.groups()
        elif re.match(r"^\|\s*\d{2}\.P\d+", line):
            fields = [s.strip().replace(r"\|", "|").replace("<br>", "\n")
                      for s in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if len(fields) != 3:
                raise ValueError("Expected Passage, Grade and Reason columns")
            alias, raw, reason = fields
            if (not re.fullmatch(r"\d{2}\.P\d{2}", alias) or alias in rows or
                    question is None or alias[:2] != number):
                raise ValueError(f"Duplicate, misplaced or invalid passage alias: {alias}")
            if raw not in {"0", "1", "2"} or not reason.strip():
                raise ValueError(f"Resolve grade 0/1/2 and provide a reason for {alias}")
            rows[alias] = {"question_id": question, "grade": int(raw), "reason": reason}
    return rows


def stage_judgments(manifest, rows, labels):
    if set(rows) != set(manifest["passages"]):
        raise ValueError("Worksheet must contain exactly this batch's passage aliases")
    staged = {}
    for qid, question in manifest["questions"].items():
        current = labels[qid]
        if current["pool_hash"] != question["pool_hash"] or current["origin"] != "human":
            raise ValueError("Question pool binding changed")
        staged[qid] = {**current, "grades": dict(current["grades"])}
    for alias, entry in manifest["passages"].items():
        decision = rows[alias]
        if (decision["question_id"] != entry["question_id"] or type(decision["grade"]) is not int or
                decision["grade"] not in (0, 1, 2) or not decision["reason"].strip()):
            raise ValueError(f"Incorrect question/grade/reason for {alias}")
        qid, pid = entry["question_id"], entry["passage_id"]
        old = labels[qid]["grades"][pid]
        value = {"grade": decision["grade"], "reason": decision["reason"]}
        if old["grade"] is not None and old != value:
            raise ValueError(f"Refusing to overwrite an existing judgment for {alias}")
        staged[qid]["grades"][pid] = value
    for qid, value in staged.items():
        expected = {v["passage_id"] for v in manifest["passages"].values() if v["question_id"] == qid}
        if set(value["grades"]) != expected or any(v["grade"] is None for v in value["grades"].values()):
            raise ValueError("Each imported question needs its entire pool adjudicated")
    return staged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCH_NUMBERS, required=True)
    parser.add_argument("--worksheet", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Use only after the author approves the judgments")
    args = parser.parse_args()
    batch = BATCH_ROOT / f"batch_{args.batch}"
    manifest = load(batch / "batch_manifest.json")
    gold, packets, validated_labels, inputs = load_inputs()
    if manifest != batch_manifest(gold, packets, inputs, args.batch):
        raise ValueError("Batch differs from its locked runs, questions, sources or shuffle")
    if (BATCH_ROOT / "review_guide.md").read_text(encoding="utf-8") != GUIDE:
        raise ValueError("The bound relevance review rubric changed")
    for name, expected in render_batch(gold, packets, manifest).items():
        if name.startswith("passages_part_") and (batch / name).read_text(encoding="utf-8") != expected:
            raise ValueError(f"The bound reading material changed: {name}")
    text = args.worksheet.read_text(encoding="utf-8-sig")
    rows = worksheet_rows(text)
    path = REVIEW / "relevance_labels.json"
    before = path.read_bytes()
    labels = json.loads(before)
    if labels != validated_labels:
        raise ValueError("Relevance labels changed during source validation; retry from the saved state")
    staged = stage_judgments(manifest, rows, labels)
    receipt = {"schema": "pooled_relevance_import_v1", "batch_id": manifest["batch_id"],
               "status": "complete", "origin": "author_adjudicated", "split": "final_test", "run": "main",
               "bundle_hash": inputs["bundle_hash"], "inventory_hash": inputs["inventory_hash"],
               "batch_manifest_sha256": sha(canonical(manifest)), "worksheet_sha256": sha(text.encode()),
               "questions": len(staged), "passages": len(rows),
               "imported_labels_sha256": sha(canonical(staged))}
    receipt_path = batch / "import_receipt.json"
    receipt_text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    if args.apply:
        if receipt_path.exists() and receipt_path.read_text(encoding="utf-8") != receipt_text:
            raise ValueError("Existing import receipt differs")
        if any(labels[qid] != value for qid, value in staged.items()):
            replace_labels(path, before, {**labels, **staged})
        protect_write(receipt_path, receipt_text)
    print(f"{'Imported' if args.apply else 'Validated'} {len(staged)} complete pools, {len(rows)} relevance judgments.")


if __name__ == "__main__":
    main()
