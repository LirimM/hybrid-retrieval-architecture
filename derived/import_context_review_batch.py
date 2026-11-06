"""Validate and import an author-approved blinded context worksheet."""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path

from evaluation_core import BENCH, Gold, binding, canonical, load, semantic, sha
from prepare_context_review_batch import BATCH_NUMBERS, BATCH_ROOT, REVIEW, protect_write


def worksheet_rows(text):
    if "\n## Full proposed worksheet\n" in text:
        text = text.split("\n## Full proposed worksheet\n", 1)[1]
    rows = {}
    question = alias = None
    for line in text.splitlines():
        q = re.fullmatch(r"#{2,3} (?:Question \d+ · )?(FT-B\d+-\d+)", line)
        c = re.fullmatch(r"#{3,4} Context (\d+\.\d+)", line)
        if q:
            question, alias = q[1], None
        elif c:
            alias = c[1]
        elif re.match(r"^\|\s*[FQ]\d+[a-z]?\s*\|", line):
            unit, label, refs, reason = (s.strip().replace(r"\|", "|")
                                         for s in re.split(r"(?<!\\)\|", line.strip().strip("|")))
            key = (alias, unit)
            if question is None or alias is None or key in rows:
                raise ValueError(f"Duplicate or unassigned worksheet row: {key}")
            refs = [ref.strip() for ref in refs.split(",")] if refs else []
            rows[key] = (question, {"label": label, "reason": reason, "evidence_labels": refs})
    return rows


def replace_labels(path, before, value):
    data = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".context_labels_", suffix=".tmp",
                                     delete=False, mode="w", encoding="utf-8", newline="\n") as file:
        temp = Path(file.name)
        file.write(data)
    try:
        if path.read_bytes() != before:
            raise ValueError("Context label file changed during validation; retry from the saved state")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCH_NUMBERS, required=True)
    parser.add_argument("--worksheet", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Write only after the author approves the worksheet")
    args = parser.parse_args()
    batch = BATCH_ROOT / f"batch_{args.batch}"
    manifest_path = batch / "batch_manifest.json"
    manifest = load(manifest_path)
    worksheet = args.worksheet.read_bytes()
    rows = worksheet_rows(worksheet.decode("utf-8-sig").replace("\r\n", "\n"))
    targets = {(alias, unit) for alias, entry in manifest["contexts"].items()
               for unit in entry["facts"] + entry["qualifications"]}
    if set(rows) != targets or manifest["batch_id"] != batch.name:
        raise ValueError("Worksheet must contain exactly the named batch rows")

    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    export = BENCH / "final_experiment_v1"
    archive = (export / "main.json.gz").read_bytes()
    if sha(archive) != load(export / "manifest.json")["bundles"]["main"]["archive_sha256"]:
        raise ValueError("Main run archive hash differs")
    bundle = json.loads(gzip.decompress(archive))
    subset = {**bundle, "records": [r for r in bundle["records"]
                                   if gold.questions[r["question_id"]]["split"] == "final_test"]}
    if (manifest["bundle_hash"] != sha(canonical(subset)) or
            manifest["inventory_hash"] != gold.manifest["inventory_hash"] or
            manifest["scoring_units_hash"] != gold.units_hash or
            manifest["context_packets_sha256"] != sha((REVIEW / "context_packets.json").read_bytes())):
        raise ValueError("Batch is bound to different frozen inputs")
    records = {"S" + binding(gold, r)[:16]: r for r in subset["records"]}
    path = REVIEW / "context_labels.json"
    before = path.read_bytes()
    labels = json.loads(before)
    staged, outcomes, counts = {}, {}, Counter()
    for alias, entry in manifest["contexts"].items():
        sample = entry["sample_id"]
        record = records[sample]
        current = labels[sample]
        trace = record["run"]["evidence_trace"]["stages"]["final_context"]
        if (record["question_id"] != entry["question_id"] or
                record["run"]["system"] not in {"B", "C", "D"} or
                binding(gold, record) != current["binding"] or current["binding"] != entry["binding"] or
                entry["supplied_evidence_labels"] != [f"E{i}" for i in range(1, len(trace) + 1)] or
                set(current["facts"]) != set(entry["facts"]) or
                set(current["qualifications"]) != set(entry["qualifications"])):
            raise ValueError(f"Incorrect run or label binding for context {alias}")
        annotation = {"binding": entry["binding"], "status": "complete", "origin": "human"}
        for group in ("facts", "qualifications"):
            annotation[group] = {}
            for unit in entry[group]:
                question, decision = rows[(alias, unit)]
                refs = decision["evidence_labels"]
                if question != entry["question_id"] or len(refs) != len(set(refs)):
                    raise ValueError(f"Incorrect question or duplicate passage in {alias} {unit}")
                annotation[group][unit] = decision
                counts[decision["label"]] += 1
        scored = semantic(gold, record, context=annotation)
        if current["status"] != "pending" and current != annotation:
            raise ValueError(f"Refusing to overwrite existing judgment for {alias}")
        staged[sample] = annotation
        outcomes[alias] = bool(scored["context_sufficient"])
    if len(staged) != len(manifest["contexts"]):
        raise ValueError("Duplicate batch sample")
    receipt = {"schema": "context_review_import_v1", "batch_id": batch.name, "status": "complete",
               "origin": "author_adjudicated", "worksheet": args.worksheet.name,
               "worksheet_sha256": sha(worksheet), "batch_manifest_sha256": sha(manifest_path.read_bytes()),
               "imported_labels_sha256": sha(canonical(staged)), "bundle_hash": manifest["bundle_hash"],
               "decisions": dict(sorted(counts.items())), "contexts": len(staged),
               "sufficient_contexts": sum(outcomes.values()), "context_sufficient": outcomes}
    receipt_text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    receipt_path = batch / "import_receipt.json"
    if args.apply:
        if receipt_path.exists() and receipt_path.read_text(encoding="utf-8") != receipt_text:
            raise ValueError("Existing import receipt differs")
        if any(labels[sample] != label for sample, label in staged.items()):
            replace_labels(path, before, {**labels, **staged})
        protect_write(receipt_path, receipt_text)
    print(f"{'Imported' if args.apply else 'Validated'} {len(rows)} decisions, {len(staged)} contexts, "
          f"{sum(outcomes.values())} sufficient.")


if __name__ == "__main__":
    main()
