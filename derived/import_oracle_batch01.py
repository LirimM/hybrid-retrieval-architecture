"""Admit explicitly approved Oracle Batch 01 into a separate diagnostic store.

No A-D response adapter, main-label import or metric publication occurs here.
The single state file is the atomic commit point for both annotation phases.
"""
from __future__ import annotations

import argparse
import copy
import csv
import io
import json
import os
from pathlib import Path
import tempfile
from collections import Counter

from diagnostic_review import main_inputs, research_inputs
from evaluation_core import ROOT, canonical, sha
from exploratory_review import check_protected, load, write_json
from import_exploratory_review import refs, source_refs
from prepare_oracle_review import OUT as ORACLE, core_verdict, parse_worksheet, record_packet
from reconcile_oracle_batch01 import OUT as PROPOSALS, LOCKED, source_signature, validate

STATE = ORACLE / "working_labels_v1/state.json"
CLOSED = ORACLE / "closed_batches_v1/batch_01"
INTAKE = ORACLE / "received_batch_02_v1"
APPROVAL = "I approve the Oracle Batch 01 proposed changes. Import the reconciled worksheets, close Batch 01, and show me the Batch 02 review files."


def native_labels():
    return {"answer_labels": load(ORACLE / "_private/answer_labels.json"),
            "context_labels": load(ORACLE / "_private/context_labels.json")}


def reference_map(packet):
    # These are the ordered R witnesses displayed in the approved reading pack.
    spans = packet["source_reference_sets"][0]["spans"]
    return {f"R{i}": {k: s[k] for k in ("doc_id", "start", "end")} for i, s in enumerate(spans, 1)}


def annotations(gold, packet, context, answer, inherited, provenance):
    facts = {f"F{i}": f["fact_id"] for i, f in enumerate(packet["atomic_facts"], 1)}
    c = {"binding": packet["binding"], "status": "complete", "origin": "human",
         "facts": {}, "qualifications": {}, "approval_provenance": provenance}
    a = {"binding": packet["binding"], "status": "complete", "origin": "human",
         "facts": {}, "qualifications": {}, "answer_behavior": answer["summary"]["Answer behavior"][0],
         "negative_scope": "not_applicable", "claim_inventory_complete": True,
         "claims": [], "unassigned_citations": [], "approval_provenance": provenance}
    for alias, native in [*facts.items(), *((q, q) for q in packet["qualifications"])]:
        dest = "facts" if alias in facts else "qualifications"
        label, why = answer["summary"][alias]
        a[dest][native] = {"label": label, "reason": why}
        label, passages, why = context["summary"][alias]
        c[dest][native] = {"label": label, "reason": why, "evidence_labels": refs(passages)}
    evidence = {e["label"]: e for e in packet["supplied_evidence"]}
    for cid, quote, text, correctness, sources, grounding, passages, why in answer["claims"]:
        a["claims"].append({"claim_id": cid, "answer_quote": quote.replace(r"\n", "\n"), "text": text,
                            "correctness": correctness, "source_spans": source_refs(gold, sources, reference_map(packet), evidence),
                            "grounding": grounding, "evidence_labels": refs(passages), "reason": why, "citation_groups": []})
    claims = {c["claim_id"]: c for c in a["claims"]}
    for cid, passages, support, why in answer["citations"]:
        if cid == "unassigned":
            a["unassigned_citations"].extend({"label": p, "reason": why} for p in refs(passages))
        else:
            claims[cid]["citation_groups"].append({"labels": refs(passages), "support": support, "reason": why})
    if packet["reuse"] == "source_only_reused":
        if core_verdict(a) != core_verdict(inherited):
            raise ValueError("Reused source verdict diverged from its approved donor")
        # Keep even the original source reasons/spans/inventory byte-for-value.
        # Only target-context fields and their new reasons are completed here.
        old = copy.deepcopy(inherited)
        old.update(status="complete", approval_provenance=provenance)
        for old_claim, completed in zip(old["claims"], a["claims"], strict=True):
            for key in ("grounding", "evidence_labels", "citation_groups"):
                old_claim[key] = completed[key]
            old_claim["grounding_reason"] = completed["reason"]
        old["unassigned_citations"] = a["unassigned_citations"]
        old["source_only_completion"] = {"resolved_fields": ["claim grounding", "citation association/support", "context sufficiency"],
                                         "original_reuse_proof_unchanged": True}
        a = old
    return c, a


