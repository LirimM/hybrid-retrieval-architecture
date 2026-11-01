"""Reconcile a supplied 80-row evidence review with repository source checks.

The supplied decisions remain proposals. This script does not approve or freeze
gold records, change question wording, or alter the frozen source corpus.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from pipeline import TOKEN


ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
INPUT = BENCH / "review_inputs/final_test_gold_followup_2026-11-01"
PREPARED = BENCH / "review_inputs/final_test_gold_prepared_2026-11-01"
GOLD = BENCH / "gold_candidates/final_test_2026-11-01"
FILES = (
    "negative_corpus_query_audit.csv",
    "page_text_crosscheck.csv",
    "final_test_all80_accept_revise_decisions.csv",
    "final_test_all80_repository_review_decided.csv",
)
REPORT = GOLD / "final_test_all80_followup_reanalysis.md"
LEDGER = GOLD / "final_test_all80_followup_reconciliation.csv"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_csv(data: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def write_csv(rows: list[dict[str, str]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def import_inputs(directory: Path) -> None:
    INPUT.mkdir(parents=True, exist_ok=True)
    originals = {name: (directory / name).read_bytes() for name in (*FILES, "review_summary.md")}
    for name in FILES:
        data = originals[name]
        if name == "final_test_all80_repository_review_decided.csv":
            rows = read_csv(data)
            if len(rows) != 80 or not all(
                {"reviewer", "reviewed_on", "final_reviewer_basis"} <= set(row) for row in rows
            ):
                raise ValueError("Unexpected supplied decision-sheet columns")
            data = write_csv([
                {("source_review_basis" if key == "final_reviewer_basis" else key): value
                 for key, value in row.items() if key not in {"reviewer", "reviewed_on"}}
                for row in rows
            ])
        INPUT.joinpath(name).write_bytes(data)
    manifest = {
        "status": "supplied_review_inputs_not_gold",
        "source_sha256": {name: digest(data) for name, data in originals.items()},
        "stored_sha256": {name: digest((INPUT / name).read_bytes()) for name in FILES},
        "summary_handling": "Source summary retained by original checksum only; its Italy-text limitation is corrected in the repository reanalysis.",
    }
    (INPUT / "input_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare() -> tuple[dict[Path, bytes], dict]:
    manifest = json.loads((INPUT / "input_manifest.json").read_text(encoding="utf-8"))
    if any(digest((INPUT / name).read_bytes()) != manifest["stored_sha256"][name] for name in FILES):
        raise ValueError("Stored review input differs from import manifest")
    decisions, decided, negative, pages = (
        read_csv((INPUT / name).read_bytes()) for name in
        ("final_test_all80_accept_revise_decisions.csv",
         "final_test_all80_repository_review_decided.csv",
         "negative_corpus_query_audit.csv", "page_text_crosscheck.csv")
    )
    base = read_csv((GOLD / "final_test_all80_repository_review.csv").read_bytes())
    checked = json.loads((GOLD / "final_test_all80_repository_checked.json").read_text(encoding="utf-8"))
    by_id = {row["slot_id"]: row for row in base}
    by_decision = {row["slot_id"]: row for row in decisions}
    by_decided = {row["slot_id"]: row for row in decided}
    if (len(base) != 80 or len(decisions) != 80 or len(decided) != 80 or
            len(by_id) != 80 or set(by_id) != set(by_decision) or set(by_id) != set(by_decided) or
            Counter(row["decision"] for row in decisions) != {"accept": 79, "revise": 1} or
            next(row for row in decisions if row["decision"] == "revise")["slot_id"] != "FT-B2-16" or
            any(row["review_decision"] != "pending_author_approval" for row in base) or
            checked["status"] != "SOURCE_SPANS_VALIDATED_AUTHOR_GOLD_APPROVAL_PENDING"):
        raise ValueError("Decision inventory does not match the pending 80-question register")
    allowed_changes = {
        "complete_span_verified", "answer_fact_coverage_verified", "alternative_sets_checked",
        "negative_search_adjudicated", "review_decision", "review_notes",
    }
    for slot, row in by_decided.items():
        if (row["question"] != by_id[slot]["question"] or
                row["review_decision"] != by_decision[slot]["decision"] or
                row["gold_freeze_status"] != "not_frozen_requires_author_signoff_and_repository_validation" or
                any(row[key] != value for key, value in by_id[slot].items() if key not in allowed_changes)):
            raise ValueError(f"Supplied review changes protected question or source fields: {slot}")
    if len(negative) != 16 or len(pages) != 154 or any(
        row["outcome"] != "no_exact_later_fact_established_by_recorded_audit" or
        row["regex_errors"] or row["sources_scanned"] != "66" for row in negative
    ) or any(row["match_threshold"] != "pass" for row in pages):
        raise ValueError("Supplemental audits are incomplete or contain failures")

    with ZipFile(PREPARED / "batch1_source.zip") as archive:
        prior_audits = json.loads(archive.read("batch1_negative_corpus_audit.json"))
    with ZipFile(PREPARED / "batches234_source.zip") as archive:
        prior_audits.update(json.loads(archive.read("batches234_negative_corpus_audit.json")))
    source_manifest = json.loads((ROOT / "derived/artifacts/candidate/source_manifest.json").read_text(encoding="utf-8"))
    text_by_pdf = {Path(row["path"]).name: Path(row["canonical_text_path"]).name
                   for row in source_manifest}
    repo_spans = read_csv((GOLD / "final_test_all80_span_checks.csv").read_bytes())
    supplied_pages = Counter((row["slot_id"], row["set_id"],
                              text_by_pdf[row["source"]], row["pdf_pages"]) for row in pages)
    checked_pages = Counter((row["slot_id"], row["set_id"], row["source"], row["pdf_pages"])
                            for row in repo_spans if row["set_id"] != "negative_provenance"
                            and row["source"] != "constitution_italy.txt")
    page_label_differences = sum((supplied_pages - checked_pages).values())
    if sum(supplied_pages.values()) != sum(checked_pages.values()) or page_label_differences != 7:
        raise ValueError("Supplied page audit inventory differs from repository check")
    texts = {Path(row["canonical_text_path"]).name:
             (ROOT / row["canonical_text_path"]).read_text(encoding="utf-8")
             for row in source_manifest}
    patterns_checked = 0
    for row in negative:
        slot = row["slot_id"]
        patterns = prior_audits[slot].get("queries", prior_audits[slot].get("term_match_audit", {}))
        hits = {name for pattern in patterns for name, value in texts.items()
                if re.search(pattern, value, re.IGNORECASE)}
        supplied = {"constitution_italy.txt" if name.strip() == "constitution_italy_PDF_canonical"
                    else name.strip() for name in row["hit_files"].split(";") if name.strip()}
        if len(patterns) != int(row["patterns_checked"]) or hits != supplied:
            raise ValueError(f"Negative lexical audit differs from local corpus: {slot}")
        patterns_checked += len(patterns)
    if patterns_checked != 78:
        raise ValueError("Expected 78 negative search patterns")

    set_sizes = []
    for question in checked["questions"]:
        for evidence_set in question.get("complete_evidence_sets", []):
            spans = evidence_set["spans"]
            tokens = sum(len(TOKEN.findall(texts[span["source_text"]][span["start"]:span["end"]]))
                         for span in spans)
            set_sizes.append((question["slot_id"], evidence_set["set_id"], len(spans), tokens))
    if len(set_sizes) != 76 or any(spans > 8 or tokens > 3000 for _, _, spans, tokens in set_sizes):
        raise ValueError("A supplied evidence set exceeds the system packing budget")

    rows = []
    for slot in by_id:
        source = by_decision[slot]
        technical = (
            "Italy Article 24 canonical adjusted-text [9151,9539), raw file hash and PDF p.10 "
            "verified; Germany Article 19(4) span also verified; submitted revision condition resolved"
            if slot == "FT-B2-16" else
            "Italy Article 24 canonical adjusted-text negative provenance now verified"
            if slot == "FT-B1-20" else
            "No conflicting repository source-location finding"
        )
        rows.append({
            "slot_id": slot,
            "supplied_review_decision": source["decision"],
            "repository_resolution": technical,
            "author_gold_decision": "pending",
            "supplied_reason": source["reason"].strip(),
        })
    summary = {
        "supplied_accept": 79, "supplied_revise": 1,
        "technical_revision_resolved": 1,
        "negative_questions": 16, "negative_patterns_reproduced": patterns_checked,
        "page_shingle_checks": len(pages),
        "supplied_page_labels_corrected": page_label_differences,
        "complete_sets": len(set_sizes),
        "largest_set_pack_tokens": max(tokens for _, _, _, tokens in set_sizes),
        "largest_set_spans": max(spans for _, _, spans, _ in set_sizes),
        "author_gold_approved": 0,
    }
    report = f"""# Reanalysis of the supplied final-test evidence review

