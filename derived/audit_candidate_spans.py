"""Reproducible triage of numbered judgment spans in the candidate index.

Numbered lines are segmentation leads only. A reset may be a quoted provision,
an appendix, or another source passage; this report makes no attribution claim.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sqlite3
from pathlib import Path

from candidate_pipeline import ART, LABEL_POLICY, ROOT, sha

REVIEW = ROOT / "derived" / "review"
NUMBERED = re.compile(r"^numbered_(\d+)$")
COLUMNS = ("path", "source_sha256", "page", "previous_number", "current_number",
           "transition", "start", "previous_excerpt", "current_excerpt")


def excerpt(value: str) -> str:
    return " ".join(value.split())[:220]


def generate() -> tuple[bytes, bytes]:
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    if info.get("label_policy") != LABEL_POLICY:
        raise RuntimeError("Candidate index label policy differs from audit code")
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    findings = []
    documents = []
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for rec in manifest:
            if rec["kind"] != "judgment":
                continue
            path = ROOT / rec["path"]
            if sha(path.read_bytes()) != rec["sha256"]:
                raise RuntimeError(f"Original source hash differs: {rec['path']}")
            rows = db.execute("SELECT page,start,label,text FROM units WHERE doc_id=? ORDER BY start",
                              (rec["id"],)).fetchall()
            previous = None
            transitions = 0
            resets = 0
            skips = 0
            for page, start, label, content in rows:
                match = NUMBERED.fullmatch(label)
                if match is None:
                    continue
                number = int(match.group(1))
                if previous is not None and number not in (previous[0], previous[0] + 1):
                    transition = "backward_or_reset" if number < previous[0] else "forward_skip"
                    findings.append({"path": rec["path"], "source_sha256": rec["sha256"],
                                     "page": page, "previous_number": previous[0],
                                     "current_number": number, "transition": transition,
                                     "start": start, "previous_excerpt": excerpt(previous[1]),
                                     "current_excerpt": excerpt(content)})
                    transitions += 1
                    resets += transition == "backward_or_reset"
                    skips += transition == "forward_skip"
                previous = (number, content)
            documents.append({"path": rec["path"], "source_sha256": rec["sha256"],
                              "numbered_units": sum(NUMBERED.fullmatch(row[2]) is not None for row in rows),
                              "flagged_transitions": transitions,
                              "backward_or_reset": resets, "forward_skip": skips})
    finally:
        db.close()
    report = {"method": "candidate-numbering-transition-triage-v1",
              "warning": "Numbered lines and transition flags are extraction leads, not verified Court attribution.",
              "corpus_hash": info["corpus_hash"], "collection": info["collection"],
              "extraction": info["extraction"], "label_policy": LABEL_POLICY,
              "source_manifest_sha256": sha(manifest_path.read_bytes()),
              "judgments": len(documents), "flagged_transitions": len(findings),
              "backward_or_reset": sum(row["transition"] == "backward_or_reset" for row in findings),
              "forward_skip": sum(row["transition"] == "forward_skip" for row in findings),
              "documents": documents}
    json_bytes = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(findings)
    return json_bytes, stream.getvalue().encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify committed reports match the current index")
    args = parser.parse_args()
    report, queue = generate()
    files = ((REVIEW / "numbering_audit.json", report), (REVIEW / "numbering_queue.csv", queue))
    if args.check:
        for path, expected in files:
            if path.read_bytes() != expected:
                raise RuntimeError(f"Span triage report differs; regenerate: {path}")
        print("Candidate numbering triage matches current source and index hashes")
    else:
        for path, content in files:
            path.write_bytes(content)
        summary = json.loads(report)
        print(json.dumps({key: summary[key] for key in
                          ("judgments", "flagged_transitions", "backward_or_reset", "forward_skip")},
                         indent=2))


if __name__ == "__main__":
    main()
