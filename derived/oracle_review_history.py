"""Resolve immutable review checkpoints after explicitly approved state advances."""
from __future__ import annotations

from evaluation_core import ROOT, sha
from exploratory_review import load
from prepare_oracle_review import OUT

MUTABLE = {f"derived/benchmark/oracle_review_v1/{name}" for name in
           ("working_labels_v1/state.json", "current_status_v1.json", "current_status_v1.md")}


def artifact_at_hash(name, digest):
    path = ROOT / name
    if path.is_file() and sha(path.read_bytes()) == digest:
        return path
    if name in MUTABLE:
        for receipt in sorted((OUT / "closed_batches_v1").glob("*/validation.json")):
            data = load(receipt)
            prior = data.get("superseded_artifacts", {}).get(name)
            if prior and prior["sha256"] == digest:
                snapshot = ROOT / prior["snapshot"]
                approval = receipt.parent / "author_approval.json"
                if (data["status"] == "closed" and load(approval)["basis"] == "explicit_user_instruction"
                        and snapshot.is_file() and sha(snapshot.read_bytes()) == digest):
                    return snapshot
    raise ValueError(f"Certified review artifact changed without a matching approved checkpoint: {name}")


def check_review_snapshot(hashes):
    for name, digest in hashes.items():
        artifact_at_hash(name, digest)
