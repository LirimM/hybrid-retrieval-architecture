"""Close explicitly approved Oracle Batch 02; preserve all prior checkpoints."""
from __future__ import annotations

import argparse
import copy
from collections import Counter
from pathlib import Path

from diagnostic_review import main_inputs, research_inputs
from evaluation_core import ROOT, canonical, sha
from exploratory_review import check_protected, load, write_json
from import_exploratory_review import refs, source_refs
from import_oracle_batch01 import STATE, atomic_state
from oracle_review_history import MUTABLE, check_review_snapshot
from prepare_oracle_review import OUT as ORACLE, parse_worksheet, record_packet
from reconcile_oracle_batch02 import OUT as PROPOSALS, references, validate

CLOSED = ORACLE / "closed_batches_v1/batch_02"
INTAKE = ORACLE / "received_batch_03_v1"
APPROVAL = "I approve the Oracle Batch 02 proposed changes, including the 26.1 context judgment. Close 02 and move to batch 03"


def annotations(gold, packet, context, answer, proof):
    a = {"binding": packet["binding"], "status": "complete", "origin": "human", "approval_provenance": proof,
         "facts": {}, "qualifications": {}, "answer_behavior": answer["summary"]["Answer behavior"][0],
         "negative_scope": "not_applicable", "claim_inventory_complete": True, "claims": [], "unassigned_citations": []}
    c = {"binding": packet["binding"], "status": "complete", "origin": "human", "approval_provenance": proof,
         "facts": {}, "qualifications": {}}
    facts = {f"F{i}": f["fact_id"] for i, f in enumerate(packet["atomic_facts"], 1)}
    for alias, unit in [*facts.items(), *((q, q) for q in packet["qualifications"])]:
        dest = "facts" if alias in facts else "qualifications"
        label, why = answer["summary"][alias]
        a[dest][unit] = {"label": label, "reason": why}
        label, witnesses, why = context["summary"][alias]
        c[dest][unit] = {"label": label, "reason": why, "evidence_labels": refs(witnesses)}
    evidence = {e["label"]: e for e in packet["supplied_evidence"]}
    for cid, quote, text, correctness, sources, grounding, witnesses, why in answer["claims"]:
        a["claims"].append({"claim_id": cid, "answer_quote": quote.replace(r"\n", "\n"), "text": text,
                            "correctness": correctness, "source_spans": source_refs(gold, sources, references(packet), evidence),
                            "grounding": grounding, "evidence_labels": refs(witnesses), "reason": why, "citation_groups": []})
    claims = {x["claim_id"]: x for x in a["claims"]}
    for cid, labels, support, why in answer["citations"]:
        if cid == "unassigned":
            a["unassigned_citations"].extend({"label": x, "reason": why} for x in refs(labels))
        else:
            claims[cid]["citation_groups"].append({"labels": refs(labels), "support": support, "reason": why})
    return c, a


