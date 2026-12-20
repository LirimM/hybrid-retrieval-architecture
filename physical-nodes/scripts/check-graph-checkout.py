"""Check or repair only line-ending changes in byte-pinned reviewed graph inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "derived/artifacts/candidate/reviewed_graph/graph_index.json"
FILES = {
    "review_ledger_sha256": "derived/review/graph_review_decisions.csv",
    "review_input_sha256": "derived/review/review_inputs/graph_findings_author_review_2026-10-31.csv",
    "coverage_sha256": "derived/review/reviewed_graph_coverage.json",
    "reconciliation_sha256": "derived/review/ki11321_citation_reconciliation.md",
    "reviewed_ontology_sha256": "derived/reviewed_graph_ontology.ttl",
    "reviewed_shapes_sha256": "derived/reviewed_graph_shapes.ttl",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(repair: bool = False) -> list[str]:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    changed = []
    for key, relative in FILES.items():
        path = ROOT / relative
        current = path.read_bytes()
        expected = index[key]
        if sha(current) == expected:
            print(f"OK {relative}")
            continue
        normalized = current.replace(b"\r\n", b"\n")
        candidates = (normalized, normalized.replace(b"\n", b"\r\n"))
        matching = next((value for value in candidates if sha(value) == expected), None)
        if matching is None:
            raise ValueError(f"Content differs from frozen review, beyond line endings: {relative}")
        if repair:
            path.write_bytes(matching)
            print(f"Repaired checkout line endings: {relative}")
            changed.append(relative)
        else:
            print(f"Line endings differ (repair available): {relative}")
            changed.append(relative)
    return changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repair", action="store_true", help="Rewrite only if normalized bytes match the frozen hash")
    args = parser.parse_args()
    mismatches = check(args.repair)
    if mismatches and not args.repair:
        raise SystemExit(1)
