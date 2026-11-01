"""Apply the supplied 38 accepts and two requested gold revisions.

The two changed records await confirmation. No full gold freeze or question
rewrite outside those two IDs is inferred from a source-review decision.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from collections import Counter
from pathlib import Path

from freeze_final_test_gold import (ROOT, BENCH, canonical, csv_bytes, digest,
                                    json_bytes, read_csv, read_json, text_bytes)
from pipeline import TOKEN


BASE = BENCH / "gold_candidates/pilot_development_2026-11-01"
INPUT = BENCH / "review_inputs/pilot_development_gold_reviewed_2026-11-01"
OUT = BENCH / "gold_candidates/pilot_development_reviewed_2026-11-01"
LEDGER = BENCH / "pilot_development_gold_author_decisions.csv"
FILES = ("pilot_development_negatives_8_reviewed.csv", "scoring_rubric_reviewed.md",
         "pilot_development_gold_candidates_40_reviewed.json", "pilot_development_review_summary.md",
         "pilot_development_author_signoff_40_reviewed.csv")
REVISED = {"dev_kosovo_003", "dev_kosovo_005"}


def clean_keys(value):
    if isinstance(value, list):
        return [clean_keys(item) for item in value]
    if isinstance(value, dict):
        return {("source_review_reason" if key == "reviewer_reason" else key): clean_keys(item)
                for key, item in value.items() if key not in {"reviewer_checked_on", "generated_on"}}
    return value


def rubric_body(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.startswith("Status:"))


def validate_inputs(package: dict, signoffs: list[dict], negatives: list[dict], base: dict,
                    rubric: str) -> None:
    old = {row["question_id"]: row for row in base["records"]}
    incoming = {row["question_id"]: row for row in package["records"]}
    signed = {row["question_id"]: row for row in signoffs}
    if (len(package["records"]) != 40 or len(signoffs) != 40 or set(old) != set(incoming) or
            set(old) != set(signed) or len(negatives) != 8 or
            {row["question_id"] for row in negatives} != {qid for qid, row in old.items() if not row["answerable"]} or
            Counter(row["author_gold_decision"] for row in signoffs) != {"accept": 38, "revise": 2} or
            {row["question_id"] for row in signoffs if row["author_gold_decision"] == "revise"} != REVISED or
            package["corpus_hash"] != base["corpus_hash"] or
            package["review_summary"].get("rubric_review") != "approve_as_written" or
            rubric_body(rubric) != rubric_body((BASE / "scoring_rubric.md").read_text(encoding="utf-8"))):
        raise ValueError("Supplied decisions, corpus, or rubric differ from the expected reviewed package")
    for qid, row in incoming.items():
        if (row["question"] != old[qid]["question"] or
                row["split"] != old[qid]["split"] or row["answerable"] != old[qid]["answerable"] or
                row["review_decision"] != signed[qid]["author_gold_decision"] or
                not signed[qid]["specific_revision_or_approval_reason"].strip()):
            raise ValueError(f"Review changed an unrequested question or lacks a decision: {qid}")
        old_facts = [atom["text"].rstrip(".") for atom in old[qid]["atomic_facts"]]
        reviewed_facts = [atom["text"].rstrip(".") for atom in row["atomic_facts"]]
        if old_facts != reviewed_facts:
            raise ValueError(f"Unexpected fact changes outside requested correction metadata: {qid}")
    for row in negatives:
        qid = row["question_id"]
        if (qid not in old or old[qid]["answerable"] or row["decision"] != "accept" or
                row["precisely_missing_fact"] != old[qid]["precisely_missing_fact"]):
            raise ValueError(f"Negative review disagrees with the precise corpus-relative target: {qid}")


def import_inputs(directory: Path) -> None:
    originals = {name: (directory / name).read_bytes() for name in FILES}
    package = json.loads(originals[FILES[2]])
    validate_inputs(package, read_csv(originals[FILES[4]]), read_csv(originals[FILES[0]]),
                    read_json(BASE / "pilot_development_gold_candidates_40_repository_checked.json"),
                    originals[FILES[1]].decode("utf-8-sig"))
    outputs = {INPUT / name: value.decode("utf-8-sig").replace("\r\n", "\n").encode()
               for name, value in originals.items()}
    outputs[INPUT / FILES[2]] = json_bytes(clean_keys(package))
    outputs[INPUT / FILES[1]] = outputs[INPUT / FILES[1]].replace(b"REVIEWER APPROVED", b"APPROVED")
    outputs[INPUT / "import_manifest.json"] = json_bytes({
        "status": "38_accept_two_revisions_and_rubric_approval",
        "original_sha256": {name: digest(value) for name, value in originals.items()},
        "stored_text_sha256": {path.name: digest(value) for path, value in outputs.items()},
    })
    for path, value in outputs.items():
        if path.exists() and text_bytes(path) != value:
            raise ValueError(f"Refusing to replace different reviewed inputs: {path}")
    INPUT.mkdir(parents=True, exist_ok=True)
    for path, value in outputs.items():
        if not path.exists():
            path.write_bytes(value)


def apply_requested_changes(records: list[dict], reviewed: dict[str, dict]) -> None:
    by_id = {row["question_id"]: row for row in records}
    trademark = by_id["dev_kosovo_003"]
    trademark["atomic_facts"] = [{"fact_id": "dev_kosovo_003-F01",
                                  "text": "The Constitutional Court found no violation of Article 46.",
                                  "mandatory": True}]
    # The registration fact stays a qualification, so the duplicate outcome
    # is removed without bundling two different propositions into one atom.
    property_case = by_id["dev_kosovo_005"]
    replacement = reviewed["dev_kosovo_005"]["proposed_correction"]["question"]
    if replacement != property_case["question"].replace("which constitutional right", "which constitutional rights"):
        raise ValueError("Requested question revision contains an unapproved broader rewrite")
    property_case["question"] = replacement
    property_case["atomic_facts"].append({"fact_id": "dev_kosovo_005-F03",
                                          "text": "Article 46 protection of property was also infringed",
                                          "mandatory": True})
    property_case["required_qualifications"].append(
        "The judgment orders implementation and reporting; it does not establish that implementation occurred.")
    for qid in REVISED:
        row = by_id[qid]
        row["reference_answer"] = "; ".join(atom["text"] for atom in row["atomic_facts"])
        row["revision_status"] = "requested_correction_applied_confirmation_pending"


def prepare() -> tuple[dict[Path, bytes], dict]:
    imported = read_json(INPUT / "import_manifest.json")
    if any(digest(text_bytes(INPUT / name)) != expected
           for name, expected in imported["stored_text_sha256"].items()):
        raise ValueError("Stored review differs from its import manifest")
    base = read_json(BASE / "pilot_development_gold_candidates_40_repository_checked.json")
    if digest(canonical({key: value for key, value in base.items() if key != "proposal_hash"})) != base["proposal_hash"]:
        raise ValueError("Original repository-checked proposal fingerprint differs")
    package = read_json(INPUT / FILES[2])
    signoffs, negatives = read_csv(text_bytes(INPUT / FILES[4])), read_csv(text_bytes(INPUT / FILES[0]))
    rubric = (INPUT / FILES[1]).read_text(encoding="utf-8")
    validate_inputs(package, signoffs, negatives, base, rubric)
    final = read_json(BENCH / "final_test_gold.json")
    if final["gold_hash"] != base["final_test_gold_hash_unchanged"]:
        raise ValueError("Final-test gold fingerprint differs")
    documents = read_json(ROOT / "derived/artifacts/candidate/source_manifest.json")
    docs = {doc["id"]: doc for doc in documents}
    texts = {}
    for doc in documents:
        if (digest((ROOT / doc["path"]).read_bytes()) != doc["sha256"] or
                digest((ROOT / doc["canonical_text_path"]).read_bytes()) != doc["canonical_text_sha256"]):
            raise ValueError(f"Frozen source bytes differ: {doc['id']}")
        texts[doc["id"]] = (ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")
    signed = {row["question_id"]: row for row in signoffs}
    incoming = {row["question_id"]: row for row in package["records"]}
    records, checks, decisions = copy.deepcopy(base["records"]), [], []
    for row in records:
        qid = row["question_id"]
        original = copy.deepcopy(row)
        row["author_gold_decision"] = signed[qid]["author_gold_decision"]
        row["author_gold_reason"] = signed[qid]["specific_revision_or_approval_reason"]
        row["preparation_changes"] = row.pop("annotation_changes", [])
        row["previous_review_focus"] = row.pop("review_focus", "")
        row["annotation_review_status"] = "accepted" if qid not in REVISED else "amended_confirmation_pending"
        row["revision_status"] = "none" if qid not in REVISED else "requested_correction_applied_confirmation_pending"
        parent_spans = [span for evidence in row["complete_evidence_sets"] for span in evidence["spans"]]
        updated_sets = []
        for evidence in incoming[qid]["evidence_sets"]:
            spans = []
            for supplied in evidence["spans"]:
                doc = docs[supplied["source_doc_id"]]
                text, start, end = texts[doc["id"]], supplied["start"], supplied["end"]
                parents = [span for span in parent_spans if span["doc_id"] == doc["id"]
                           and span["start"] <= start < end <= span["end"]]
                if (not parents or supplied["source_pdf_sha256"] != doc["sha256"] or
                        text[start:end] != supplied["text"] or
                        digest(text[start:end].encode()) != supplied["indexed_quote_sha256"]):
                    raise ValueError(f"Reviewed span differs from certified source or adds new text: {qid}")
                parent = parents[0]
                if (parent["source_check"] != "exact_local_quote_and_full_pdf_text_match" or
                        parent["source_sha256"] != doc["sha256"] or
                        parent["adjusted_text_file_sha256"] != doc["canonical_text_sha256"] or
                        digest(text[parent["start"]:parent["end"]].encode()) != parent["quote_sha256"]):
                    raise ValueError(f"Parent PDF-check provenance is invalid: {qid}")
                pages = list(range(text.count("\f", 0, start) + 1, text.count("\f", 0, end - 1) + 2))
                if pages != [supplied["original_pdf_page"]]:
                    raise ValueError(f"Reviewed page split is not exactly page bounded: {qid} {pages}")
                span = copy.deepcopy(parent)
                span.update({"start": start, "end": end, "pdf_pages": pages,
                             "quote": text[start:end], "quote_sha256": supplied["indexed_quote_sha256"],
                             "source_check": "exact_local_quote_subset_of_pdf_verified_parent",
                             "parent_proposal_hash": base["proposal_hash"],
                             "parent_start": parent["start"], "parent_end": parent["end"]})
                spans.append(span)
                checks.append({"question_id": qid, "doc_id": doc["id"], "page": pages[0],
                               "start": start, "end": end, "quote_hash_verified": True,
                               "contained_in_pdf_verified_parent": True})
            tokens = sum(len(TOKEN.findall(span["quote"])) for span in spans)
            if not spans or len(spans) > 8 or tokens > 3000:
                raise ValueError(f"Reviewed E1 exceeds packing constraints: {qid}")
            updated_sets.append({"set_id": evidence["set_id"], "logic": "AND", "spans": spans,
                                 "packing_token_estimate": tokens})
        if original["answerable"] and len(updated_sets) != 1:
            raise ValueError(f"Unexpected complete-set inventory: {qid}")
        row["complete_evidence_sets"] = updated_sets
        if not original["answerable"]:
            audit = row["negative_adjudication"]
            for search in audit["lexical_queries"]:
                regex = re.compile(search["pattern"], re.IGNORECASE)
                hits = {doc_id: len(regex.findall(text)) for doc_id, text in texts.items() if regex.search(text)}
                if hits != search["occurrences_by_doc_id"]:
                    raise ValueError(f"Negative search results changed: {qid}")
            audit["semantic_gold_approval"] = "accepted_corpus_relative_only"
            audit["source_based_reason"] = row["author_gold_reason"]
        decisions.append({"question_id": qid, "split": row["split"],
                          "author_gold_decision": row["author_gold_decision"],
                          "revision_status": row["revision_status"], "reason": row["author_gold_reason"]})
    apply_requested_changes(records, incoming)
    by_id = {row["question_id"]: row for row in records}
    previous = {row["question_id"]: row for row in base["records"]}
    if any(row["question"] != previous[row["question_id"]]["question"] for row in records
           if row["question_id"] != "dev_kosovo_005"):
        raise ValueError("Unrelated question wording changed")
    if len(checks) != 87 or Counter(row["author_gold_decision"] for row in records) != {"accept": 38, "revise": 2}:
        raise ValueError("Reviewed evidence or decision counts differ")
    approved_rubric = rubric.replace(
        "Status: APPROVED for these 40 exploratory items, subject to fixing the two explicitly revised question records before gold freeze.",
        "Status: approved unchanged in the supplied review; two revised gold records await confirmation before the 40-record freeze.")
    payload = {"schema": "pilot_development_reviewed_gold_v1",
               "status": "38_accepted_two_corrections_applied_confirmation_pending",
               "base_proposal_hash": base["proposal_hash"], "corpus_hash": base["corpus_hash"],
               "final_test_gold_hash_unchanged": final["gold_hash"],
               "rubric_decision": "approve_as_written",
               "rubric_text_sha256": digest(approved_rubric.encode()), "records": records}
    payload["review_hash"] = digest(canonical(payload))
    confirmation = [{"question_id": qid, "decision": "pending", "comment": ""} for qid in sorted(REVISED)]
    changed = ["# Two applied pilot/development gold revisions", "",
               "The supplied review accepts the other 38 records and approves the rubric. Only the two amended records below await confirmation. Mark accept or revise in `revision_confirmation_2.csv`.", ""]
    for qid in sorted(REVISED):
        before, after = previous[qid], by_id[qid]
        changed += [f"## {qid}", "", "**Question:** " + after["question"], "",
                    "**Before facts:** " + " | ".join(atom["text"] for atom in before["atomic_facts"]), "",
                    "**After facts:** " + " | ".join(atom["text"] for atom in after["atomic_facts"]), "",
                    "**Required qualifications:** " + " | ".join(after["required_qualifications"]), ""]
    changed += ["KI159/20 PDF p.33 §132 and p.34 operative II support one Article 46 non-violation outcome. The trademark-registration qualification stays separate, avoiding a new bundled scoring unit.", "",
                "KI278/23 PDF p.42 operative III expressly includes both Article 31 and Article 46. Operative II and V establish implementation/reporting duties, not actual compliance. The existing E1 already contains both rights; no new source is introduced.", ""]
    sets = [e for row in records for e in row["complete_evidence_sets"]]
    summary = {"author_accept": 38, "revisions_applied_pending_confirmation": 2,
               "accepted_corpus_relative_negatives": 8, "answerable_spans": len(checks),
               "max_set_spans": max(len(e["spans"]) for e in sets),
               "max_set_packing_tokens": max(e["packing_token_estimate"] for e in sets),
               "rubric": "approved_unchanged", "overall_author_accepted": 118, "overall_frozen": 80,
               "review_hash": payload["review_hash"]}
    report = f"""# Pilot/development reviewed gold status

