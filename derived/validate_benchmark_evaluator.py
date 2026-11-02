"""Reproduce source-oracle checks and compatible historical replay without generation."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from evaluation_core import BENCH, ROOT, Gold, evidence_score, mechanical, sha
from evaluate_benchmark import import_smoke, write_json

OUTPUT = BENCH / "evaluator_validation_v1.json"
REPORT = BENCH / "evaluator_validation_v1.md"


def build():
    gold = Gold()
    oracle_checks, ablated_checks, negatives = 0, 0, 0
    for q in gold.questions.values():
        if q["split"] == "final_test":
            continue
        if not q["answerable"]:
            assert evidence_score(q, []) is None
            negatives += 1
            continue
        for group in q["complete_evidence_sets"]:
            for span in group["spans"]:
                gold.span(span)
            assert evidence_score(q, group["spans"])["all_evidence"] == 1
            oracle_checks += 1
            for i in range(len(group["spans"])):
                assert evidence_score(q, group["spans"][:i] + group["spans"][i+1:])["all_evidence"] == 0
                ablated_checks += 1
    folder = ROOT / "derived/artifacts/candidate/qa"
    current = folder / "fact_described_smoke_11_v7_reviewed_graph.json"
    old = folder / "fact_described_smoke_11_v6_fresh_abcd.json"
    bundle = import_smoke(gold, current)
    try:
        import_smoke(gold, old)
    except ValueError as error:
        old_rejection = str(error)
    else:
        raise AssertionError("Old corpus incorrectly admitted")
    rows = [mechanical(gold, r) for r in bundle["records"]]
    result = {"schema": "evaluator_validation_v1", "purpose": "software_validation_not_final_measurement",
              "inventory_hash": gold.manifest["inventory_hash"],
              "source_oracle_complete_sets_passed": oracle_checks,
              "single_span_omission_checks_passed": ablated_checks, "negative_na_checks_passed": negatives,
              "historical_source_sha256": sha(current.read_bytes()),
              "historical_accepted_responses": len(rows), "historical_systems": dict(Counter(r["system"] for r in rows)),
              "excluded_questions": bundle["exclusions"], "older_abcd_rejection": old_rejection,
              "source_oracle_warning": "Supplied gold evidence tests the evaluator; these are not generated model answers",
              "semantic_labels_inferred": 0, "final_test_responses_used": 0,
              "historical_mechanical_rows": rows}
    report = f"""# Evaluator validation v1 — 3 November 2026

The evaluator passed source-context oracle checks for all 32 answerable
pilot/development questions, {ablated_checks} single-span omissions, and N/A
checks for all eight corpus-relative negatives. These are software checks
using the real frozen source intervals; they are not model performance results.

Compatible historical replay admitted {len(rows)} D responses from the reviewed
graph run. dev_kosovo_004 and dev_kosovo_005 were excluded because their question
wordings changed. The older 44-response A-D run was rejected: {old_rejection}.
Missing historical retrieval stages remain unknown. No semantic accuracy label
was inferred, no new answer was generated, and no final-test output was used.

See evaluator_validation_v1.json for per-response source-span diagnostics and
the input hash. These observations cannot establish a common-configuration
D-C advantage. Original source, gold, vector, graph, and historical run files
are preserved.

Reproduce with:

```powershell
.\\derived\\.venv\\Scripts\\python.exe derived/test_benchmark_evaluator.py
.\\derived\\.venv\\Scripts\\python.exe derived/validate_benchmark_evaluator.py --check
.\\derived\\.venv\\Scripts\\python.exe derived/freeze_pilot_development_gold.py check
```

The unit/integration suite tests interval union, OR alternatives, wrong-source
and budget rejection, fact/claim denominators, correctness versus grounding,
pending labels, citation accounting, corpus-relative abstention, blinded packets,
pooled relevance, paired statistics, and A-D trace wiring with external calls
mocked. Run the suite for its current test count.

Next complete the final-test fact-unit sidecar and experiment configuration,
collect fresh pilot/development traces to calibrate the semantic review process,
then run the frozen final experiment and adjudicate its answers.
"""
    return result, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data, report = build()
    if args.check:
        if json.loads(OUTPUT.read_text(encoding="utf-8")) != data or REPORT.read_text(encoding="utf-8") != report:
            raise SystemExit("Saved evaluator validation differs")
    else:
        write_json(OUTPUT, data)
        REPORT.write_text(report, encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in data.items() if k != "historical_mechanical_rows"}, indent=2))


if __name__ == "__main__":
    main()
