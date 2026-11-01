"""Import the supplied benchmark review ZIP without promoting draft gold evidence."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
PILOT_INPUT = BENCH / "review_inputs/pilot_development_2026-11-01"
FINAL_DRAFT = BENCH / "gold_candidates/final_test_2026-11-01"
EXPECTED_FILES = {
    "README.md",
    "pilot_development/question_review_decisions.csv",
    "pilot_development/question_review_sheet.md",
    "pilot_development/pilot_development_negative_corpus_audit.csv",
    "pilot_development/pilot_development_40_review_notes.md",
    "final_test/final_test_gold_evidence_candidates.json",
    "final_test/final_test_gold_focus_review.csv",
    "final_test/final_test_gold_focused_review_sheet.md",
}
REVISED_IDS = {
    "pilot_kosovo_013", "pilot_kosovo_014", "pilot_kosovo_015", "pilot_kosovo_016",
    "dev_kosovo_004", "dev_comparative_002", "dev_kosovo_013", "dev_kosovo_014",
    "dev_kosovo_015", "dev_kosovo_016",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_csv(data: bytes) -> tuple[list[str], list[dict[str, str]]]:
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    return list(reader.fieldnames or []), list(reader)


def write_csv(columns: list[str], rows: list[dict[str, str]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def prepare(zip_path: Path) -> tuple[dict[Path, bytes], dict]:
    register = json.loads((BENCH / "final_test_candidate_register.json").read_text(encoding="utf-8"))
    drafts = {
        q["id"] for name in ("pilot_question_drafts.json", "development_question_drafts.json")
        for q in json.loads((BENCH / name).read_text(encoding="utf-8"))["questions"]
    }
    with ZipFile(zip_path) as archive:
        if set(archive.namelist()) != EXPECTED_FILES or any(x.is_dir() for x in archive.infolist()):
            raise ValueError("Unexpected ZIP paths; refusing extraction")
        source = {name: archive.read(name) for name in EXPECTED_FILES}
    supplied_sheet = source["pilot_development/question_review_sheet.md"]
    archived_sheet = PILOT_INPUT / "question_review_sheet_original.md"
    local_sheet = (archived_sheet if archived_sheet.exists() else BENCH / "question_review_sheet.md").read_bytes()
    updated_sheet = supplied_sheet.replace(b"Decisions and review dates belong in", b"Decisions and reasons belong in")
    if local_sheet not in {supplied_sheet, updated_sheet}:
        raise ValueError("Supplied 40-question review sheet differs from repository drafts")

    columns, decisions = read_csv(source["pilot_development/question_review_decisions.csv"])
    if columns != ["question_id", "decision", "comment", "reviewer", "reviewed_on"]:
        raise ValueError("Unexpected 40-question decision schema")
    if (len(decisions) != 40 or {r["question_id"] for r in decisions} != drafts or
            Counter(r["decision"] for r in decisions) != {"accept": 30, "revise": 10} or
            {r["question_id"] for r in decisions if r["decision"] == "revise"} != REVISED_IDS or
            any(not r["comment"].strip() for r in decisions)):
        raise ValueError("40-question review does not match expected IDs, counts, or reasons")
    current_columns, current = read_csv((BENCH / "question_review_decisions.csv").read_bytes())
    transformed_decisions = write_csv(
        ["question_id", "decision", "comment"],
        [{k: r[k] for k in ("question_id", "decision", "comment")} for r in decisions],
    )
    if current_columns not in (["question_id", "decision", "comment", "reviewer", "reviewed_on"],
                               ["question_id", "decision", "comment"]):
        raise ValueError("Local decision ledger has an unexpected schema")
    if (BENCH / "question_review_decisions.csv").read_bytes() != transformed_decisions:
        archived_ledger = PILOT_INPUT / "question_review_decisions_imported.csv"
        if ({r["question_id"] for r in current} != drafts or
                (not archived_ledger.exists() and any(r["decision"] != "pending" for r in current)) or
                (archived_ledger.exists() and archived_ledger.read_bytes() != transformed_decisions)):
            raise ValueError("Local decision ledger has nonpending edits; refusing overwrite")

    audit_columns, negative_audit = read_csv(source["pilot_development/pilot_development_negative_corpus_audit.csv"])
    if len(negative_audit) != 8 or {r["question_id"] for r in negative_audit} != REVISED_IDS - {"dev_kosovo_004", "dev_comparative_002"}:
        raise ValueError("Eight-negative audit does not match revised negative questions")
    if not audit_columns or "reviewer" in audit_columns or "reviewed_on" in audit_columns:
        raise ValueError("Unexpected negative audit schema")

    gold = json.loads(source["final_test/final_test_gold_evidence_candidates.json"])
    slots = {r["slot_id"]: r for r in register["slots"]}
    questions = gold["questions"]
    if (gold["status"] != "DRAFT_NOT_GOLD" or gold["candidate_register_sha256"] != register["candidate_register_sha256"] or
            gold["corpus_hash"] != register["corpus_hash"] or len(questions) != 80 or
            {r["slot_id"] for r in questions} != set(slots) or
            Counter(r["answerable"] for r in questions) != {True: 64, False: 16} or
            any(r["question"] != slots[r["slot_id"]]["question"] or
                r["answerable"] != slots[r["slot_id"]]["answerable"] or
                r["complete_evidence_offsets"] is not None for r in questions)):
        raise ValueError("Final-test draft evidence differs from the accepted register or claims completed offsets")
    pdf_hashes: dict[str, str] = {}
    for row in questions:
        passages = [p for group in row["complete_evidence_set_candidates"] for p in group["passages"]]
        passages += row["negative_provenance_anchors"]
        for passage in passages:
            rel = passage["source_pdf"]
            path = (ROOT / rel).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():
                raise ValueError(f"Invalid source PDF path: {rel}")
            pdf_hashes.setdefault(rel, digest(path.read_bytes()))
            if passage["original_pdf_sha256"] != pdf_hashes[rel]:
                raise ValueError(f"Source PDF hash mismatch: {rel}")

    focus_columns, focus = read_csv(source["final_test/final_test_gold_focus_review.csv"])
    if (len(focus) != 80 or {r["slot_id"] for r in focus} != set(slots) or
            any(r["question"] != slots[r["slot_id"]]["question"] or r["review_decision"] != "pending" for r in focus) or
            "reviewer_notes" not in focus_columns or "reviewed_on" in focus_columns):
        raise ValueError("Focused review CSV differs from accepted wordings or pending review state")
    focus_columns = ["review_notes" if name == "reviewer_notes" else name for name in focus_columns]
    focus = [{("review_notes" if key == "reviewer_notes" else key): value for key, value in row.items()}
             for row in focus]
    focused_csv = write_csv(focus_columns, focus)

    outputs = {
        PILOT_INPUT / "question_review_decisions_imported.csv": transformed_decisions,
        PILOT_INPUT / "question_review_sheet_original.md": supplied_sheet,
        PILOT_INPUT / "pilot_development_negative_corpus_audit.csv": source["pilot_development/pilot_development_negative_corpus_audit.csv"],
        PILOT_INPUT / "pilot_development_40_review_notes.md": source["pilot_development/pilot_development_40_review_notes.md"],
        FINAL_DRAFT / "final_test_gold_evidence_candidates.json": source["final_test/final_test_gold_evidence_candidates.json"],
        FINAL_DRAFT / "final_test_gold_focus_review.csv": focused_csv,
        FINAL_DRAFT / "final_test_gold_focused_review_sheet.md": source["final_test/final_test_gold_focused_review_sheet.md"],
    }
    manifest = {
        "status": "imported_review_and_draft_gold_not_frozen",
        "source_zip_name": zip_path.name,
        "source_zip_sha256": digest(zip_path.read_bytes()),
        "source_member_sha256": {name: digest(data) for name, data in sorted(source.items())},
        "candidate_register_sha256": register["candidate_register_sha256"],
        "corpus_hash": register["corpus_hash"],
        "pilot_development_decisions": {"accept": 30, "revise": 10, "reject": 0},
        "final_test_gold_review_pending": 80,
        "final_test_exact_offsets_certified": 0,
        "source_pdf_hashes_checked": len(pdf_hashes),
        "page_text_hashes_independently_verified": False,
        "review_provenance": "Supplied by thesis author from a prior GPT-6 source review; decisions are review inputs, not independent human or frozen gold adjudication.",
        "local_output_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): digest(data)
                                for path, data in sorted(outputs.items())},
    }
    outputs[PILOT_INPUT / "import_manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return outputs, manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, manifest = prepare(args.zip_path)
    active_ledger = BENCH / "question_review_decisions.csv"
    archived_ledger = PILOT_INPUT / "question_review_decisions_imported.csv"
    should_install_active = (not args.check and not archived_ledger.exists())
    for path, data in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Imported file absent or changed: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if should_install_active:
        active_ledger.write_bytes(outputs[archived_ledger])
    print(json.dumps({"pilot_development": manifest["pilot_development_decisions"],
                      "final_test_gold_review_pending": 80,
                      "source_pdf_hashes_checked": manifest["source_pdf_hashes_checked"],
                      "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