def stage():
    audit = load(PROPOSALS / "validation.json")
    check_protected(audit["protected_files_sha256"])
    for name, digest in audit["output_files_sha256"].items():
        if sha((PROPOSALS / name).read_bytes()) != digest:
            raise ValueError("Approved proposal material changed")
    review = load(PROPOSALS / "reconciliation.json")
    if review["batch"] != "batch_01" or review["status"] != "pending_author_approval":
        raise ValueError("This import requires the reviewed Batch 01 proposal snapshot")
    manifest = load(ORACLE / "_private/batch_01_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    originals = parse_worksheet((ORACLE / "batch_01/02_answer_worksheet.md").read_text(encoding="utf-8"), "answers")
    for phase, filename, key in (("contexts", "01_context_worksheet_proposed.md", "proposed_contexts"),
                                 ("answers", "02_answer_worksheet_proposed.md", "proposed_answers")):
        if parse_worksheet((PROPOSALS / filename).read_text(encoding="utf-8"), phase) != review[key]:
            raise ValueError("Approved worksheet and machine-readable proposal disagree")
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    actual = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, actual[p["question_id"]])
        if any(p[k] != value for k, value in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Saved oracle input binding changed")
    validate(gold, manifest, packets, review["proposed_contexts"], review["proposed_answers"], originals)
    snapshots = {name: sha((PROPOSALS / name).read_bytes()) for name in
                 ("validation.json", "reconciliation.json", "approval_changes.md", "01_context_worksheet_proposed.md", "02_answer_worksheet_proposed.md")}
    approval = {"schema": "oracle_batch_author_approval_v1", "batch": "batch_01", "basis": "explicit_user_instruction",
                "instruction": APPROVAL, "method": "source_based_proposals_accepted_by_author",
                "independent_annotation_pass": False, "approved_files_sha256": snapshots}
    proof = {"batch": "batch_01", "approval_sha256": sha(canonical(approval)),
             "method": "source_based_proposals_accepted_by_author", "independent_annotation_pass": False}
    initial = native_labels()
    state = load(STATE) if STATE.exists() else {
        "schema": "oracle_adjudicated_labels_v1", "role": "gold_context_diagnostic_only",
        "inventory_hash": gold.manifest["inventory_hash"], "scoring_units_hash": gold.units_hash,
        "packet_inventory_sha256": sha((ORACLE / "_private/packets.json").read_bytes()),
        "closed_batches": {}, **copy.deepcopy(initial)}
    if state["inventory_hash"] != gold.manifest["inventory_hash"] or state["scoring_units_hash"] != gold.units_hash or state["packet_inventory_sha256"] != sha((ORACLE / "_private/packets.json").read_bytes()):
        raise ValueError("Existing oracle state has different frozen inputs")
    if set(state["answer_labels"]) != set(initial["answer_labels"]) or set(state["context_labels"]) != set(initial["context_labels"]):
        raise ValueError("Oracle state membership differs")
    imported = []
    for alias, p in packets.items():
        oid = p["oracle_id"]
        context, answer = annotations(gold, p, review["proposed_contexts"][alias], review["proposed_answers"][alias], initial["answer_labels"][oid], proof)
        for key, label in (("context_labels", context), ("answer_labels", answer)):
            old = state[key][oid]
            if old["binding"] != p["binding"]:
                raise ValueError("Oracle label is bound to a different generation")
            if old["status"] != "pending" and old != label:
                raise ValueError("Refusing to replace a completed oracle adjudication")
            state[key][oid] = label
        imported.append({"alias": alias, "oracle_id": oid, "question_id": p["question_id"], "split": p["split"],
                         "answer_label_sha256": sha(canonical(answer)), "context_label_sha256": sha(canonical(context))})
    receipt = {"schema": "oracle_batch_closure_v1", "batch": "batch_01", "status": "closed", "approval": approval,
               "imported_answers": len(imported), "imported_contexts": len(imported), "reused_source_verdicts_preserved": len(LOCKED),
               "material_claims": sum(len(state["answer_labels"][p["oracle_id"]]["claims"]) for p in packets.values()),
               "citation_groups": audit["proposed_counts"]["citation_groups"], "entries": imported,
               "main_results_changed": False, "native_oracle_templates_changed": False, "new_generations": 0}
    if "batch_01" in state["closed_batches"] and state["closed_batches"]["batch_01"] != receipt:
        raise ValueError("Existing batch closure differs; preserve the prior adjudication")
    state["closed_batches"]["batch_01"] = receipt
    for key in ("answer_labels", "context_labels"):
        for oid in set(initial[key]) - {p["oracle_id"] for p in packets.values()}:
            if state[key][oid] != initial[key][oid]:
                raise ValueError("Unapproved oracle judgment changed")
    check_protected(audit["protected_files_sha256"])
    return state, receipt, audit


def atomic_state(value, before):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(dir=STATE.parent, prefix=".oracle_state_", suffix=".tmp", delete=False,
                                     mode="w", encoding="utf-8", newline="\n") as stream:
        temp = Path(stream.name)
        stream.write(text)
    try:
        actual = STATE.read_bytes() if STATE.exists() else None
        if actual != before:
            raise ValueError("Oracle state changed concurrently; no replacement performed")
        os.replace(temp, STATE)
    finally:
        temp.unlink(missing_ok=True)


def receive_batch02(folder):
    """Preserve the supplied next batch; identify schema issues, never adjudicate."""
    files = [f"oracle_batch_02_{tail}" for tail in (
        "01_context_worksheet_completed.md", "02_answer_worksheet_completed.md", "approval_flags.csv",
        "reconciliation_notes.md", "validation_summary.md")]
    hashes = {}
    for name in files:
        raw = (folder / name).read_bytes()
        target = INTAKE / "inputs" / name
        if target.exists() and target.read_bytes() != raw:
            raise ValueError("Preserve existing Batch 02 intake; supplied file changed")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        hashes[name] = sha(raw)
    contexts = parse_worksheet((INTAKE / "inputs" / files[0]).read_text(encoding="utf-8-sig"), "contexts")
    answers = parse_worksheet((INTAKE / "inputs" / files[1]).read_text(encoding="utf-8-sig"), "answers")
    manifest = load(ORACLE / "_private/batch_02_manifest.json")
    if set(contexts) != set(manifest) or set(answers) != set(manifest) or any(
        rows[a]["question_id"] != e["question_id"] for rows in (contexts, answers) for a, e in manifest.items()):
        raise ValueError("Batch 02 worksheet membership differs from the frozen handoff")
    issues = []
    for alias, row in answers.items():
        for unit, (label, why) in row["summary"].items():
            if unit.startswith("F") and label not in {"correct", "missing", "contradicted"}:
                issues.append({"alias": alias, "unit": unit, "label": label, "reason": "Resolve from substance using frozen correct/missing/contradicted labels; no automatic conversion."})
        for claim in row["claims"]:
            if claim[5] not in {"supported", "unsupported"}:
                issues.append({"alias": alias, "unit": claim[0] + " grounding", "label": claim[5],
                               "reason": "Resolve whether the complete material claim is supported, or explicitly revise its inventory; partial is not a frozen grounding label."})
    flags = list(csv.DictReader(io.StringIO((INTAKE / "inputs" / files[2]).read_text(encoding="utf-8-sig"))))
    receipt = {"schema": "oracle_review_intake_v1", "batch": "batch_02", "status": "received_pending_reconciliation",
               "contexts": len(contexts), "answers": len(answers), "input_files_sha256": hashes,
               "submitted_approval_flags": len(flags), "schema_issues": issues, "imported_labels": 0,
               "semantic_judgments_reconciled": False, "author_approval_applies_to": "batch_01_only"}
    write_json(INTAKE / "intake.json", receipt, protect=True)
    text = "\n".join([
        "# Oracle Batch 02 — supplied review received", "",
        "Your completed worksheets and 25 flags are preserved in `inputs/`. Both worksheets match all 32 final-test oracle cases. They have not been imported or semantically reconciled; Batch 01 approval does not approve Batch 02.", "",
        "Open [context evidence](../batch_02/01_context_reading.md) beside [your completed context worksheet](inputs/oracle_batch_02_01_context_worksheet_completed.md), then [answers/references](../batch_02/02_answer_reading.md) beside [your completed answer worksheet](inputs/oracle_batch_02_02_answer_worksheet_completed.md). Your [notes](inputs/oracle_batch_02_reconciliation_notes.md) and [flags](inputs/oracle_batch_02_approval_flags.csv) accompany them.", "",
        "The frozen rubric uses correct/missing/contradicted for atomic facts and supported/unsupported for claim grounding. The upload contains 20 partial fact labels, one incorrect fact label and one partial grounding label. Reconciliation must resolve their substance; no automatic label substitution or new partial-credit rule is authorized.", "",
        "No relabeling or resubmission is needed now. Next-step prompt: Reconcile my supplied Oracle Batch 02 worksheets against the approved rubric and evidence. Resolve the unsupported label vocabulary by substance, preserve frozen artifacts, and show only proposed changes for approval.", "",
    ])
    (INTAKE / "README.md").write_text(text, encoding="utf-8", newline="\n")
    return receipt


def publish_status(state):
    answers = Counter(x["status"] for x in state["answer_labels"].values())
    contexts = Counter(x["status"] for x in state["context_labels"].values())
    result = {"schema": "oracle_review_current_status_v1", "closed_batches": sorted(state["closed_batches"]),
              "saved_answers": 96, "answers": dict(answers), "contexts": dict(contexts),
              "remaining_batch_sizes": {"batch_02": 32, "batch_03": 31}, "oracle_aggregate_published": False,
              "batch_02_intake": "received_pending_reconciliation" if (INTAKE / "intake.json").exists() else "not_received",
              "main_and_repeats": "complete_unchanged", "state_sha256": sha(STATE.read_bytes())}
    write_json(ORACLE / "current_status_v1.json", result)
    text = "\n".join([
        "# Current oracle review status", "",
        "The original preparation files remain an immutable handoff snapshot. This status supersedes their initial pending counts.", "",
        "| Work | Complete | Remaining |", "|---|---:|---:|",
        "| Main A-D answers | 480 | 0 |", "| Prescribed repeat answers | 240 | 0 |",
        f"| Oracle answers and corresponding contexts | {answers['complete']}/96 | {answers['pending']} |", "",
        "**Batch 01 closed:** all 32 pilot/development answer/context pairs imported after explicit author approval; four source-only donor verdicts preserved. One additional final-test oracle answer/context pair was already fully reused. Thus 33/96 pairs are complete; the remaining 63 are final-test oracle diagnostics, not unreviewed main answers.", "",
        "The single [adjudicated state](working_labels_v1/state.json) records exact generation bindings, original reuse proofs and accepted-proposal provenance. [Batch 01 closure](closed_batches_v1/batch_01/closure.md) records the accepted worksheets and checks. No oracle aggregate is published while 63 judgments remain pending. The original main-120, final-test, repeat and raw-response artifacts are unchanged.", "",
        "Batch 02 completed files have been [received](received_batch_02_v1/README.md); reconcile them next without asking for another full review. Batch 03 contains the final 31 cases.", "",
        "Next-step prompt: Reconcile my supplied Oracle Batch 02 worksheets against the approved rubric and evidence, and present only proposed changes for approval.", "",
    ])
    (ORACLE / "current_status_v1.md").write_text(text, encoding="utf-8", newline="\n")
    return result


def run(apply=False, batch02_folder=None):
    before = STATE.read_bytes() if STATE.exists() else None
    state, receipt, audit = stage()
    if not apply:
        print("Validated approved Batch 01 import; no files changed")
        return
    CLOSED.mkdir(parents=True, exist_ok=True)
    write_json(CLOSED / "author_approval.json", receipt["approval"], protect=True)
    if before is None or load(STATE) != state:
        atomic_state(state, before)
    write_json(CLOSED / "closure.json", receipt, protect=True)
    (CLOSED / "closure.md").write_text("\n".join([
        "# Oracle Batch 01 — closed", "",
        "Explicit author approval admitted 32 context reviews and 32 answer/citation reviews (16 pilot, 16 development) to the separate oracle diagnostic state. This includes 83 material claims and 108 citation groups/dispositions. Four source-only reused verdicts retain all original source fields and reasons; only their oracle-context judgments were completed.", "",
        "Approved worksheets: [contexts](../../reconciliation_batch_01_v1/01_context_worksheet_proposed.md), [answers/citations](../../reconciliation_batch_01_v1/02_answer_worksheet_proposed.md). Their historical pending-proposal headers are preserved; [approval](author_approval.json) and [closure](closure.json) establish their admitted status. Annotations are source-based proposals accepted by the author, not an independent annotation pass.", "",
        "The original preparation/native labels, frozen gold, source texts, raw generations and all main/repeat results remain unchanged. The known KI108/22 hearing-anchor limitation and KI185/21 expiry-date conflict are preserved. No model execution or oracle aggregate was produced.", "",
        "Current total: 33/96 oracle answer/context pairs complete, including the already fully reused case; 63 final-test pairs remain in Batches 02 and 03.", "",
    ]), encoding="utf-8", newline="\n")
    if batch02_folder is not None:
        receive_batch02(batch02_folder)
    status = publish_status(state)
    check_protected(audit["protected_files_sha256"])
    # Re-read the commit point; labels cannot be replaced between validation and reporting.
    if load(STATE) != state:
        raise ValueError("Imported oracle state changed before closure verification")
    validation = {"status": "closed", "imported_answers": 32, "imported_contexts": 32,
                  "source_only_reused_verdicts_preserved": 4, "remaining_oracle_pairs": 63,
                  "protected_files_sha256": audit["protected_files_sha256"],
                  "state_sha256": sha(STATE.read_bytes()), "new_generations": 0,
                  "oracle_aggregate_published": False, "approved_proposals_sha256": receipt["approval"]["approved_files_sha256"],
                  "closure_files_sha256": {p.name: sha(p.read_bytes()) for p in CLOSED.iterdir() if p.is_file() and p.name != "validation.json"}}
    write_json(CLOSED / "validation.json", validation)
    print({k: v for k, v in status.items() if k != "state_sha256"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply-approved", action="store_true", help="Apply only after explicit author approval")
    parser.add_argument("--receive-batch02-from", type=Path)
    args = parser.parse_args()
    run(args.apply_approved, args.receive_batch02_from)
