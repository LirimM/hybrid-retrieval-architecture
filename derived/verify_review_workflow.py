"""Mechanical freeze-gate checks using synthetic review data; no legal facts asserted."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from review_workflow import HERE, REVIEW, issues

data = json.loads(REVIEW.read_text(encoding="utf-8"))
assert len(data["records"]) == 68
assert any("selection remains pending" in x for x in issues(data))

tampered = copy.deepcopy(data)
tampered["records"][0]["source_sha256"] = "0" * 64
assert any("source SHA-256 changed" in x for x in issues(tampered))

unlinked = copy.deepcopy(data)
duplicate = next(r for r in unlinked["records"] if r["path"].endswith("KI185-23.pdf"))
duplicate["duplicate_of"] = None
assert any("joined-judgment duplicate link" in x for x in issues(unlinked))

complete = copy.deepcopy(data)
selected = {"resources/constitutional_court_decisions/KI02-23.pdf",
            "resources/constitutions/Kosovo.pdf", "resources/constitutions/Albania.pdf"}
for row in complete["records"]:
    review = row["review"]
    if row["path"] not in selected:
        review.update(decision="exclude", reason="Synthetic gate test exclusion only",
                      decision_evidence="Synthetic gate test record")
        continue
    review.update(decision="include", reason="Synthetic gate test inclusion only",
                  decision_evidence="Synthetic gate test record", identifiers_checked=True)
    review["source"].update(url="https://example.test/source", record_url="https://example.test/record",
                            checked=True, matched_identifiers=True, note="Synthetic gate test")
    review["dates"].update(checked=True, evidence="Synthetic gate test",
                           publication_unknown_reason="Unavailable in synthetic test",
                           effective_unknown_reason="Unavailable in synthetic test")
    review["translation"].update(checked=True, status="unofficial", evidence="Synthetic gate test")
    review["text_quality"].update(checked=True, sample_pages=[27] if row["kind"] == "judgment" else [1],
                                  attribution_checked=True, note="Synthetic gate test")
    review["legal_content"].update(checked=True, articles=["31"],
                                   distinct_contribution="Synthetic gate test")
    if row["kind"] == "judgment":
        review["legal_content"]["findings"] = [{"article": "46", "issue": "test",
            "outcome": "violation", "attribution": "court_finding", "page": 27,
            "quote": "it has found a violation of (i ) Article 46"}]

assert not issues(complete), issues(complete)
with tempfile.TemporaryDirectory() as folder:
    directory = Path(folder)
    synthetic_review = directory / "review.json"
    synthetic_manifest = directory / "manifest.json"
    command = [sys.executable, str(HERE / "review_workflow.py"), "freeze",
               "--review", str(synthetic_review), "--manifest", str(synthetic_manifest)]
    synthetic_review.write_text(json.dumps(complete), encoding="utf-8")
    first = subprocess.run(command, text=True, capture_output=True)
    assert first.returncode == 0, first.stderr
    frozen_hash = json.loads(synthetic_manifest.read_text(encoding="utf-8"))["freeze_hash"]
    repeat = subprocess.run(command, text=True, capture_output=True)
    assert repeat.returncode == 0 and "already frozen" in repeat.stdout
    complete["records"][0]["review"]["reason"] = "Changed synthetic reason"
    synthetic_review.write_text(json.dumps(complete), encoding="utf-8")
    changed = subprocess.run(command, text=True, capture_output=True)
    assert changed.returncode != 0
    assert json.loads(synthetic_manifest.read_text(encoding="utf-8"))["freeze_hash"] == frozen_hash
print("Review gate: pending, hashes, duplicates, positive synthetic freeze, and immutable manifest verified")