**38 accept; two requested revisions applied and awaiting confirmation.** All eight corpus-relative negatives are accepted, and the scoring rubric is approved unchanged in the supplied review. The 80 final-test gold records retain hash `{final['gold_hash']}`.

The dev_kosovo_003 duplicate Article 46 outcome is now one fact, with trademark registration retained as a qualification. The dev_kosovo_005 question now asks for rights in the plural and includes Article 46 alongside Article 31, without implying implementation occurred. See `applied_revisions_2.md` and fill only `revision_confirmation_2.csv`.

The reviewed working copy splits/shortens the source ranges into 87 exact page-bounded answerable spans. Each local quote and hash matches a subset of its already PDF-verified parent range; source PDF/text bytes are unchanged. All 32 complete sets fit the shared budget (max {summary['max_set_spans']} spans and {summary['max_set_packing_tokens']} packing-estimate tokens). The eight negative premise records and their 19 all-66 lexical searches are retained; their author decisions establish corpus-relative scope, not real-world nonexistence.

Overall: 118/120 author-approved reference/evidence records, with 80/120 frozen. The remaining two decisions must resolve before the full 40-record pilot/development freeze. No A–D outputs were generated or consulted. Historical draft wording is preserved; the reviewed gold layer contains the proposed dev_kosovo_005 amendment for the future frozen evaluation input.
"""
    return {OUT / "pilot_development_gold_reviewed_40.json": json_bytes(payload),
            LEDGER: csv_bytes(decisions), OUT / "revision_confirmation_2.csv": csv_bytes(confirmation),
            OUT / "applied_revisions_2.md": "\n".join(changed).encode(),
            OUT / "review_status.md": report.encode(), OUT / "span_review_checks.csv": csv_bytes(checks),
            OUT / "scoring_rubric.md": approved_rubric.encode()}, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--import-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.import_dir:
        if args.check:
            raise ValueError("--check cannot import new review inputs")
        import_inputs(args.import_dir)
    outputs, summary = prepare()
    for protected in (OUT / "revision_confirmation_2.csv", LEDGER):
        if protected.exists() and text_bytes(protected) != outputs[protected]:
            raise ValueError("Decision ledger contains edits; import final decisions separately")
    for path, value in outputs.items():
        if args.check:
            if not path.exists() or text_bytes(path) != value:
                raise ValueError(f"Reviewed output differs: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
    print(json.dumps({**summary, "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
