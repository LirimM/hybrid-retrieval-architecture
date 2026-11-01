"""Validate supplied pilot/development gold proposals without inferring approval."""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

from candidate_pipeline import extract_pages
from freeze_final_test_gold import ROOT, BENCH, canonical, csv_bytes, digest, json_bytes, read_csv, read_json, text_bytes
from pipeline import TOKEN


INPUT = BENCH / "review_inputs/pilot_development_gold_prepared_2026-11-01"
OUT = BENCH / "gold_candidates/pilot_development_2026-11-01"
FILES = ("focused_author_review.md", "pilot_development_author_signoff_40.csv",
         "pilot_development_gold_review_40.csv", "scoring_rubric.md",
         "pilot_development_gold_candidates_40.json")
EXPANDED_ATOMS = {"pilot_comparative_003", "dev_comparative_001",
                  "dev_comparative_002", "dev_comparative_004"}


def drafts() -> tuple[dict[str, dict], dict[str, str]]:
    rows, splits = {}, {}
    for split, name in (("pilot", "pilot_question_drafts.json"),
                        ("development", "development_question_drafts.json")):
        for row in read_json(BENCH / name)["questions"]:
            rows[row["id"]], splits[row["id"]] = row, split
    return rows, splits


def import_inputs(directory: Path) -> None:
    originals = {name: (directory / name).read_bytes() for name in FILES}
    proposal = json.loads(originals[FILES[-1]])
    proposed = {row["question_id"]: row for row in proposal["records"]}
    accepted, splits = drafts()
    signoff = read_csv(originals[FILES[1]])
    review = read_csv(originals[FILES[2]])
    if (len(proposal["records"]) != 40 or set(proposed) != set(accepted) or
            len(signoff) != 40 or len(review) != 40 or
            {row["question_id"] for row in signoff} != set(accepted) or
            {row["question_id"] for row in review} != set(accepted) or
            any(row["author_gold_decision"] != "pending" for row in signoff) or
            any(row["decision"] != "pending" for row in review) or
            any(row["question"] != accepted[qid]["question"] or
                row["answerable"] != accepted[qid]["answerable"] or
                row["split"] != splits[qid] for qid, row in proposed.items())):
        raise ValueError("Supplied package differs from the 40 accepted questions or pending decisions")
    outputs = {INPUT / name: data for name, data in originals.items()}
    proposal.pop("generated_on", None)
    outputs[INPUT / FILES[-1]] = json_bytes(proposal)
    outputs[INPUT / FILES[1]] = csv_bytes([
        {key: value for key, value in row.items() if key not in {"reviewer", "reviewed_on"}}
        for row in signoff])
    outputs[INPUT / "import_manifest.json"] = json_bytes({
        "status": "pending_pilot_development_gold_proposals",
        "original_sha256": {name: digest(value) for name, value in originals.items()},
        "stored_text_sha256": {path.name: digest(value.decode("utf-8-sig").replace("\r\n", "\n").encode("utf-8"))
                               for path, value in outputs.items()},
    })
    for path, data in outputs.items():
        if path.exists() and text_bytes(path) != data.decode("utf-8-sig").replace("\r\n", "\n").encode("utf-8"):
            raise ValueError(f"Refusing to overwrite different supplied inputs: {path}")
    INPUT.mkdir(parents=True, exist_ok=True)
    for path, data in outputs.items():
        if not path.exists():
            path.write_bytes(data)


def normalized_annotations(candidate: dict, accepted: dict) -> tuple[list[dict], list[str], list[str]]:
    """Preserve accepted safeguards; retain explicit proposed fact expansions."""
    incoming = [row["text"] for row in candidate["atomic_facts"]]
    facts = incoming if candidate["question_id"] in EXPANDED_ATOMS else accepted["expected_atomic_facts"]
    changes = []
    if incoming != facts:
        changes.append("restored accepted fact units; no standalone yes/no atom")
    if candidate["required_qualifications"] != accepted["required_qualifications"]:
        changes.append("restored accepted qualification wording and boundaries")
    if candidate["question_id"] in EXPANDED_ATOMS:
        changes.append("expanded fact units require author approval")
    if any(fact.strip().casefold() in {"yes", "no"} for fact in facts):
        raise ValueError("A standalone yes/no word is not an independent factual scoring unit")
    return ([{"fact_id": f"{candidate['question_id']}-F{i:02}", "text": fact, "mandatory": True}
             for i, fact in enumerate(facts, 1)], list(accepted["required_qualifications"]), changes)


