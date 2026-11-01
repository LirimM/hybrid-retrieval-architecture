"""Validate the supplied 80-question gold-review leads against the frozen repo.

This certifies source locations and character offsets, not legal sufficiency or gold.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from candidate_pipeline import extract_pages


ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
INPUT = BENCH / "review_inputs/final_test_gold_prepared_2026-11-01"
OUTPUT = BENCH / "gold_candidates/final_test_2026-11-01"
ARCHIVES = (INPUT / "batch1_source.zip", INPUT / "batches234_source.zip")
JSON_OUT = OUTPUT / "final_test_all80_repository_checked.json"
CSV_OUT = OUTPUT / "final_test_all80_repository_review.csv"
REPORT_OUT = OUTPUT / "final_test_all80_repository_check.md"
SPAN_OUT = OUTPUT / "final_test_all80_span_checks.csv"
B1_GUIDE = INPUT / "batch1_supplied_focused_review.md"
B234_GUIDE = INPUT / "batches234_supplied_focused_review.md"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compact(value: str) -> str:
    return "".join(value.split()).casefold()


def load_zip(path: Path) -> dict[str, bytes]:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or any(
            name.startswith("/") or "\\" in name or "/" in name or
            name in {".", ".."} for name in names
        ):
            raise ValueError(f"Unsafe ZIP member names: {path}")
        return {name: archive.read(name) for name in names}


def normalize_special(slot: str, text_name: str, text: str, start: int | None,
                      end: int | None) -> tuple[int, int]:
    if text_name == "constitution_italy.txt":
        if slot not in {"FT-B1-20", "FT-B2-16"}:
            raise ValueError(f"Unexpected Italy source: {slot}")
        a = text.index("Art. 24\n")
        return a, text.index("\nArt. 25", a)
    if slot == "FT-B1-14" and text_name == "constitution_austria.txt":
        a = text.index("Art 7\n1.", 3000, 3700)
        return a, text.index("\n2.", a)
    if slot == "FT-B2-20" and text_name == "constitution_austria.txt":
        a = text.index("Art 8\n1.", 4200, 4600)
        return a, text.index("\nArt 8a", a)
    if slot == "FT-B2-14" and text_name == "constitution_france.txt":
        a = text.index("ARTICLE 66\n", 49000, 49400)
        return a, text.index("\nTitle IX.", a)
    if slot == "FT-B3-16" and text_name == "constitution_france.txt":
        a = text.index("Article 11\n", 77000, 77400)
        return a, text.index("\nArticle 12", a)
    if not isinstance(start, int) or not isinstance(end, int):
        raise ValueError(f"Missing adjusted-text offsets: {slot} {text_name}")
    return start, end


def prepare() -> tuple[dict[Path, bytes], dict]:
    batch1, later = (load_zip(path) for path in ARCHIVES)
    b1 = json.loads(batch1["final_test_batch1_complete_evidence_sets.json"])
    b234 = json.loads(later["final_test_batches234_complete_evidence_sets.json"])
    combined = json.loads(later["final_test_gold_evidence_review_all80_prepared.json"])
    register = json.loads((BENCH / "final_test_candidate_register.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "derived/artifacts/candidate/source_manifest.json").read_text(encoding="utf-8"))
    docs_by_text = {Path(row["canonical_text_path"]).name: row for row in manifest}
    slots = {row["slot_id"]: row for row in register["slots"]}
    original = combined["questions"]
    if (len(b1["questions"]) != 20 or len(b234["questions"]) != 60 or
            original[:20] != b1["questions"] or original[20:] != b234["questions"] or
            len(original) != 80 or {row["slot_id"] for row in original} != set(slots) or
            combined["candidate_register_sha256"] != register["candidate_register_sha256"] or
            combined["frozen_corpus_hash"] != register["corpus_hash"] or
            any(row["question"] != slots[row["slot_id"]]["question"] or
                (row["type"] == "answerable") != slots[row["slot_id"]]["answerable"]
                for row in original)):
        raise ValueError("Prepared packages differ from each other or the accepted register")

    # The supplied question-review decisions remain pending; repository checks do
    # not silently convert a proposal into thesis-author gold approval.
    b1_decisions = list(csv.DictReader(io.StringIO(
        batch1["final_test_batch1_review_decisions.csv"].decode("utf-8-sig"))))
    later_decisions = list(csv.DictReader(io.StringIO(
        later["final_test_batches234_author_decisions.csv"].decode("utf-8-sig"))))
    if (len(b1_decisions) != 20 or len(later_decisions) != 60 or
            {r["slot_id"] for r in [*b1_decisions, *later_decisions]} != set(slots) or
            any(r["author_decision"] != "pending" for r in [*b1_decisions, *later_decisions])):
        raise ValueError("Author decisions are missing, altered, or prematurely approved")

    # Reproduce the supplied lexical negative-search audit on all 66 local
    # canonical texts. Matching hits are useful evidence for author review,
    # but cannot certify semantic absence from the corpus.
    negative_audits = {
        **json.loads(batch1["batch1_negative_corpus_audit.json"]),
        **json.loads(later["batches234_negative_corpus_audit.json"]),
    }
    if len(negative_audits) != 16:
        raise ValueError("Expected 16 negative-question search audits")
    all_texts = {
        name: (ROOT / row["canonical_text_path"]).read_text(encoding="utf-8")
        for name, row in docs_by_text.items()
    }
    negative_patterns_checked = 0
    for slot, audit in negative_audits.items():
        patterns = audit.get("queries", audit.get("term_match_audit", {}))
        if slot not in slots or not patterns:
            raise ValueError(f"Missing negative search patterns: {slot}")
        for pattern, prepared_hits in patterns.items():
            regex = re.compile(pattern, re.IGNORECASE)
            local_hits = {name for name, value in all_texts.items() if regex.search(value)}
            expected_hits = {
                "constitution_italy.txt" if hit["source"] == "constitution_italy.pdf_extracted"
                else hit["source"] for hit in prepared_hits
            }
            if local_hits != expected_hits:
                raise ValueError(f"Negative search hit-set mismatch: {slot} {pattern}")
            negative_patterns_checked += 1

    pdf_cache: dict[str, list[str]] = {}
    text_cache: dict[str, str] = {}
    validations: list[dict] = []
    fixed = copy.deepcopy(original)

    def validate_span(slot: str, set_id: str, span: dict) -> None:
        prepared_text = span.get("source_text")
        text_name = prepared_text or "constitution_italy.txt"
        doc = docs_by_text.get(text_name)
        if doc is None or Path(doc["path"]).name != span["source_pdf"]:
            raise ValueError(f"Source mapping differs: {slot} {text_name}")
        pdf_path = ROOT / doc["path"]
        text_path = ROOT / doc["canonical_text_path"]
        if digest(pdf_path.read_bytes()) != doc["sha256"] or \
                digest(text_path.read_bytes()) != doc["canonical_text_sha256"]:
            raise ValueError(f"Frozen source bytes differ: {slot} {text_name}")
        text = text_cache.setdefault(text_name, text_path.read_text(encoding="utf-8"))
        external_norm_hash = span.get("source_text_sha256")
        norm_hash = digest(text.encode("utf-8"))
        start, end = normalize_special(slot, text_name, text, span.get("start"), span.get("end"))
        if not 0 <= start < end <= len(text):
            raise ValueError(f"Invalid character interval: {slot} {text_name}")
        if prepared_text and (slot, text_name) not in {
            ("FT-B1-14", "constitution_austria.txt"),
            ("FT-B2-20", "constitution_austria.txt"),
            ("FT-B2-14", "constitution_france.txt"),
            ("FT-B3-16", "constitution_france.txt"),
        } and digest(text[start:end].encode("utf-8")) != span["quote_sha256"]:
            raise ValueError(f"Prepared quote differs from indexed text: {slot} {text_name}")

        old_start, old_end = span.get("start"), span.get("end")
        old_pages = span.get("pdf_pages", [])
        special_reanchored = (old_start, old_end) != (start, end)
        # Remove page-break/page-number artifacts at a span's edge. They can
        # make a page-16 quotation appear to need page 17 in the source text.
        while start < end and text[start].isspace():
            start += 1
        while start < end and text[end - 1].isspace():
            end -= 1
        tail = re.search(r"\s*\f\s*\d+\s*$", text[start:end])
        if tail:
            end = start + tail.start()
            while start < end and text[end - 1].isspace():
                end -= 1
        if not start < end:
            raise ValueError(f"Empty trimmed interval: {slot} {text_name}")

        def pages_for(a: int, b: int) -> list[int]:
            return list(range(text.count("\f", 0, a) + 1,
                              text.count("\f", 0, b - 1) + 2))

        def pdf_text(pages: list[int]) -> str:
            key = str(pdf_path)
            if key not in pdf_cache:
                pdf_cache[key] = extract_pages(doc.copy())
            source_pages = pdf_cache[key]
            if any(page < 1 or page > len(source_pages) for page in pages):
                raise ValueError(f"PDF page out of range: {slot} {pages}")
            return "".join(source_pages[page - 1] for page in pages)

        pages = pages_for(start, end)
        if compact(text[start:end]) not in compact(pdf_text(pages)):
            # The supplied ranges sometimes end with a source page delimiter
            # and the next page's printed number, without substantive text.
            marker = text.rfind("\f", start, end)
            if marker < 0 or compact(text[start:marker].rstrip()) not in compact(pdf_text(pages_for(start, marker))):
                raise ValueError(f"Complete span absent from original PDF pages: {slot} {text_name} {pages}")
            end = marker
            while start < end and text[end - 1].isspace():
                end -= 1
            pages = pages_for(start, end)
        quote = text[start:end]
        if compact(quote) not in compact(pdf_text(pages)):
            raise ValueError(f"Final quote absent from original PDF: {slot} {text_name}")
        span.update({
            "source_text": text_name, "source_text_sha256": norm_hash,
            "repository_file_sha256": doc["canonical_text_sha256"],
            "start": start, "end": end, "pdf_pages": pages,
            "quote_sha256": digest(quote.encode("utf-8")),
            "quote_preview": " ".join(quote.split())[:400],
            "repository_validation": "exact_adjusted_span_and_full_pdf_text_match",
        })
        if external_norm_hash != norm_hash:
            span["prepared_source_text_sha256"] = external_norm_hash
        if (old_start, old_end) != (start, end):
            span["prepared_start"] = old_start
            span["prepared_end"] = old_end
        if old_pages != pages:
            span["prepared_pdf_pages"] = old_pages
        if "exact_adjusted_text_unavailable" in span:
            span["exact_adjusted_text_unavailable"] = False
        validations.append({"slot_id": slot, "set_id": set_id,
                            "source": text_name, "start": start, "end": end,
                            "prepared_start": old_start, "prepared_end": old_end,
                            "pdf_pages": ",".join(map(str, pages)),
                            "prepared_pdf_pages": ",".join(map(str, old_pages)),
                            "prepared_offset_changed": (old_start, old_end) != (start, end),
                            "special_reanchored": special_reanchored,
                            "prepared_text_hash_changed": external_norm_hash != norm_hash,
                            "full_pdf_text_match": True})

    for question in fixed:
        slot = question["slot_id"]
        for evidence_set in question.get("complete_evidence_sets", []):
            for span in evidence_set["spans"]:
                validate_span(slot, evidence_set["set_id"], span)
        negative_spans = question.get("negative_provenance_spans", [])
        if not negative_spans and question["type"] != "answerable":
            negative_spans = question["negative_corpus_audit"]["negative_provenance_spans"]
        for span in negative_spans:
            validate_span(slot, "negative_provenance", span)
        question["repository_span_status"] = "source_location_validated_not_gold"
        if slot in {"FT-B1-20", "FT-B2-16"}:
            question["repository_note"] = (
                "Italy Article 24 adjusted-text span [9151,9539) is now resolved "
                "against the frozen 51-page repository PDF and canonical text.")
            question["evidence_review_note"] = question["evidence_review_note"].replace(
                "Italy adjusted-text file unavailable; PDF page span only.",
                "Italy adjusted-text span resolved in repository.").replace(
                "Italy adjusted-text unavailable; PDF page span only.",
                "Italy adjusted-text span resolved in repository.").replace(
                "Italy adjusted-text file unavailable;",
                "Italy adjusted-text span resolved in repository.")
        if question["type"] != "answerable":
            question["negative_scope"] = "not established in frozen 66-document corpus; no wider-world absence claim"

    counts = Counter(row["set_id"] == "negative_provenance" for row in validations)
    if len(validations) < 177 or sum(q["type"] == "answerable" for q in fixed) != 64:
        raise ValueError("Evidence or negative provenance inventory is incomplete")
    out = {
        "schema": "final_test_repository_checked_review_v1",
        "status": "SOURCE_SPANS_VALIDATED_AUTHOR_GOLD_APPROVAL_PENDING",
        "corpus_hash": register["corpus_hash"],
        "candidate_register_sha256": register["candidate_register_sha256"],
        "input_zip_sha256": {path.name: digest(path.read_bytes()) for path in ARCHIVES},
        "offset_semantics": "Unicode Python character positions [start,end) in adjusted text read with universal newline normalization; repository_file_sha256 pins raw on-disk bytes",
        "source_span_count": len(validations),
        "answerable_evidence_spans": counts[False],
        "negative_provenance_spans": counts[True],
        "question_count": 80,
        "gold_decisions_approved": 0,
        "questions": fixed,
    }
    review = list(csv.DictReader(io.StringIO(
        later["final_test_gold_focus_review_all80_prepared.csv"].decode("utf-8-sig"))))
    if len(review) != 80 or {r["slot_id"] for r in review} != set(slots) or any(
        r["question"] != slots[r["slot_id"]]["question"] or
        r["review_decision"] not in {"pending", "pending_author_approval"}
        for r in review
    ):
        raise ValueError("Combined focused review differs from accepted wordings or pending decisions")
    for row in review:
        row["repository_span_check"] = "pass_not_gold"
        row["review_notes"] = row["review_notes"].replace(
            "Italy adjusted-text file unavailable", "Italy adjusted-text span resolved in repository")
        if row["slot_id"] in {"FT-B1-20", "FT-B2-16"}:
            row["exact_offsets_prepared"] = "yes_repository_checked"
            row["review_notes"] = row["review_notes"].replace(
                "Italy adjusted-text unavailable; PDF page span only.",
                "Italy adjusted-text span resolved in repository.")
        if row["slot_id"] == "FT-B1-01":
            row["pdf_evidence"] = "KI196-21.pdf p.18 §§68–69; p.19 §74; p.21 operative II–IV"
        elif row["slot_id"] == "FT-B1-06":
            row["pdf_evidence"] = "KI49-20.pdf p.18 §83 (Article 24 not examined); p.19 §84 (Article 31 violation)"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(review[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(review)
    corrections = [v for v in validations if v["prepared_offset_changed"]]
    reanchored = [v for v in validations if v["special_reanchored"]]
    pages_changed = [v for v in validations if v["prepared_pdf_pages"] != v["pdf_pages"]]
    mismatched = [v for v in validations if v["prepared_text_hash_changed"]]
    report = [
        "# Final-test repository-side evidence check", "",
        "All 80 accepted question wordings match the candidate register. The two supplied ZIPs contain 64 answerable and 16 corpus-relative negative review proposals. No author gold decision has been made.", "",
        f"- Complete answerable evidence spans checked: {counts[False]}",
        f"- Negative provenance spans checked: {counts[True]}",
        f"- Prepared offsets normalized for whitespace or source page markers: {len(corrections)}; substantive reanchors: {len(reanchored)}",
        f"- PDF page lists corrected after span normalization: {len(pages_changed)}",
        f"- Prepared normalized text hashes that differed: {len(mismatched)}",
        "- Every resulting character span matches the frozen adjusted-text file and full extracted text on its original PDF page(s). Raw text file hashes are pinned separately because Windows line endings differ from the recovered normalized-text hashes.",
        "- Italy Article 24 is resolved against the repository's 51-page PDF and `constitution_italy.txt`; the package's missing-text caveat no longer applies.",
        "- The supplied PDF page-text hashes were not reproduced byte-for-byte with this Python extractor; the original PDF bytes and complete supporting span text were checked independently.",
        "- The 16 negative search audits are retained as review leads. Source-location validation cannot prove that no other passage answers a negative question.",
        f"- Reproduced {negative_patterns_checked} supplied negative-search regex hit sets across all 66 local canonical texts; this is a lexical audit, not semantic absence certification.",
        "- Correct the KI196/21 operative-clause citation to PDF p.21 and KI49/20 Article 24 non-examination to §83 on PDF p.18 in the eventual gold record. These corrections do not change the question wording or accepted register fingerprint.",
        "- The Article 224 comparison, Article 25 circumstances, TAK draft translation, wage-period and licence-date guards remain in the supplied author review notes for legal approval.",
        "- Do not use these proposed gold facts or spans to tune systems A–D or build the graph before author adjudication and gold freeze.", "",
        "## Substantive reanchors", "",
        "| Slot | Set | Text | Prepared → checked range | PDF pages |",
        "|---|---|---|---|---|",
    ]
    for v in reanchored:
        report.append(f"| {v['slot_id']} | {v['set_id']} | {v['source']} | [{v['prepared_start']},{v['prepared_end']}) → [{v['start']},{v['end']}) | {v['pdf_pages']} |")
    report.append("")
    span_stream = io.StringIO(newline="")
    span_writer = csv.DictWriter(span_stream, fieldnames=list(validations[0]), lineterminator="\n")
    span_writer.writeheader()
    span_writer.writerows(validations)
    outputs = {
        JSON_OUT: (json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        CSV_OUT: stream.getvalue().encode("utf-8"),
        REPORT_OUT: "\n".join(report).encode("utf-8"),
        SPAN_OUT: span_stream.getvalue().encode("utf-8"),
        B1_GUIDE: batch1["final_test_batch1_focused_author_review.md"],
        B234_GUIDE: later["final_test_batches234_focused_author_review.md"],
    }
    return outputs, {"questions": 80, "answerable_spans": counts[False],
                     "negative_provenance_spans": counts[True],
                     "normalized_offsets": len(corrections), "substantive_reanchors": len(reanchored),
                     "page_lists_corrected": len(pages_changed),
                     "text_hash_differences": len(mismatched),
                     "negative_patterns_checked": negative_patterns_checked,
                     "gold_approved": 0}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, summary = prepare()
    for path, data in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Repository-side review output differs: {path}")
        else:
            path.write_bytes(data)
    print(json.dumps({**summary, "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
