"""Validate and import approved final-test answer and citation labels."""
from __future__ import annotations

import argparse
import json

from evaluation_core import binding, canonical, semantic, sha
from import_context_review_batch import replace_labels
from prepare_answer_review_batch import BATCH_NUMBERS, BATCH_ROOT, BENCH, REVIEW, Gold, load, load_final_bundle, protect_write


def review_text_hash(path):
    return sha(path.read_text(encoding="utf-8").encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCH_NUMBERS, required=True)
    parser.add_argument("--apply", action="store_true", help="Import after the author approves the proposal")
    args = parser.parse_args()
    batch = BATCH_ROOT / f"batch_{args.batch}"
    manifest_path = batch / "batch_manifest.json"
    manifest = load(manifest_path)
    proposal = load(batch / "labels_proposed.json")
    manifest_hash = review_text_hash(manifest_path)
    worksheet_hash = review_text_hash(batch / "worksheet_proposed.md")
    if (manifest["schema"] != "blinded_answer_review_batch_v1" or manifest["batch_id"] != batch.name or
            proposal["schema"] != "blinded_answer_review_proposal_v1" or
            proposal["batch_manifest_sha256"] != manifest_hash or proposal["worksheet_sha256"] != worksheet_hash or
            set(proposal["responses"]) != set(manifest["responses"])):
        raise ValueError("Proposal does not match the batch manifest or reviewed worksheet")

    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    bundle = load_final_bundle(gold)
    if (manifest["bundle_hash"] != sha(canonical(bundle)) or
            manifest["inventory_hash"] != gold.manifest["inventory_hash"] or
            manifest["scoring_units_hash"] != gold.units_hash):
        raise ValueError("Batch is bound to different frozen inputs")
    wanted = {entry["binding"] for entry in manifest["responses"].values()}
    records = {}
    for record in bundle["records"]:
        if record["question_id"] in manifest["questions"]:
            digest = binding(gold, record)
            if digest in wanted:
                records["S" + digest[:16]] = record
    if len(records) != len(manifest["responses"]):
        raise ValueError("Batch contains missing or duplicate response bindings")

    path = REVIEW / "answer_labels.json"
    before = path.read_bytes()
    labels = json.loads(before)
    staged = {}
    claims = citations = 0
    for alias, entry in manifest["responses"].items():
        sample = entry["sample_id"]
        record = records[sample]
        current = labels[sample]
        review = proposal["responses"][alias]
        if (entry["question_id"] != record["question_id"] or binding(gold, record) != entry["binding"] or
                current["binding"] != entry["binding"] or review["binding"] != entry["binding"] or
                review["origin"] != "proposal" or review["status"] != "pending"):
            raise ValueError(f"Invalid proposal binding or status for response {alias}")
        approved = {**review, "status": "complete", "origin": "human"}
        score = semantic(gold, record, review=approved)
        if current["status"] != "pending" and current != approved:
            raise ValueError(f"Refusing to overwrite existing judgment for {alias}")
        staged[sample] = approved
        claims += score["counts"]["claims"]
        citations += score["counts"]["citation_groups"]
    if len(staged) != len(records):
        raise ValueError("Batch contains duplicate samples")

    receipt = {"schema": "answer_review_import_v1", "batch_id": batch.name, "status": "complete",
               "origin": "author_adjudicated", "bundle_hash": manifest["bundle_hash"],
               "batch_manifest_sha256": manifest_hash, "worksheet_sha256": worksheet_hash,
               "proposal_hash": sha(canonical(proposal)), "imported_labels_sha256": sha(canonical(staged)),
               "responses": len(staged), "material_claims": claims, "citation_groups": citations}
    receipt_path = batch / "import_receipt.json"
    receipt_text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    if args.apply:
        if receipt_path.exists() and receipt_path.read_text(encoding="utf-8") != receipt_text:
            raise ValueError("Existing import receipt differs")
        if any(labels[sample] != value for sample, value in staged.items()):
            replace_labels(path, before, {**labels, **staged})
        protect_write(receipt_path, receipt_text)
    print(f"{'Imported' if args.apply else 'Validated'} {len(staged)} responses, {claims} claims, {citations} citation groups.")


if __name__ == "__main__":
    main()