The supplied review records **79 accept and one revise** across the 80 accepted final-test questions. It is a source-review proposal, not thesis-author gold approval. The accepted question wording and frozen corpus are unchanged.

## Repository reconciliation

- **FT-B2-16:** The sole revision asks for an Italy Article 24 indexed-text offset. The repository already has `constitution_italy.txt` and the canonical 51-page PDF. The complete Italy Article 24 span is `[9151,9539)` on PDF p.10, with raw file and quote hashes checked; the Germany Article 19(4) span is also checked. This removes the stated technical reason for revision. The legal content still awaits thesis-author approval.
- **FT-B1-20:** The supplied review also describes Italy as PDF-only. Its negative provenance span is now anchored to the same canonical indexed text. This remains a corpus-relative negative; no claim is made about an external Italian legal-aid threshold.
- The supplied page shingle audit covers {len(pages)} text-backed answerable spans and omits the Italy span. Seven page-list labels differ from the repository-normalized spans; use the checked page lists. The repository validator's stronger full-span PDF extraction check covers all 155 answerable spans and 27 negative provenance spans. The eight low-overlap shingle rows are therefore not treated as failed source matches.
- The 16 supplied negative audits include {patterns_checked} search expressions. Their reported hit-file sets reproduce on all 66 canonical adjusted texts. This lexical result cannot prove semantic absence; the proposed negative answers remain limited to the frozen corpus.
- All {len(set_sizes)} complete answerable evidence sets fit the project's `pipeline.TOKEN` packing estimate: at most {max(spans for _, _, spans, _ in set_sizes)} spans and {max(tokens for _, _, _, tokens in set_sizes)} tokens, below the eight-span/3,000-token limit. This is the project's packing estimate, not the model's internal tokenizer count.

## Status and next gate

The 79 supplied accepts are retained as review proposals. FT-B2-16's stated technical issue is resolved, making all 80 records ready for thesis-author adjudication. The active gold-decision fields remain pending; no gold set is frozen or used to tune A–D. Review answer coverage, qualifications, alternative sets, and the 16 corpus-relative negative conclusions against the cited PDFs before recording author decisions. Once approved, build a separate hashed gold freeze and then run the common 120-question A–D evaluation.
"""
    return {LEDGER: write_csv(rows), REPORT: report.encode("utf-8")}, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--import-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.import_dir:
        if args.check:
            raise ValueError("--check cannot import new inputs")
        import_inputs(args.import_dir)
    outputs, summary = prepare()
    for path, data in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Reconciled output differs: {path}")
        else:
            path.write_bytes(data)
    print(json.dumps({**summary, "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
