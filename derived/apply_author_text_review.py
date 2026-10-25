"""Apply the 2026-10-25 author PDF/TXT audit to the durable corpus review."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REVIEW = HERE / "review" / "candidates.json"
MANIFEST = HERE / "artifacts" / "candidate" / "source_manifest.json"
SUMMARY = HERE / "review" / "review_inputs" / "pdf_txt_extraction_artifacts_summary_2026-10-25.csv"
DETAILS = HERE / "review" / "review_inputs" / "pdf_txt_extraction_artifacts_details_2026-10-25.csv"
KI105_AUDIT = HERE / "review" / "review_inputs" / "ki105_24_author_fidelity_2026-10-25.csv"
EXPECTED = {
    SUMMARY: "e0fafdd374a637d4a03cf69a074b7c4aeb64a6ff9be285552ca55a9d1cc9840d",
    DETAILS: "96357d9eaf062e8ad5bf527ebc676d15ae2f93151efdc77056d79487329962bd",
    KI105_AUDIT: "f49d6901445837c80512e8c3d1649e781d40446f974898d969e03caec98069ea",
}
CONSTITUTE = "https://www.constituteproject.org/constitutions?lang=en&status=in_force"
COURT = "https://gjk-ks.org/decisions"
DATE = "2026-10-25"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, expected in EXPECTED.items():
        if digest(path) != expected:
            raise RuntimeError(f"Author audit input changed: {path}")
    with SUMMARY.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 65:
        raise RuntimeError("Expected 65 summary rows: 64 included PDFs and the Italy comparison")
    by_name = {r["document_id"].lower().replace(" ", ""): r for r in rows}
    if len(by_name) != len(rows):
        raise RuntimeError("Duplicate author audit document IDs")
    with KI105_AUDIT.open(encoding="utf-8-sig", newline="") as handle:
        ki105_rows = list(csv.DictReader(handle))
    if len(ki105_rows) != 1 or ki105_rows[0]["document_id"] != "KI105/24":
        raise RuntimeError("Expected one KI105/24 supplemental author audit")
    ki105 = ki105_rows[0]
    if (ki105["verdict"] != "PASS_CLEANUP_RECOMMENDED" or
            int(ki105["pdf_pages"]) != 14 or int(ki105["pages_matched"]) != 14 or
            int(ki105["pdf_nonwhitespace_chars"]) != int(ki105["txt_nonwhitespace_chars"])):
        raise RuntimeError("KI105/24 supplemental audit is incomplete or inconsistent")
    manifest = {r["path"]: r for r in json.loads(MANIFEST.read_text(encoding="utf-8"))}
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    applied = []
    missing = []
    for rec in data["records"]:
        if rec["review"]["decision"] != "include":
            continue
        source = rec["review"]["source"]
        if rec["path"] == "resources/constitutions/Italy.pdf":
            source_record = manifest[rec["path"]]
            if (source_record["sha256"] != rec["source_sha256"] or
                    source_record["pages"] != 51 or source_record["indexed_pages"] != [4, 51] or
                    source_record["extraction_method"] != "pypdf_official_court_pdf_v1"):
                raise RuntimeError("New Italy PDF extraction differs from reviewed layout")
            quality = rec["review"]["text_quality"]
            quality.update(checked=True, sample_pages=[4, 5, 13, 51],
                note="The new 51-page Italian Constitutional Court PDF has a readable article body, replacing the old nine-page malformed Constitute download. PDF pages 4, 5, 13, and 51 were inspected; pages 5 and 13 were visually rendered against pypdf extraction, including Article 1 and the 2023 Article 33 amendment footnote. All 48 indexed pages have text. This is an extraction/layout review, not a full page-by-page character audit or legal-content approval.",
                review_method="visual_pdf_sample_and_pypdf_extraction",
                reviewed_on=DATE, adjusted_text_sha256=source_record["canonical_text_sha256"])
            applied.append(rec["path"])
            continue
        collection_url = COURT if rec["kind"] == "judgment" else CONSTITUTE
        source["collection_url"] = collection_url
        source["acquisition_attestation"] = (
            f"Thesis author, {DATE}: downloaded the English PDF from this site's decisions/"
            "constitution listing. The listing is not the exact per-document file URL."
            if rec["origin"] == "resources_pdf" else
            f"Thesis author, {DATE}: Constitute was the source site; the replacement XML has separate provenance."
        )
        if rec["origin"] == "resources_pdf":
            if not rec["review"]["identifiers_checked"]:
                raise RuntimeError(f"Filename identity was not attested: {rec['path']}")
            source["checked"] = True
            source["matched_identifiers"] = True
            if source.get("byte_match"):
                source["provenance_method"] = "downloaded_official_pdf_exact_sha256_and_first_page"
            else:
                source["provenance_method"] = "thesis_author_collection_download_and_filename_check"
                source["note"] = (
                    f"Thesis author, {DATE}: downloaded this English PDF from the "
                    f"{collection_url} listing and checked its filename identity "
                    "against the document. The immutable local file is SHA-256 pinned; "
                    "the individual download URL and byte identity with a live site "
                    "copy were not independently established."
                )
        name = Path(rec["path"]).stem
        key = name.lower().replace("-", "/") if rec["kind"] == "judgment" else name.lower()
        if key == "czech":
            key = "czechrepublic"
        row = by_name.get(key)
        if row is None:
            if rec["path"] == "resources/constitutional_court_decisions/KI105-24.pdf":
                source_record = manifest[rec["path"]]
                if source_record["pages"] != int(ki105["pdf_pages"]) or source_record["indexed_pages"] != [1, 14]:
                    raise RuntimeError("KI105/24 page count differs from supplemental audit")
                quality = rec["review"]["text_quality"]
                prior_note = quality["note"].split(" Thesis-author supplemental PDF/TXT audit", 1)[0].strip()
                quality.update(checked=True, sample_pages=list(range(1, 15)),
                    note=(prior_note + " Thesis-author supplemental PDF/TXT audit 2026-10-25: "
                          "14/14 pages matched, 32,301 non-whitespace characters on each side, "
                          "with no missing or changed non-whitespace text. The audit reports "
                          "28 split words, one split number, 27 other inserted whitespace boundaries, "
                          "13 page-number artifacts, one source-document issue, and 69 total "
                          "extraction artifacts. Formatting noise and the previously flagged "
                          "source-title discrepancy remain; this is not a legal-attribution check."),
                    review_method="thesis_author_supplemental_pdf_txt_page_audit",
                    reviewed_on=DATE, audit_supplement_sha256=EXPECTED[KI105_AUDIT],
                    audited_status=ki105["verdict"],
                    adjusted_text_sha256=source_record["canonical_text_sha256"])
                applied.append(rec["path"])
                continue
            missing.append(rec["path"])
            continue
        if row["content_fidelity_status"].startswith("FAIL"):
            raise RuntimeError(f"Included PDF failed author fidelity audit: {rec['path']}")
        source_record = manifest[rec["path"]]
        pdf_pages = int(row["pdf_pages"])
        if pdf_pages != source_record["pages"]:
            raise RuntimeError(f"PDF page count differs: {rec['path']}")
        first, last = source_record["indexed_pages"]
        if int(row["content_pages_compared"]) != last - first + 1:
            raise RuntimeError(f"Compared-page count differs: {rec['path']}")
        quality = rec["review"]["text_quality"]
        status = row["content_fidelity_status"]
        note = (f"Thesis-author PDF/TXT page audit {DATE}, summary/details CSVs: {status}; "
                f"{row['content_pages_compared']} indexed pages compared with original PDF. "
                f"{row['notes'].strip()} "
                "The audit checks text presence and documented extraction artifacts; it does not establish legal attribution or source-version authority.")
        if row["extra_text_tokens"].strip().isdigit() and int(row["extra_text_tokens"]) > 0:
            note += " The audited stray fragment(s) were removed by candidate_pipeline.py from the adjusted constitution text."
        if key == "austria":
            note += " All 80 contaminated footer labels were removed from adjusted constitution text."
        quality.update(checked=True, sample_pages=list(range(first, last + 1)),
            note=note, review_method="thesis_author_pdf_txt_page_audit", reviewed_on=DATE,
            audit_summary_sha256=EXPECTED[SUMMARY], audit_details_sha256=EXPECTED[DETAILS],
            audited_status=status, adjusted_text_sha256=source_record["canonical_text_sha256"])
        applied.append(rec["path"])
    if missing or len(applied) != 66:
        raise RuntimeError(f"Unexpected audit coverage: applied={len(applied)}, missing={missing}")
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if REVIEW.read_text(encoding="utf-8") != payload:
            raise RuntimeError("Durable review differs from author CSV application")
    else:
        REVIEW.write_text(payload, encoding="utf-8")
    print(json.dumps({"text_quality_reviewed": len(applied), "missing_author_csv": missing,
                      "collection_pdf_attestations": 65, "italy_direct_pdf": 1,
                      "checked": args.check}, indent=2))


if __name__ == "__main__":
    main()