def stage():
    audit = load(PROPOSALS / "validation.json")
    check_review_snapshot(audit["protected_files_sha256"])
    for name, digest in audit["output_files_sha256"].items():
        if sha((PROPOSALS / name).read_bytes()) != digest:
            raise ValueError("Approved proposal changed")
    review = load(PROPOSALS / "reconciliation.json")
    if review["batch"] != "batch_02" or review["status"] != "pending_author_approval":
        raise ValueError("Unexpected proposal identity")
    for phase, filename, key in (("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"),
                                 ("answers", "02_answer_worksheet_proposed.md", "proposed_answers")):
        if parse_worksheet((PROPOSALS / filename).read_text(encoding="utf-8"), phase) != review[key]:
            raise ValueError("Worksheet differs from approved machine-readable proposal")
    manifest = load(ORACLE / "_private/batch_02_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    records = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, records[p["question_id"]])
        if any(p[k] != v for k, v in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Saved oracle binding changed")
    validate(gold, manifest, packets, review["proposed_contexts"], review["proposed_answers"])
    approval = {"schema": "oracle_batch_author_approval_v1", "batch": "batch_02", "basis": "explicit_user_instruction",
                "instruction": APPROVAL, "method": "source_based_proposals_accepted_by_author", "independent_annotation_pass": False,
                "focused_26_1_context_judgment_accepted": True,
                "approved_files_sha256": {n: sha((PROPOSALS / n).read_bytes()) for n in
                    ("validation.json", "reconciliation.json", "approval_changes.md", "01_context_worksheet_proposed.md", "02_answer_worksheet_proposed.md")}}
    proof = {"batch": "batch_02", "approval_sha256": sha(canonical(approval)),
             "method": "source_based_proposals_accepted_by_author", "independent_annotation_pass": False}
    before = load(STATE)
    if (before["inventory_hash"] != gold.manifest["inventory_hash"] or before["scoring_units_hash"] != gold.units_hash
            or before["packet_inventory_sha256"] != sha((ORACLE / "_private/packets.json").read_bytes())):
        raise ValueError("Existing state uses different frozen inputs")
    state = copy.deepcopy(before)
    entries = []
    for alias, p in packets.items():
        context, answer = annotations(gold, p, review["proposed_contexts"][alias], review["proposed_answers"][alias], proof)
        oid = p["oracle_id"]
        for phase, label in (("context_labels", context), ("answer_labels", answer)):
            old = state[phase][oid]
            if old["binding"] != p["binding"] or (old["status"] != "pending" and old != label):
                raise ValueError("Refusing to overwrite a different bound/completed judgment")
            state[phase][oid] = label
        entries.append({"alias": alias, "oracle_id": oid, "question_id": p["question_id"], "split": p["split"],
                        "answer_label_sha256": sha(canonical(answer)), "context_label_sha256": sha(canonical(context))})
    receipt = {"schema": "oracle_batch_closure_v1", "batch": "batch_02", "status": "closed", "approval": approval,
               "imported_answers": 32, "imported_contexts": 32, "material_claims": 92, "citation_groups": 97,
               "entries": entries, "main_results_changed": False, "native_oracle_templates_changed": False, "new_generations": 0}
    if "batch_02" in state["closed_batches"] and state["closed_batches"]["batch_02"] != receipt:
        raise ValueError("Existing closure differs")
    state["closed_batches"]["batch_02"] = receipt
    imported = {p["oracle_id"] for p in packets.values()}
    for phase in ("answer_labels", "context_labels"):
        if any(state[phase][oid] != value for oid, value in before[phase].items() if oid not in imported):
            raise ValueError("Judgment outside the approved batch changed")
    return state, receipt, audit


def receive_batch03(folder):
    hashes = {}
    for tail in ("01_context_worksheet_completed.md", "02_answer_worksheet_completed.md", "approval_flags.csv", "reconciliation_notes.md", "validation_summary.md"):
        name = "oracle_batch_03_" + tail
        raw = (folder / name).read_bytes()
        path = INTAKE / "inputs" / name
        if path.exists() and path.read_bytes() != raw:
            raise ValueError("Preserve prior received review; input changed")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        hashes[name] = sha(raw)
    manifest = load(ORACLE / "_private/batch_03_manifest.json")
    for phase, name in (("contexts", "oracle_batch_03_01_context_worksheet_completed.md"), ("answers", "oracle_batch_03_02_answer_worksheet_completed.md")):
        rows = parse_worksheet((INTAKE / "inputs" / name).read_text(encoding="utf-8-sig"), phase)
        if set(rows) != set(manifest) or any(r["question_id"] != manifest[a]["question_id"] for a, r in rows.items()):
            raise ValueError("Batch 03 membership differs")
    write_json(INTAKE / "intake.json", {"schema": "oracle_review_intake_v1", "batch": "batch_03", "status": "received_pending_reconciliation",
        "contexts": 31, "answers": 31, "input_files_sha256": hashes, "imported_labels": 0,
        "author_approval_applies_to": "batch_02_only"}, protect=True)


def run(apply=False, incoming=None):
    raw_before = STATE.read_bytes()
    already_closed = "batch_02" in load(STATE)["closed_batches"] and (CLOSED / "validation.json").exists()
    state, receipt, audit = stage()
    if not apply:
        print("Validated approved Batch 02 import; no files changed")
        return
    if already_closed:
        # A later review may have advanced status metadata. Do not rewind it
        # when verifying an already admitted batch.
        print("Verified existing Batch 02 closure; no files changed")
        return
    CLOSED.mkdir(parents=True, exist_ok=True)
    superseded = {}
    for name in sorted(MUTABLE):
        original = ROOT / name
        path = CLOSED / "before_state" / original.name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(original.read_bytes())
        digest = sha(path.read_bytes())
        if audit["protected_files_sha256"][name] != digest:
            raise ValueError("Pre-import checkpoint differs from the approved proposal's inputs")
        superseded[name] = {"sha256": digest, "snapshot": path.relative_to(ROOT).as_posix()}
    write_json(CLOSED / "author_approval.json", receipt["approval"], protect=True)
    if load(STATE) != state:
        atomic_state(state, raw_before)
    write_json(CLOSED / "closure.json", receipt, protect=True)
    if incoming is not None:
        receive_batch03(incoming)
    current = {"schema": "oracle_review_current_status_v1", "closed_batches": sorted(state["closed_batches"]), "saved_answers": 96,
               "answers": dict(Counter(x["status"] for x in state["answer_labels"].values())),
               "contexts": dict(Counter(x["status"] for x in state["context_labels"].values())),
               "remaining_batch_sizes": {"batch_03": 31}, "oracle_aggregate_published": False,
               "batch_03_intake": "received_pending_reconciliation" if (INTAKE / "intake.json").exists() else "not_received",
               "main_and_repeats": "complete_unchanged", "state_sha256": sha(STATE.read_bytes())}
    write_json(ORACLE / "current_status_v1.json", current)
    (ORACLE / "current_status_v1.md").write_text("\n".join([
        "# Current oracle review status", "", "Batches 01 and 02 are closed after explicit author approval. **65/96 oracle answer/context pairs are complete (67.7%); 31 remain in Batch 03.** This includes the previously fully reused case and preserves all four source-only donor verdicts.", "",
        "[Batch 02 closure](closed_batches_v1/batch_02/closure.md) records 32 admitted final-test diagnostic pairs, 92 material claims and 97 citation groups/dispositions, including the accepted 26.1 context limitation. The historical proposal/preparation files retain their original pending headers; closure records establish admitted status.", "",
        "The original main-120 and repeat results, raw answers and frozen corpus/gold are unchanged. Prior state/status snapshots are retained with hashes. No oracle aggregate is published before Batch 03 adjudication.", "",
        "Batch 03 completed review files are received. Reconcile them against the rubric/evidence and show only proposed changes for approval; do not request a fresh full review or generate new answers.", "",
    ]), encoding="utf-8", newline="\n")
    (CLOSED / "closure.md").write_text("\n".join([
        "# Oracle Batch 02 — closed", "", "Explicit author approval admitted all 32 final-test oracle context/answer pairs, including the focused 26.1 context judgment. The labels contain 92 material claims and 97 citation groups/dispositions. They are accepted source-based proposals, not an independent annotation pass.", "",
        "Accepted worksheets: [contexts](../../reconciliation_batch_02_v1/01_context_worksheet_proposed.md) and [answers/citations](../../reconciliation_batch_02_v1/02_answer_worksheet_proposed.md). [Approval](author_approval.json) and [closure](closure.json) pin their exact hashes. The proposal snapshot itself is unchanged.", "",
        "Both phases are committed in the separate oracle state. Prior Batch 01 labels and reuse proofs are identical; the pre-import state and status files are retained in `before_state/`. Native templates, all raw responses, completed main/repeat results and frozen systems are unchanged. No model run or oracle aggregate was produced.", "",
        "Official completion: 65/96 oracle pairs. The last 31 pairs are in Batch 03.", "",
    ]), encoding="utf-8", newline="\n")
    check_protected({k: v for k, v in audit["protected_files_sha256"].items() if k not in MUTABLE})
    if load(STATE) != state:
        raise ValueError("State changed before closure verification")
    write_json(CLOSED / "validation.json", {"status": "closed", "imported_answers": 32, "imported_contexts": 32,
        "remaining_oracle_pairs": 31, "new_generations": 0, "oracle_aggregate_published": False,
        "superseded_artifacts": superseded, "protected_files_sha256": {k: v for k, v in audit["protected_files_sha256"].items() if k not in MUTABLE},
        "state_sha256": sha(STATE.read_bytes()), "closure_files_sha256": {p.relative_to(CLOSED).as_posix(): sha(p.read_bytes()) for p in sorted(CLOSED.rglob("*")) if p.is_file() and p.name != "validation.json"}})
    print({k: v for k, v in current.items() if k != "state_sha256"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply-approved", action="store_true")
    parser.add_argument("--receive-batch03-from", type=Path)
    args = parser.parse_args()
    run(args.apply_approved, args.receive_batch03_from)
