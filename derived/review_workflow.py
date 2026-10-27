"""Durable candidate review and guarded source-corpus freeze.

The audit CSV is reproducible screening output. Human/source-checked decisions
live separately in derived/review/candidates.json and are never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REVIEW = HERE / "review" / "candidates.json"
FREEZE = HERE / "review" / "final_corpus_manifest.json"
VERSION = 1


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sources() -> dict[str, dict]:
    inventory = json.loads((HERE / "audit" / "inventory.json").read_text(encoding="utf-8"))["records"]
    result = {row["path"]: {"sha256": row["sha256"], "kind": row["kind"],
                            "origin": "resources_pdf", "screening": row} for row in inventory}
    return result


def seed() -> dict:
    expected = sources()
    pilot = {r["path"]: r for r in json.loads((HERE / "pilot_review.json").read_text(encoding="utf-8"))["documents"]}
    records = []
    for path, source in sorted(expected.items()):
        screen = source["screening"]
        provisional = pilot.get(path, {})
        review = {
            "decision": "pending", "reason": "", "decision_evidence": "",
            "identifiers_checked": False,
            "source": {"url": provisional.get("source_url") or screen.get("source_url"),
                       "checked": False, "matched_identifiers": False,
                       "record_url": None, "note": ""},
            "dates": {"decision_date": provisional.get("decision_date"),
                      "publication_date": provisional.get("publication_date"),
                      "publication_unknown_reason": "", "effective_date": provisional.get("effective_date"),
                      "effective_unknown_reason": "", "amendments_through": provisional.get("amendments_through"),
                      "revision_label": provisional.get("revision_label") or screen.get("revision_label"),
                      "checked": False, "evidence": ""},
            "translation": {"status": provisional.get("translation_status") or
                            ("unofficial" if screen.get("unofficial_translation_label") else "unknown"),
                            "checked": False, "evidence": ""},
            "text_quality": {"checked": False, "sample_pages": [],
                             "attribution_checked": False, "note": provisional.get("quality_note", "")},
            "legal_content": {"checked": False, "articles": [], "rights": [], "issues": [],
                              "findings": [], "remedies": [], "case_citations": [],
                              "distinct_contribution": "", "note": ""},
        }
        record = {"path": path, "kind": source["kind"], "origin": source["origin"],
                  "source_sha256": source["sha256"],
                  "canonical_text_path": source.get("canonical_text_path"),
                  "canonical_text_sha256": source.get("canonical_text_sha256"),
                  "case_ids": screen.get("case_ids_on_first_two_pages", []),
                  "duplicate_of": None, "replaces": None,
                  "screening": {"first_pages_date_mention_unverified": screen.get("first_page_date_as_printed"),
                                "article_numbers_mentioned_unverified": screen.get("article_numbers_mentioned", []),
                                "empty_pages": screen.get("empty_pages", []),
                                "pdf_generated_as_printed": screen.get("pdf_generated_as_printed"),
                                "subsequently_amended_label": screen.get("subsequently_amended_label") or
                                screen.get("subsequently_amended", False),
                                "development_pilot": path in pilot},
                  "review": review}
        if path.endswith("KI185-23.pdf"):
            record["duplicate_of"] = "resources/constitutional_court_decisions/KI184-23.pdf"
            review.update(decision="exclude", reason="Byte-identical joined KI184/23–KI185/23 judgment; retain both identifiers on one selected record if included.",
                          decision_evidence="SHA-256 equals resources/constitutional_court_decisions/KI184-23.pdf in audit/inventory.json")
        records.append(record)
    return {"schema_version": VERSION, "scope": "final_corpus_candidate_review",
            "instructions": "Screening fields are unverified suggestions. Edit review fields; never infer a checked status from the pilot index.",
            "records": records}


def safe_source_path(rel: str) -> Path:
    path = (ROOT / rel).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Source path escapes repository: {rel}")
    return path


def valid_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def has_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def as_dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


@lru_cache(maxsize=512)
def normalized_page(rel: str, page: int) -> str:
    content = PdfReader(str(safe_source_path(rel))).pages[page - 1].extract_text() or ""
    return " ".join(content.split()).casefold()


def issues(review_data: dict, *, include_annotations: bool = False) -> list[str]:
    errors = []
    expected = sources()
    records = review_data.get("records")
    if review_data.get("schema_version") != VERSION or not isinstance(records, list):
        return ["Review schema version or records list is invalid"]
    paths = [r.get("path") for r in records if isinstance(r, dict)]
    if len(paths) != len(records) or any(not isinstance(path, str) for path in paths):
        errors.append("Every candidate needs a string path")
    valid_paths = {path for path in paths if isinstance(path, str)}
    if len(paths) != len(set(paths)):
        errors.append("Duplicate candidate paths in review file")
    missing = sorted(set(expected) - valid_paths)
    extra = sorted(valid_paths - set(expected))
    if missing: errors.append(f"Missing candidate records: {', '.join(missing)}")
    if extra: errors.append(f"Unexpected candidate records: {', '.join(extra)}")
    included_by_hash = defaultdict(list)
    for row in records:
        if not isinstance(row, dict) or row.get("path") not in expected:
            continue
        rel = row["path"]
        source = expected[rel]
        prefix = rel + ": "
        if row.get("kind") != source["kind"] or row.get("origin") != source["origin"]:
            errors.append(prefix + "kind or origin differs from inventory")
        try:
            current_hash = digest(safe_source_path(rel))
        except (OSError, ValueError) as exc:
            errors.append(prefix + f"source inaccessible: {exc}")
            continue
        if row.get("source_sha256") != source["sha256"] or current_hash != source["sha256"]:
            errors.append(prefix + "source SHA-256 changed")
        if source["origin"] == "adjusted_source":
            canonical_path = source["canonical_text_path"]
            if row.get("canonical_text_path") != canonical_path or \
               row.get("canonical_text_sha256") != source["canonical_text_sha256"] or \
               digest(safe_source_path(canonical_path)) != source["canonical_text_sha256"]:
                errors.append(prefix + "adjusted canonical text SHA-256 changed")
        review = as_dict(row.get("review"))
        decision = review.get("decision")
        if decision not in {"pending", "include", "exclude"}:
            errors.append(prefix + "decision must be pending, include, or exclude")
            continue
        if decision == "pending":
            errors.append(prefix + "selection remains pending")
            continue
        if not has_text(review.get("reason")) or not has_text(review.get("decision_evidence")):
            errors.append(prefix + "decision requires reason and evidence")
        if row.get("duplicate_of"):
            other = row["duplicate_of"]
            if other not in expected or expected[other]["sha256"] != source["sha256"]:
                errors.append(prefix + "duplicate link does not match source hash")
            if decision != "exclude":
                errors.append(prefix + "duplicate copy must be excluded")
        if rel.endswith("KI185-23.pdf") and row.get("duplicate_of") != \
           "resources/constitutional_court_decisions/KI184-23.pdf":
            errors.append(prefix + "joined-judgment duplicate link is required")
        if decision == "exclude":
            continue
        included_by_hash[source["sha256"]].append(rel)
        metadata = as_dict(review.get("source"))
        byte_match = as_dict(metadata.get("byte_match"))
        if byte_match and (byte_match.get("method") != "downloaded_official_pdf_exact_sha256_and_first_page" or
                           byte_match.get("sha256") != source["sha256"] or
                           not valid_date(byte_match.get("checked_on")) or
                           not str(metadata.get("url", "")).startswith("https://gjk-ks.org/")):
            errors.append(prefix + "official PDF byte-match evidence is inconsistent")
        method = metadata.get("provenance_method")
        source_ok = metadata.get("checked") is True and metadata.get("matched_identifiers") is True and \
            has_text(metadata.get("note"))
        if method == "thesis_author_collection_download_and_filename_check":
            expected_site = "https://gjk-ks.org/decisions" if source["kind"] == "judgment" else \
                "https://www.constituteproject.org/constitutions?lang=en&status=in_force"
            source_ok = source_ok and source["origin"] == "resources_pdf" and \
                review.get("identifiers_checked") is True and \
                metadata.get("collection_url") == expected_site and \
                has_text(metadata.get("acquisition_attestation"))
        elif method == "downloaded_official_pdf_exact_sha256_and_first_page":
            source_ok = source_ok and bool(byte_match) and \
                str(metadata.get("url", "")).startswith("https://gjk-ks.org/")
        elif method == "verified_source_record":
            source_ok = source_ok and str(metadata.get("url", "")).startswith("https://") and \
                str(metadata.get("record_url", "")).startswith("https://")
        elif method == "author_named_direct_pdf_and_document_match":
            source_ok = source_ok and source["origin"] == "resources_pdf" and \
                review.get("identifiers_checked") is True and \
                str(metadata.get("url", "")).startswith("https://www.cortecostituzionale.it/") and \
                has_text(metadata.get("acquisition_attestation"))
        else:
            source_ok = False
        if not source_ok:
            errors.append(prefix + "included source needs checked provenance by an accepted method")
        dates = as_dict(review.get("dates"))
        gazette_check = as_dict(dates.get("gazette_check"))
        if gazette_check and (gazette_check.get("method") != "gazette_act_number_and_date_plus_local_operative_clause" or
                              gazette_check.get("record_url") != metadata.get("record_url") or
                              gazette_check.get("decision_date") != dates.get("decision_date") or
                              gazette_check.get("publication_date") != dates.get("publication_date") or
                              not isinstance(gazette_check.get("operative_page"), int) or
                              not valid_date(gazette_check.get("checked_on"))):
            errors.append(prefix + "Gazette publication evidence is inconsistent")
        if dates.get("checked") is not True or not has_text(dates.get("evidence")):
            errors.append(prefix + "dates/version need explicit checked evidence")
        if source["kind"] == "judgment":
            filename_id = re.fullmatch(r"KI(\d+)-(\d{2})", Path(rel).stem, re.I)
            if filename_id:
                primary_id = f"KI{int(filename_id.group(1)):02d}/{filename_id.group(2)}"
                expected_ids = {primary_id, "KI185/23"} if rel.endswith("KI184-23.pdf") else {primary_id}
                case_ids = row.get("case_ids") if isinstance(row.get("case_ids"), list) else []
                if set(case_ids) != expected_ids:
                    errors.append(prefix + "judgment case IDs differ from cover identity; screening may contain cited cases")
            if not valid_date(dates.get("decision_date")):
                errors.append(prefix + "judgment decision_date needs verified ISO date")
            if not valid_date(dates.get("publication_date")) and not has_text(dates.get("publication_unknown_reason")):
                errors.append(prefix + "publication_date or documented unknown reason required")
            if not row.get("case_ids") or review.get("identifiers_checked") is not True:
                errors.append(prefix + "judgment case identifiers need verification")
            if rel.endswith("KI184-23.pdf") and \
               not {"KI184/23", "KI185/23"}.issubset(set(row.get("case_ids", []))):
                errors.append(prefix + "joined judgment must retain both case identifiers")
        else:
            if not has_text(dates.get("revision_label")) or not (
                    has_text(dates.get("amendments_through")) or
                    has_text(dates.get("amendments_unknown_reason"))):
                errors.append(prefix + "constitution revision and amendment coverage or documented unknown required")
            if not valid_date(dates.get("effective_date")) and not has_text(dates.get("effective_unknown_reason")):
                errors.append(prefix + "effective_date or documented unknown reason required")
        translation = as_dict(review.get("translation"))
        if translation.get("checked") is not True or not has_text(translation.get("status")) or \
           not has_text(translation.get("evidence")):
            errors.append(prefix + "translation status needs checked evidence")
        quality = as_dict(review.get("text_quality"))
        if quality.get("checked") is not True or not quality.get("sample_pages") or \
           not has_text(quality.get("note")):
            errors.append(prefix + "text quality needs page samples and note")
        if include_annotations and source["kind"] == "judgment" and quality.get("attribution_checked") is not True:
            errors.append(prefix + "judgment attribution boundaries need review")
        if quality.get("sample_pages") and not isinstance(quality["sample_pages"], list):
            errors.append(prefix + "text-quality samples must be a list")
        if source["origin"] == "resources_pdf" and isinstance(quality.get("sample_pages"), list):
            pages = source["screening"]["pages"]
            if any(not isinstance(page, int) or not 1 <= page <= pages for page in quality["sample_pages"]):
                errors.append(prefix + "text-quality page sample is outside source PDF")
        content = as_dict(review.get("legal_content"))
        if include_annotations and (content.get("checked") is not True or not content.get("articles")):
            errors.append(prefix + "legal content needs checked articles")
        if include_annotations and source["kind"] == "judgment" and not content.get("findings"):
            errors.append(prefix + "judgment needs reviewed scoped findings")
        if include_annotations and source["kind"] == "judgment":
            findings = content.get("findings") if isinstance(content.get("findings"), list) else []
            for finding in findings:
                if not isinstance(finding, dict) or not all(has_text(finding.get(k)) for k in
                    ("article", "issue", "outcome", "attribution", "quote")) or \
                   not isinstance(finding.get("page"), int):
                    errors.append(prefix + "each finding needs article, issue, outcome, attribution, page, and exact quote")
                    continue
                if finding["attribution"] != "court_finding" or finding["outcome"] not in \
                   {"violation", "no_violation", "not_examined_separately", "inadmissible", "other"}:
                    errors.append(prefix + "finding needs a scoped court attribution and valid outcome")
                page = finding["page"]
                if source["origin"] == "resources_pdf":
                    if not 1 <= page <= source["screening"]["pages"]:
                        errors.append(prefix + "finding page is outside source PDF")
                    elif len(finding["quote"].strip()) < 15 or \
                         " ".join(finding["quote"].split()).casefold() not in normalized_page(rel, page):
                        errors.append(prefix + "finding quote not found on the cited source page")
                    if page not in (quality.get("sample_pages") if isinstance(quality.get("sample_pages"), list) else []):
                        errors.append(prefix + "finding page must be included in text-quality samples")
    for digest_value, linked in included_by_hash.items():
        if len(linked) > 1:
            errors.append("Same source hash included more than once: " + ", ".join(linked))
    selected = [r for r in records if isinstance(r, dict) and as_dict(r.get("review")).get("decision") == "include"]
    if not any(r.get("kind") == "judgment" for r in selected):
        errors.append("Final corpus needs at least one reviewed judgment")
    if not any(r.get("path") == "resources/constitutions/Kosovo.pdf" for r in selected):
        errors.append("Final corpus needs the reviewed primary Kosovo constitution")
    if sum(r.get("kind") == "constitution" for r in selected) < 2:
        errors.append("Final corpus needs a reviewed comparative constitution")
    return errors


def status(review_data: dict, blockers: list[str], annotation_blockers: list[str]) -> dict:
    decisions = Counter(as_dict(r.get("review")).get("decision", "invalid") for r in review_data.get("records", [])
                        if isinstance(r, dict))
    official_matches = sum(bool(as_dict(as_dict(as_dict(r.get("review")).get("source")).get("byte_match")))
                           for r in review_data.get("records", []) if isinstance(r, dict))
    gazette_checks = sum(bool(as_dict(as_dict(as_dict(r.get("review")).get("dates")).get("gazette_check")))
                         for r in review_data.get("records", []) if isinstance(r, dict))
    gazette_dates = sum(bool(as_dict(as_dict(r.get("review")).get("dates")).get("publication_date"))
                        for r in review_data.get("records", []) if isinstance(r, dict) and
                        r.get("kind") == "judgment" and as_dict(r.get("review")).get("decision") == "include")
    return {"candidates": len(review_data.get("records", [])), "decisions": dict(decisions),
            "official_pdf_byte_matches": official_matches,
            "gazette_structured_checks": gazette_checks, "gazette_publication_dates": gazette_dates,
            "freeze_ready": not blockers, "blockers": blockers,
            "annotation_review_ready": not annotation_blockers,
            "annotation_blockers": annotation_blockers}


def prerequisite_issues() -> tuple[list[str], str | None, str | None]:
    """Check that frozen vectors and chronology still match current local inputs."""
    from freeze_source_chronology import OUT as CHRONOLOGY, snapshot as chronology_snapshot
    from freeze_vector_corpus import OUT as CONTENT, snapshot as content_snapshot

    problems = []
    content_hash = chronology_hash = None
    try:
        content, content_errors = content_snapshot()
        if content_errors or content is None or not CONTENT.exists() or \
           json.loads(CONTENT.read_text(encoding="utf-8")) != content:
            problems.append("Vector corpus content freeze differs from current source/index")
        else:
            content_hash = content["freeze_hash"]
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        problems.append(f"Vector corpus content freeze cannot be checked: {exc}")
    try:
        chronology = chronology_snapshot()
        if not CHRONOLOGY.exists() or json.loads(CHRONOLOGY.read_text(encoding="utf-8")) != chronology:
            problems.append("Source chronology freeze differs from current review")
        else:
            chronology_hash = chronology["freeze_hash"]
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        problems.append(f"Source chronology freeze cannot be checked: {exc}")
    return problems, content_hash, chronology_hash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "status", "freeze"))
    parser.add_argument("--review", type=Path, default=REVIEW)
    parser.add_argument("--manifest", type=Path, default=FREEZE)
    args = parser.parse_args()
    if args.command == "init":
        if args.review.exists():
            raise SystemExit(f"Refusing to overwrite existing review: {args.review}")
        args.review.parent.mkdir(parents=True, exist_ok=True)
        args.review.write_text(json.dumps(seed(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(args.review)
        return
    data = json.loads(args.review.read_text(encoding="utf-8"))
    blockers = issues(data)
    prerequisite_blockers, content_hash, chronology_hash = prerequisite_issues() if args.review == REVIEW else ([], None, None)
    blockers.extend(prerequisite_blockers)
    if args.command == "status":
        annotation_blockers = issues(data, include_annotations=True)
        report = status(data, blockers, annotation_blockers)
        print(json.dumps({**report, "blockers": blockers[:12], "more_blockers": max(0, len(blockers) - 12),
                          "annotation_blockers": annotation_blockers[:12],
                          "more_annotation_blockers": max(0, len(annotation_blockers) - 12)},
                         indent=2, ensure_ascii=False))
        return
    if blockers:
        raise SystemExit(f"Final corpus freeze blocked by {len(blockers)} issues. Run status; first: {blockers[0]}")
    selected = []
    for row in data["records"]:
        if row["review"]["decision"] == "include":
            review = row["review"]
            selected.append({**{k: row[k] for k in ("path", "kind", "origin", "source_sha256", "case_ids")},
                             "decision": review["decision"], "reason": review["reason"],
                             "decision_evidence": review["decision_evidence"],
                             "source": review["source"], "dates": review["dates"],
                             "translation": review["translation"],
                             "text_quality": {k: review["text_quality"][k] for k in
                                              ("checked", "sample_pages", "note")}})
    selected.sort(key=lambda row: row["path"])
    manifest = {"scope": "final_thesis_corpus", "schema_version": VERSION,
                "review_scope": "source_selection_provenance_chronology_translation_text_quality",
                "vector_content_freeze_hash": content_hash,
                "source_chronology_freeze_hash": chronology_hash,
                "rubric_sha256": digest(HERE / "selection_rubric.md"),
                "inventory_sha256": digest(HERE / "audit" / "inventory.json"),
                "selected": selected, "excluded": [{"path": r["path"], "reason": r["review"]["reason"]}
                                                 for r in data["records"] if r["review"]["decision"] == "exclude"]}
    manifest["freeze_hash"] = hashlib.sha256(canonical(manifest)).hexdigest()
    if args.manifest.exists():
        existing = json.loads(args.manifest.read_text(encoding="utf-8"))
        if existing.get("freeze_hash") == manifest["freeze_hash"]:
            print(f"Manifest already frozen with same hash: {manifest['freeze_hash']}")
            return
        raise SystemExit(f"Refusing to overwrite a different frozen manifest: {args.manifest}")
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.manifest.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(args.manifest)
    print(json.dumps({"manifest": str(args.manifest), "selected": len(selected),
                      "freeze_hash": manifest["freeze_hash"]}, indent=2))


if __name__ == "__main__":
    main()
