"""Close the explicitly approved final oracle batch without touching main results."""
from __future__ import annotations

import argparse
import copy
from collections import Counter
from pathlib import Path

from diagnostic_review import main_inputs, research_inputs
from evaluation_core import ROOT, canonical, sha
from exploratory_review import check_protected, load, write_json
from import_oracle_batch01 import STATE, atomic_state
from import_oracle_batch02 import annotations
from oracle_review_history import MUTABLE, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE, parse_worksheet, record_packet
from reconcile_oracle_batch02 import validate
from reconcile_oracle_batch03 import OUT as PROPOSALS

CLOSED = ORACLE / "closed_batches_v1/batch_03"
APPROVAL = "I approve the Oracle Batch 03 proposed changes, including the focused judgments. Import them, close oracle review, and compute the separate gold-context diagnostic while preserving the main results."


def stage():
    audit = load(PROPOSALS / "validation.json")
    check_review_snapshot(audit["protected_files_sha256"])
    for name, digest in audit["output_files_sha256"].items():
        if sha((PROPOSALS / name).read_bytes()) != digest:
            raise ValueError("Approved Batch 03 proposal changed")
    review = load(PROPOSALS / "reconciliation.json")
    if review["batch"] != "batch_03" or review["status"] != "pending_author_approval":
        raise ValueError("Unexpected proposal identity")
    for phase, name, key in (("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"), ("answers", "02_answer_worksheet_proposed.md", "proposed_answers")):
        if parse_worksheet((PROPOSALS / name).read_text(encoding="utf-8"), phase) != review[key]:
            raise ValueError("Worksheet and approved data differ")
    manifest = load(ORACLE / "_private/batch_03_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    actual = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, actual[p["question_id"]])
        if any(p[k] != v for k, v in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Saved generation/source binding changed")
    validate(gold, manifest, packets, review["proposed_contexts"], review["proposed_answers"])
    approval = {"schema": "oracle_batch_author_approval_v1", "batch": "batch_03", "basis": "explicit_user_instruction", "instruction": APPROVAL,
        "method": "source_based_proposals_accepted_by_author", "independent_annotation_pass": False, "focused_judgments_accepted": True,
        "approved_files_sha256": {n: sha((PROPOSALS / n).read_bytes()) for n in
            ("validation.json", "reconciliation.json", "approval_changes.md", "01_context_worksheet_proposed.md", "02_answer_worksheet_proposed.md")}}
    proof = {"batch": "batch_03", "approval_sha256": sha(canonical(approval)), "method": "source_based_proposals_accepted_by_author", "independent_annotation_pass": False}
    before = load(STATE)
    if (before["inventory_hash"] != gold.manifest["inventory_hash"] or before["scoring_units_hash"] != gold.units_hash
            or before["packet_inventory_sha256"] != sha((ORACLE / "_private/packets.json").read_bytes())):
        raise ValueError("Existing oracle state uses other inputs")
    if not {"batch_01", "batch_02"} <= before["closed_batches"].keys():
        raise ValueError("Prior oracle batches must already be closed")
    state = copy.deepcopy(before)
    entries = []
    for alias, p in packets.items():
        context, answer = annotations(gold, p, review["proposed_contexts"][alias], review["proposed_answers"][alias], proof)
        oid = p["oracle_id"]
        for phase, value in (("context_labels", context), ("answer_labels", answer)):
            old = state[phase][oid]
            if old["binding"] != p["binding"] or (old["status"] != "pending" and old != value):
                raise ValueError("Refusing to replace a different completed/bound judgment")
            state[phase][oid] = value
        entries.append({"alias": alias, "oracle_id": oid, "question_id": p["question_id"], "split": p["split"],
                        "answer_label_sha256": sha(canonical(answer)), "context_label_sha256": sha(canonical(context))})
    receipt = {"schema": "oracle_batch_closure_v1", "batch": "batch_03", "status": "closed", "approval": approval,
        "imported_answers": 31, "imported_contexts": 31, "material_claims": 91, "citation_groups": 91, "entries": entries,
        "main_results_changed": False, "native_oracle_templates_changed": False, "new_generations": 0}
    if "batch_03" in state["closed_batches"] and state["closed_batches"]["batch_03"] != receipt:
        raise ValueError("Existing batch closure differs")
    state["closed_batches"]["batch_03"] = receipt
    imported = {p["oracle_id"] for p in packets.values()}
    for phase in ("answer_labels", "context_labels"):
        if any(state[phase][oid] != old for oid, old in before[phase].items() if oid not in imported):
            raise ValueError("Prior accepted or reused oracle label changed")
        if Counter(x["status"] for x in state[phase].values()) != {"complete": 96}:
            raise ValueError("Oracle closure requires all 96 answer/context pairs")
    return state, receipt, audit


def copy_reuploads(folder):
    proof = {}
    original = load(ORACLE / "received_batch_03_v1/intake.json")["input_files_sha256"]
    for name, digest in original.items():
        source = folder / (Path(name).stem + " (1)" + Path(name).suffix)
        raw = source.read_bytes()
        if sha(raw) != digest:
            raise ValueError("New attachment differs from the reconciled input; do not silently replace approved judgments")
        target = CLOSED / "approval_attachments" / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != raw:
            raise ValueError("Approval attachment snapshot differs")
        target.write_bytes(raw)
        proof[source.name] = {"sha256": digest, "identical_to_reconciled_input": name}
    write_json(CLOSED / "attachment_comparison.json", proof, protect=True)


def run(apply=False, incoming=None):
    raw_before = STATE.read_bytes()
    already = "batch_03" in load(STATE)["closed_batches"] and (CLOSED / "validation.json").exists()
    state, receipt, audit = stage()
    if not apply:
        print("Validated approved Batch 03 import; no files changed")
        return
    if already:
        print("Verified closed oracle review; no files changed")
        return
    CLOSED.mkdir(parents=True, exist_ok=True)
    if incoming is not None:
        copy_reuploads(incoming)
    superseded = {}
    for name in sorted(MUTABLE):
        source = ROOT / name
        target = CLOSED / "before_state" / source.name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        digest = sha(target.read_bytes())
        if audit["protected_files_sha256"][name] != digest:
            raise ValueError("Pre-import checkpoint differs from approved proposal input")
        superseded[name] = {"sha256": digest, "snapshot": target.relative_to(ROOT).as_posix()}
    write_json(CLOSED / "author_approval.json", receipt["approval"], protect=True)
    if load(STATE) != state:
        atomic_state(state, raw_before)
    write_json(CLOSED / "closure.json", receipt, protect=True)
    current = {"schema": "oracle_review_current_status_v1", "closed_batches": sorted(state["closed_batches"]), "saved_answers": 96,
        "answers": {"complete": 96}, "contexts": {"complete": 96}, "remaining_batch_sizes": {}, "oracle_aggregate_published": False,
        "main_and_repeats": "complete_unchanged", "state_sha256": sha(STATE.read_bytes()), "next": "compute_separate_gold_context_diagnostic"}
    write_json(ORACLE / "current_status_v1.json", current)
    (ORACLE / "current_status_v1.md").write_text("\n".join([
        "# Current oracle review status", "", "**All 96/96 oracle answer/context pairs are adjudicated.** Batches 01, 02 and 03 are closed after explicit author approval. No further oracle review batch remains.", "",
        "The last batch admitted 31 pairs, 91 material claims and 91 citation groups/dispositions. Earlier labels and reused source verdicts are unchanged. Native templates and historical proposal/pre-import states are retained.", "",
        "The separate oracle metric export is the next authorized action. All original main-120, final-test and repeat results, source text, gold and generation locks remain unchanged. No new answer generation is needed.", "",
    ]), encoding="utf-8", newline="\n")
    (CLOSED / "closure.md").write_text("\n".join([
        "# Oracle Batch 03 — closed", "", "Explicit author approval admitted the final 31 context/answer pairs, including the focused judgments. The new attachments match the earlier supplied files byte-for-byte; their copies and comparison hashes are retained.", "",
        "Accepted [contexts](../../reconciliation_batch_03_v1/01_context_worksheet_proposed.md) and [answers/citations](../../reconciliation_batch_03_v1/02_answer_worksheet_proposed.md) are pinned by [approval](author_approval.json) and [closure](closure.json). Original proposal pending headers remain historical. The imported labels contain 91 material claims and 91 citation groups/dispositions.", "",
        "All 96 oracle pairs are now complete: 95 accepted reviews plus one previously fully reused pair. All four source-only donor verdicts, prior batch labels and original responses are unchanged. Historical 65-pair state/status snapshots are preserved in `before_state/`. These are accepted source-based proposals, not an independent annotation pass.", "",
        "The separate gold-context diagnostic may now be computed. It does not alter the main A-D results or add independent test questions.", "",
    ]), encoding="utf-8", newline="\n")
    preserved = {k: v for k, v in audit["protected_files_sha256"].items() if k not in MUTABLE}
    check_protected(preserved)
    if load(STATE) != state:
        raise ValueError("State changed before closure verification")
    write_json(CLOSED / "validation.json", {"status": "closed", "imported_answers": 31, "imported_contexts": 31,
        "remaining_oracle_pairs": 0, "new_generations": 0, "superseded_artifacts": superseded,
        "protected_files_sha256": preserved, "state_sha256": sha(STATE.read_bytes()),
        "closure_files_sha256": {p.relative_to(CLOSED).as_posix(): sha(p.read_bytes()) for p in sorted(CLOSED.rglob("*")) if p.is_file() and p.name != "validation.json"}})
    print("Closed Batch 03: all 96 oracle answer/context pairs adjudicated; main/repeat results unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply-approved", action="store_true")
    parser.add_argument("--approval-attachments-from", type=Path)
    args = parser.parse_args()
    run(args.apply_approved, args.approval_attachments_from)
