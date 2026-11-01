"""Build a readable, reproducible human review sheet from draft question files."""
from __future__ import annotations

import argparse
import json

from candidate_pipeline import HERE

PILOT = HERE / "benchmark" / "pilot_question_drafts.json"
DEVELOPMENT = HERE / "benchmark" / "development_question_drafts.json"
SEED = HERE / "review" / "candidate_semantic_seed.json"
MANUAL = HERE / "review" / "candidate_semantic_annotations.json"
OUTPUT = HERE / "benchmark" / "question_review_sheet.md"


def cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def source_pages(row: dict, assessments: dict) -> str:
    if row.get("source_evidence"):
        pairs = {(item["doc_id"], item["page"]) for item in row["source_evidence"]}
    else:
        pairs = set()
        for rid in row.get("source_assessment_ids", []):
            ref = assessments[rid]
            pairs.add((ref["case_id"], ref["page"]))
            pairs.update((ref["case_id"], item["page"])
                         for item in ref.get("context_supports", []))
    if not pairs:
        case = row.get("case_id") or ", ".join(row.get("source_case_ids", []))
        return f"{case}: reviewed 66-document audit; gold anchors pending"
    return ", ".join(f"{doc} p.{page}" for doc, page in sorted(pairs))


def generate() -> bytes:
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))["questions"]
    development = json.loads(DEVELOPMENT.read_text(encoding="utf-8"))["questions"]
    refs = [*json.loads(SEED.read_text(encoding="utf-8"))["assessments"],
            *json.loads(MANUAL.read_text(encoding="utf-8"))["assessments"]]
    assessments = {row["id"]: row for row in refs}
    if len(pilot) != 20 or len(development) != 20:
        raise RuntimeError("Question review sheet requires both complete draft splits")
    lines = [
        "# Question review sheet — pilot and development drafts",
        "",
        "These 40 questions are accepted in the review ledger but **not frozen gold**. For each answerable question, inspect its cited original source page and decide whether the expected facts, scope, and evidence are complete. A checked source span proves location, not answer correctness. The four corpus-relative negatives in each split have a recorded 66-document audit; their exact gold scoring records remain pending.",
        "",
        "The `fact_described` Kosovo prompts omit case numbers so retrieval must discover the source from the described facts. Their prior case-number wording is retained in each draft as `explicit_case_query_variant` for paired diagnostic use; do not count both wordings as independent questions. Check that each fact description identifies its intended case without giving away the answer. `explicit_case_id` prompts measure known-case lookup. Comparative prompts identify the jurisdiction and indexed snapshot.",
        "",
        "Question decisions and reasons are in `question_review_decisions.csv`. Keep this generated sheet unchanged so `--check` can confirm it matches the draft files. The negative answerability labels are corpus-relative; no wider-world nonexistence claim is warranted.",
        "",
    ]
    for heading, questions in (("Pilot", pilot), ("Development", development)):
        lines += [f"## {heading} — {len(questions)} drafts", "",
                  "| ID | Query style | Question | Expected facts or review task | Scope / qualifications | Source pages |",
                  "|---|---|---|---|---|---|"]
        for row in questions:
            expected = ("; ".join(row["expected_atomic_facts"]) if row["answerable"]
                        else "The frozen 66-document corpus does not establish the requested later fact")
            lines.append("| " + " | ".join(cell(part) for part in (
                row["id"], row["query_style"], row["question"], expected,
                "; ".join(row["required_qualifications"]),
                source_pages(row, assessments))) + " |")
        lines += ["", ""]
    lines += ["Decisions and reasons belong in `question_review_decisions.csv`. Resolve revisions and validate source evidence before freezing gold; no timed second pass is required (evaluation protocol Amendment 1).", ""]
    return ("\n".join(lines)).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != payload:
            raise SystemExit("Question review sheet differs; regenerate before review")
    else:
        OUTPUT.write_bytes(payload)
    print(json.dumps({"question_rows": 40, "checked": args.check,
                      "path": str(OUTPUT)}))