def compact(value: str) -> str:
    return "".join(value.split()).casefold()


def prepare() -> tuple[dict[Path, bytes], dict]:
    imported = read_json(INPUT / "import_manifest.json")
    if any(digest(text_bytes(INPUT / name)) != value for name, value in imported["stored_text_sha256"].items()):
        raise ValueError("Supplied preparation inputs differ from import manifest")
    proposal = read_json(INPUT / FILES[-1])
    accepted, splits = drafts()
    ledger = read_csv(text_bytes(BENCH / "question_review_decisions.csv"))
    if len(ledger) != 40 or any(row["decision"] != "accept" for row in ledger):
        raise ValueError("All 40 question wordings must remain accepted")
    final_gold = read_json(BENCH / "final_test_gold.json")
    graph = read_json(ROOT / "derived/review/reviewed_graph_freeze.json")
    if (proposal["corpus_hash"] != final_gold["corpus_hash"] or
            proposal["graph_hash_provenance_only"] != graph["graph_hash"]):
        raise ValueError("Proposal corpus or graph fingerprint differs")
    docs = read_json(ROOT / "derived/artifacts/candidate/source_manifest.json")
    by_id = {doc["id"]: doc for doc in docs}
    texts = {}
    for doc in docs:
        if (digest((ROOT / doc["path"]).read_bytes()) != doc["sha256"] or
                digest((ROOT / doc["canonical_text_path"]).read_bytes()) != doc["canonical_text_sha256"]):
            raise ValueError(f"Frozen source bytes differ: {doc['id']}")
        texts[doc["id"]] = (ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")
    pdf_cache, checks = {}, []

    def span_check(qid: str, span: dict, role: str) -> dict:
        doc, text = by_id[span["source_doc_id"]], texts[span["source_doc_id"]]
        start, end = span["start"], span["end"]
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(text):
            raise ValueError(f"Invalid source range: {qid}")
        if (span.get("source_pdf_sha256", doc["sha256"]) != doc["sha256"] or
                span.get("indexed_quote_sha256", digest(text[start:end].encode())) != digest(text[start:end].encode()) or
                span["text"] != text[start:end].strip()):
            raise ValueError(f"Prepared quote/hash differs from local indexed text: {qid}")
        original = (start, end)
        while start < end and text[start].isspace():
            start += 1
        while start < end and text[end - 1].isspace():
            end -= 1
        if start >= end:
            raise ValueError(f"Empty source span after whitespace normalization: {qid}")
        page_tail = re.search(r"\s*\f\s*\d+\s*$", text[start:end])
        if page_tail:
            end = start + page_tail.start()
            while start < end and text[end - 1].isspace():
                end -= 1
        if doc["id"] not in pdf_cache:
            pdf_cache[doc["id"]] = extract_pages(doc.copy())

        def page_list(stop):
            return list(range(text.count("\f", 0, start) + 1, text.count("\f", 0, stop - 1) + 2))

        pages = page_list(end)
        source = "".join(pdf_cache[doc["id"]][page - 1] for page in pages)
        if compact(text[start:end]) not in compact(source):
            marker = text.rfind("\f", start, end)
            if marker >= 0:
                stop = marker
                while text[stop - 1].isspace():
                    stop -= 1
                candidate_pages = page_list(stop)
                candidate_source = "".join(pdf_cache[doc["id"]][page - 1] for page in candidate_pages)
                if compact(text[start:stop]) in compact(candidate_source):
                    end, pages, source = stop, candidate_pages, candidate_source
        if compact(text[start:end]) not in compact(source):
            raise ValueError(f"Complete source span absent from PDF text: {qid} {doc['id']} {pages}")
        checks.append({"question_id": qid, "role": role, "doc_id": doc["id"],
                       "start": start, "end": end, "pdf_pages": ",".join(map(str, pages)),
                       "supplied_page": span["original_pdf_page"],
                       "offset_trimmed": original != (start, end),
                       "page_artifact_trimmed": bool(page_tail),
                       "page_list_updated": pages != [span["original_pdf_page"]],
                       "full_pdf_span_match": True})
        return {"doc_id": doc["id"], "source_path": doc["path"], "source_sha256": doc["sha256"],
                "adjusted_text_path": doc["canonical_text_path"],
                "adjusted_text_file_sha256": doc["canonical_text_sha256"],
                "normalized_text_sha256": digest(text.encode()), "start": start, "end": end,
                "pdf_pages": pages, "quote_sha256": digest(text[start:end].encode()),
                "quote": text[start:end], "source_check": "exact_local_quote_and_full_pdf_text_match"}

    aliases = {row["question_id"]: row for row in read_json(BENCH / "draft_negative_alias_screen.json")["questions"]}
    db_path = ROOT / "derived/artifacts/candidate/lookup.sqlite3"
    db = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    records, signoffs, review, negative_checks = [], [], [], []
    for candidate in proposal["records"]:
        qid = candidate["question_id"]
        draft = accepted[qid]
        if (candidate["question"] != draft["question"] or candidate["answerable"] != draft["answerable"] or
                candidate["query_style"] != draft["query_style"] or candidate["split"] != splits[qid]):
            raise ValueError(f"Candidate changed an accepted question: {qid}")
        atoms, qualifications, changes = normalized_annotations(candidate, draft)
        row = {"question_id": qid, "split": splits[qid], "category": draft["category"],
               "query_style": draft["query_style"], "question": draft["question"],
               "answerable": draft["answerable"], "atomic_facts": atoms,
               "required_qualifications": qualifications,
               "author_gold_decision": "pending", "gold_status": "not_frozen",
               "complete_evidence_sets": [], "annotation_changes": changes,
               "review_focus": candidate.get("author_review_focus", "")}
        for evidence in candidate["evidence_sets"]:
            spans = [span_check(qid, span, "answerable") for span in evidence["spans"]]
            tokens = sum(len(TOKEN.findall(span["quote"])) for span in spans)
            if not spans or len(spans) > 8 or tokens > 3000:
                raise ValueError(f"Proposed E-set exceeds the system packing estimate: {qid}")
            row["complete_evidence_sets"].append({"set_id": evidence["set_id"], "logic": "AND",
                                                   "spans": spans, "packing_token_estimate": tokens})
        source_ids = {span["doc_id"] for evidence in row["complete_evidence_sets"] for span in evidence["spans"]}
        if draft["answerable"]:
            if not atoms or not row["complete_evidence_sets"]:
                raise ValueError(f"Answerable record lacks proposed facts/evidence: {qid}")
            row["reference_answer"] = "; ".join(atom["text"] for atom in atoms)
        else:
            target = draft.get("case_id") or draft["source_case_ids"][0]
            case = re.fullmatch(r"case_ki0*(\d+)_(\d{2})", target)
            patterns = [r"\bKI\s*0*" + str(int(case[1])) + r"\s*[/\-]\s*" + case[2] + r"\b"]
            patterns += [re.escape(value) for value in aliases[qid]["aliases_searched"]]
            search_results = []
            for pattern in patterns:
                regex = re.compile(pattern, re.IGNORECASE)
                hits = {doc_id: len(regex.findall(text)) for doc_id, text in texts.items() if regex.search(text)}
                search_results.append({"pattern": pattern, "flags": "IGNORECASE", "occurrences_by_doc_id": hits})
            premise = []
            for chunk_id in draft["unanswerability_review"]["source_anchor_chunks"]:
                chunk = db.execute("SELECT * FROM chunks WHERE id=?", (chunk_id,)).fetchone()
                if chunk is None:
                    raise ValueError(f"Negative premise anchor is unavailable: {qid} {chunk_id}")
                span = dict(chunk)
                span.update({"source_doc_id": span["doc_id"], "original_pdf_page": span["page"],
                             "text": span["text"].strip()})
                premise.append(span_check(qid, span, "negative_premise"))
            source_ids = {span["doc_id"] for span in premise}
            row.update({"precisely_missing_fact": candidate["precisely_missing_fact"],
                        "reference_answer": candidate["expected_corpus_answer"],
                        "negative_provenance_spans": premise,
                        "negative_adjudication": {"scope": "requested fact not established by frozen 66-document corpus",
                            "previous_source_review": candidate["negative_audit"],
                            "documents_scanned": 66, "lexical_queries": search_results,
                            "semantic_gold_approval": "pending"}})
            negative_checks.append({"question_id": qid, "documents_scanned": 66,
                                    "query_count": len(patterns), "searches": search_results,
                                    "status": "lexical_leads_only_author_gold_scope_pending"})
        row["source_document_ids"] = sorted(source_ids)
        row["primary_case_families"] = sorted(doc_id for doc_id in source_ids if by_id[doc_id]["kind"] == "judgment")
        rows_spans = [span for evidence in row["complete_evidence_sets"] for span in evidence["spans"]]
        all_spans = rows_spans or row.get("negative_provenance_spans", [])
        review.append({"question_id": qid, "split": row["split"], "answerable": row["answerable"],
                       "question": row["question"], "proposed_atomic_facts": " | ".join(atom["text"] for atom in atoms),
                       "required_qualifications": " | ".join(qualifications),
                       "source_pages": "; ".join(f"{span['doc_id']} pp.{','.join(map(str, span['pdf_pages']))}" for span in all_spans),
                       "complete_set_count": len(row["complete_evidence_sets"]),
                       "annotation_changes": "; ".join(changes), "author_gold_decision": "pending"})
        signoffs.append({"question_id": qid, "split": row["split"], "author_gold_decision": "pending",
                         "specific_revision_or_approval_reason": "", "evidence_complete": "pending",
                         "answer_facts_complete": "pending" if row["answerable"] else "not_applicable",
                         "qualifications_complete": "pending",
                         "negative_66_corpus_adjudicated": "not_applicable" if row["answerable"] else "pending"})
        records.append(row)
    db.close()
    counts = Counter(row["answerable"] for row in records)
    if len(records) != 40 or counts != {True: 32, False: 8} or len(checks) != 92:
        raise ValueError("Expected 40 records, 84 answerable spans, and eight negative premise spans")
    payload = {"schema": "pilot_development_repository_checked_gold_proposals_v1",
               "status": "source_checked_author_gold_and_rubric_approval_pending",
               "corpus_hash": proposal["corpus_hash"], "final_test_gold_hash_unchanged": final_gold["gold_hash"],
               "offset_semantics": "Unicode [start,end) after universal newline normalization; raw file hash pinned separately",
               "alternative_set_coverage": "E1 proposals only; additional legal alternatives are not claimed exhaustive",
               "records": records}
    payload["proposal_hash"] = digest(canonical(payload))
    sets = [e for row in records for e in row["complete_evidence_sets"]]
    summary = {"questions": 40, "answerable": 32, "corpus_relative_negatives": 8,
               "answerable_spans": 84, "negative_premise_spans": 8,
               "full_pdf_matches": len(checks), "page_lists_corrected": sum(row["page_list_updated"] for row in checks),
               "page_artifacts_trimmed": sum(row["page_artifact_trimmed"] for row in checks),
               "negative_search_patterns": sum(row["query_count"] for row in negative_checks),
               "max_set_packing_tokens": max(e["packing_token_estimate"] for e in sets),
               "max_set_spans": max(len(e["spans"]) for e in sets),
               "mandatory_fact_atoms": sum(len(row["atomic_facts"]) for row in records),
               "gold_approved": 0, "proposal_hash": payload["proposal_hash"]}
    focused = ["# Pilot/development gold: focused author review", "",
        "All 40 sign-off decisions in the supplied package are pending. The repository-checked proposal preserves all accepted question wordings; 32 answerable questions have one proposed E1 each, and eight negatives have premise spans and a fresh 66-document lexical scan. These checks do not approve answer completeness or absence.", "",
        "Use `pilot_development_gold_review_40_repository_checked.csv` for facts/pages and fill `pilot_development_author_signoff_40.csv`. Mark accept or revise, with a source-based reason for a revision. Approve evidence completeness, fact units, qualifications, and the eight corpus-relative conclusions. The reference JSON contains full quoted spans.", "",
        "## Corrections made before review", "",
        "- All supplied quote hashes match the local offsets. Supplied quote text omitted edge whitespace; local output now uses exact bounded quotes and their updated hashes.",
        "- The bare `No` fact in `pilot_kosovo_004` was merged back into the accepted outcome proposition.",
        "- Accepted qualification wording and boundaries were restored, including all eight warnings against claims of real-world nonexistence.",
        "- Negative source IDs now use stable document IDs; search hits are distinct from premise documents.",
        "- The source package's 65-text limitation is resolved by scanning all 66 canonical texts. A lexical hit or absence is only a review lead.", "",
        "## Decisions to focus on", "",
        "Confirm the legal safeguards already listed in the supplied focused review: dev_kosovo_001, dev_kosovo_004, dev_comparative_002, pilot_kosovo_005, pilot_kosovo_011, dev_kosovo_007, dev_kosovo_011, dev_kosovo_012, pilot_comparative_003, and dev_comparative_004.", "",
        "Approve the proposed finer fact units for Poland's five hearing-closure grounds, Finland's five safeguards, Croatia/Spain counsel protections, and Germany's equality-promotion duty. Their weighting affects atomic recall. Other fact units follow the accepted drafts.", "",
        "Confirm the eight precisely missing facts, with no inference that a later event never occurred. E1 contains all necessary sources for two-case/country questions; approve or identify an additional complete OR alternative.", "",
        "The eight exploratory negative questions retain their accepted `if so` wording. Record that wording cue as a development-split limitation; changing final-test wording is outside this proposal. Confirm keeping these exploratory stems when signing off.", "",
        "## Rubric decision", "",
        "Review `scoring_rubric.md` once for all 40 records. Positive answer requirements, forbidden claims, and evaluator notes have different roles: a prohibition can be satisfied without reciting a disclaimer. A's factual correctness is assessed against source references; its citation and retrieval metrics are not applicable. Accept the rubric or state a concrete correction with the completed question sign-off.", ""]
    report = ["# Pilot/development repository validation", "", "Status: 40 pending author gold decisions; rubric proposed, not frozen.", ""]
    report += [f"- {key}: {value}" for key, value in summary.items()]
    report += ["", "Full local quote hashes, raw PDF/text bytes, and complete PDF span text were checked. Exact source locations do not establish semantic completeness. Historical final-test gold is read only and its hash is unchanged.", ""]
    rubric = """# Proposed pilot/development answer-scoring rubric

Status: pending author approval. Applies to 20 pilot and 20 development questions; final-test reference/evidence gold remains separately frozen. No A–D outputs were used to set these rules.

## Facts, qualifications, and extra claims

Label each mandatory proposed atomic fact `correct`, `missing`, or `contradicted`, allowing faithful paraphrases. The fact units are fixed before measurement; Poland's five closure grounds and the comparative subclaims have separate proposed units. A bare yes/no word is not a separate fact. Contradictory formulations of the same fact are not scored correct.

Interpret each qualification by its role. A positive required qualification must be conveyed when essential to the requested answer. A restriction such as "do not infer Germany lacks legal aid" is satisfied by avoiding that claim; the answer need not recite the warning. Source-version limits and instructions excluding disputed dates guide the evaluator rather than require boilerplate in every answer. Preserve attribution, issue-specific holdings, remand versus implementation, and eligibility versus payment. Annotate a missing essential qualification separately from a contradicted constraint.

List material additional claims and label each `supported` or `unsupported` against the reference sources. Correctness and factual precision for all A–D systems use the same source truth. For B–D, additionally check whether cited, actually supplied passages support each cited claim. A has no retrieved evidence; citation and retrieval metrics are not applicable, and absence of retrieval alone does not make a correct A answer wrong.

## Metrics

- Atomic recall = correct mandatory facts / mandatory facts. Missing or contradicted facts contribute zero.
- Factual precision = supported correct material claims / all material claims; zero if there are no material claims. Fact F1 is the harmonic mean of precision and atomic recall, or zero if either is zero.
- Strict answer success requires all mandatory facts correct, every essential positive qualification conveyed, no contradicted constraint, no material contradiction or unsupported material claim, and the correct legal scope. False abstention fails strict success.
- Citation support is a separate claim-to-cited-passage assessment for B–D. A valid evidence identifier alone does not establish support. Preserve source-correctness and cited-context judgments separately so provenance cannot be confused with answer accuracy.
- Correct negative abstention requires a clear statement that the precise requested fact cannot be established from the indexed/provided sources, without inventing a date, amount, or later event and without claiming real-world nonexistence. Faithful scope paraphrases qualify; the literal words "66 documents" are not required. A bare categorical "no" does not qualify. Read the answer text as well as the API abstention flag.
- AllEvidence@3000 for B–D is one only when the actual final supplied context covers every bounded source interval in at least one approved complete set. Sets are OR; members within a set are AND. Coverage may combine adjacent/overlapping source intervals from the same document if there is no gap. Use the common eight-span and 3,000-token packing estimate from `pipeline.TOKEN`; model-internal tokens may be reported separately. No unapproved alternative set is introduced after observing outputs. A retrieval coverage is not applicable.

Report pilot and development separately, and report negative accuracy separately from answerable metrics. These 40 items are exploratory. The primary held-out D–C population stays the 52 answerable Kosovo final-test questions. Preserve the accepted `if so` negative stems and disclose their cue as a pilot/development limitation; no claim of held-out generalization follows from these splits.

Before measurement, author-approve the fact units, complete evidence sets, constraints, negative scope, and this rubric. Exact quote locations and lexical searches alone do not satisfy that approval gate.
"""
    outputs = {
        OUT / "pilot_development_gold_candidates_40_repository_checked.json": json_bytes(payload),
        OUT / "pilot_development_gold_review_40_repository_checked.csv": csv_bytes(review),
        OUT / "pilot_development_author_signoff_40.csv": csv_bytes(signoffs),
        OUT / "negative_corpus_search_40.json": json_bytes({"documents_scanned": 66, "questions": negative_checks}),
        OUT / "span_checks_40.csv": csv_bytes(checks),
        OUT / "focused_author_review.md": "\n".join(focused).encode(),
        OUT / "validation_report.md": "\n".join(report).encode(),
        OUT / "scoring_rubric.md": rubric.encode(),
    }
    return outputs, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--import-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.import_dir:
        if args.check:
            raise ValueError("--check cannot import")
        import_inputs(args.import_dir)
    outputs, summary = prepare()
    # Pending sign-off is a separate editable ledger; never reset filled rows.
    signoff_path = OUT / "pilot_development_author_signoff_40.csv"
    if signoff_path.exists() and text_bytes(signoff_path) != outputs[signoff_path]:
        raise ValueError("Sign-off ledger contains edits; import adjudicated decisions separately")
    for path, data in outputs.items():
        if args.check:
            if not path.exists() or text_bytes(path) != data:
                raise ValueError(f"Repository proposal differs: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(json.dumps({**summary, "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
