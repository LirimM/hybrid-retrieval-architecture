"""Import final author decisions and freeze the 80-question reference gold.

Review preparation artifacts remain historical inputs. The accepted ledger,
gold JSON, and freeze manifest are separate and cannot be silently replaced.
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
INPUT = BENCH / "review_inputs/final_test_gold_author_2026-11-01"
PREPARED = BENCH / "gold_candidates/final_test_2026-11-01"
GOLD = BENCH / "final_test_gold.json"
FREEZE = BENCH / "final_test_gold_freeze.json"
LEDGER = BENCH / "final_test_gold_author_decisions.csv"
REPORT = BENCH / "final_test_gold_status.md"
SOURCE_FILES = (
    "final_test_all80_decision_manifest.json",
    "final_test_all80_final_decision_summary.md",
    "final_test_all80_final_author_decisions.csv",
    "final_test_gold_focus_review_author_decided.csv",
)


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def text_bytes(path: Path) -> bytes:
    return path.read_text(encoding="utf-8-sig").encode("utf-8")


def read_json(path: Path) -> dict:
    return json.loads(text_bytes(path))


def read_csv(data: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=None)))


def csv_bytes(rows: list[dict]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def validate_decisions(manifest: dict, decisions: list[dict], focus: list[dict],
                       register: dict, checked: dict) -> dict[str, dict]:
    slots = {row["slot_id"]: row for row in register["slots"]}
    references = {row["slot_id"]: row for row in checked["questions"]}
    by_id = {row["slot_id"]: row for row in decisions}
    focused = {row["slot_id"]: row for row in focus}
    if (len(decisions) != 80 or len(focus) != 80 or len(by_id) != 80 or
            set(by_id) != set(slots) or set(focused) != set(slots) or set(references) != set(slots)):
        raise ValueError("Final decisions must cover the 80 unique accepted question IDs")
    expected_counts = {"total": 80, "accepted": 80, "revised": 0,
                       "answerable": 64, "corpus_relative_negatives": 16}
    if (any(manifest.get(key) != value for key, value in expected_counts.items()) or
            manifest.get("corpus_hash") != register["corpus_hash"] or
            manifest.get("candidate_register_sha256") != register["candidate_register_sha256"] or
            checked["corpus_hash"] != register["corpus_hash"] or
            checked["candidate_register_sha256"] != register["candidate_register_sha256"]):
        raise ValueError("Decision manifest counts or corpus/question fingerprints differ")
    for key, filename in (
        ("source_reconciliation_file_sha256", "final_test_all80_followup_reconciliation.csv"),
        ("source_reanalysis_file_sha256", "final_test_all80_followup_reanalysis.md"),
    ):
        if manifest.get(key) != digest(text_bytes(PREPARED / filename)):
            raise ValueError(f"Final decisions refer to another reconciliation: {filename}")
    for slot, decision in by_id.items():
        reviewed, candidate, question = focused[slot], slots[slot], references[slot]
        answerable = candidate["answerable"]
        if (decision["final_author_decision"] != "accept" or
                reviewed["author_gold_decision"] != "accept" or reviewed["review_decision"] != "accept" or
                not decision["reason"].strip() or decision["reason"] != reviewed["author_gold_reason"] or
                reviewed["question"] != candidate["question"] or question["question"] != candidate["question"] or
                decision["required_answer_facts_or_precisely_missing_fact"] != question["expected_or_missing"] or
                reviewed["expected_or_missing"] != question["expected_or_missing"] or
                decision["mandatory_qualifications_and_error_guards"] != question["qualifications"] or
                reviewed["mandatory_qualifications_and_error_guards"] != question["qualifications"] or
                (decision["type"] == "answerable") != answerable or
                int(decision["complete_evidence_set_count"]) != len(question.get("complete_evidence_sets", []))):
            raise ValueError(f"Unresolved decision or altered approved question/facts/evidence: {slot}")
        if not answerable and decision["negative_adjudication_scope"] != \
                "66 frozen sources only; no assertion about the external world":
            raise ValueError(f"Negative decision lacks approved corpus-relative scope: {slot}")
    return by_id


def import_decisions(directory: Path) -> None:
    originals = {name: (directory / name).read_bytes() for name in SOURCE_FILES}
    manifest = json.loads(originals[SOURCE_FILES[0]])
    decisions = read_csv(originals[SOURCE_FILES[2]])
    focus = read_csv(originals[SOURCE_FILES[3]])
    validate_decisions(manifest, decisions, focus,
                       read_json(BENCH / "final_test_candidate_register.json"),
                       read_json(PREPARED / "final_test_all80_repository_checked.json"))
    # Keep the review's meaning while removing redundant personal/time labels.
    decisions = [{("prior_review_decision" if key == "prior_reviewer_decision" else key): value
                  for key, value in row.items() if key != "recorded_on"} for row in decisions]
    focus = [{("source_review_basis" if key == "final_reviewer_basis" else key): value
              for key, value in row.items()
              if key not in {"reviewer", "reviewed_on", "author_gold_decision_recorded_on"}}
             for row in focus]
    manifest.pop("date", None)
    outputs = {
        INPUT / SOURCE_FILES[0]: json_bytes(manifest),
        INPUT / SOURCE_FILES[2]: csv_bytes(decisions),
        INPUT / SOURCE_FILES[3]: csv_bytes(focus),
    }
    outputs[INPUT / "import_manifest.json"] = json_bytes({
        "scope": "final_author_gold_decisions",
        "original_sha256": {name: digest(data) for name, data in originals.items()},
        "stored_text_sha256": {path.name: digest(data) for path, data in outputs.items()},
        "narrative_summary": "Original narrative retained by checksum; current accepted/frozen status is generated separately.",
    })
    write_immutable(outputs, check=False)


def write_immutable(outputs: dict[Path, bytes], *, check: bool) -> None:
    # Preflight every file before writing any, so a changed freeze cannot leave
    # a mixture of old and new output artifacts.
    for path, data in outputs.items():
        if path.exists() and text_bytes(path) != data:
            raise ValueError(f"Refusing to replace a different accepted/frozen artifact: {path}")
        if check and not path.is_file():
            raise ValueError(f"Missing frozen artifact: {path}")
    if not check:
        for path, data in outputs.items():
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)


def prepare() -> tuple[dict[Path, bytes], dict]:
    imported = read_json(INPUT / "import_manifest.json")
    if any(digest(text_bytes(INPUT / name)) != expected
           for name, expected in imported["stored_text_sha256"].items()):
        raise ValueError("Stored final decision input differs from import manifest")
    register = read_json(BENCH / "final_test_candidate_register.json")
    checked = read_json(PREPARED / "final_test_all80_repository_checked.json")
    decisions = read_csv(text_bytes(INPUT / SOURCE_FILES[2]))
    focus = read_csv(text_bytes(INPUT / SOURCE_FILES[3]))
    by_decision = validate_decisions(read_json(INPUT / SOURCE_FILES[0]), decisions, focus, register, checked)
    vector = read_json(ROOT / "derived/review/vector_corpus_content_manifest.json")
    corpus = read_json(ROOT / "derived/review/final_corpus_manifest.json")
    graph = read_json(ROOT / "derived/review/reviewed_graph_freeze.json")
    for value in (vector, corpus):
        if digest(canonical({key: item for key, item in value.items() if key != "freeze_hash"})) != value["freeze_hash"]:
            raise ValueError("Source/vector freeze manifest has changed")
    if (vector["corpus_hash"] != register["corpus_hash"] or
            graph["corpus_hash"] != register["corpus_hash"] or
            graph["graph_hash"] != register["graph_freeze_hash"] or
            corpus["vector_content_freeze_hash"] != vector["freeze_hash"]):
        raise ValueError("Source, vector, graph, and question freeze references disagree")
    sources = read_json(ROOT / "derived/artifacts/candidate/source_manifest.json")
    frozen_sources = {row["id"]: row for row in vector["source_documents"]}
    if len(sources) != 66 or len(frozen_sources) != 66:
        raise ValueError("Gold requires the complete frozen 66-document corpus")
    texts, documents, by_text = {}, [], {}
    for source in sources:
        doc = {key: source[key] for key in
               ("id", "path", "kind", "sha256", "canonical_text_path", "canonical_text_sha256")}
        if any(doc[key] != frozen_sources[doc["id"]][key] for key in doc):
            raise ValueError(f"Prepared document differs from vector freeze: {doc['id']}")
        if (digest((ROOT / doc["path"]).read_bytes()) != doc["sha256"] or
                digest((ROOT / doc["canonical_text_path"]).read_bytes()) != doc["canonical_text_sha256"]):
            raise ValueError(f"Frozen source or adjusted text changed: {doc['id']}")
        text = (ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")
        doc.update({"jurisdiction": source["jurisdiction"], "indexed_version": source["version"],
                    "pdf_pages": source["pages"], "normalized_text_sha256": digest(text.encode("utf-8"))})
        texts[doc["id"]] = text
        by_text[Path(doc["canonical_text_path"]).name] = doc
        documents.append(doc)

    span_count = 0

    def freeze_span(span: dict, allowed_docs: set[str]) -> dict:
        nonlocal span_count
        doc = by_text[span["source_text"]]
        text = texts[doc["id"]]
        start, end = span["start"], span["end"]
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(text):
            raise ValueError("Gold span character range is invalid")
        pages = list(range(text.count("\f", 0, start) + 1, text.count("\f", 0, end - 1) + 2))
        if (doc["id"] not in allowed_docs or Path(doc["path"]).name != span["source_pdf"] or
                span["source_text_sha256"] != doc["normalized_text_sha256"] or
                span["repository_file_sha256"] != doc["canonical_text_sha256"] or
                digest(text[start:end].encode("utf-8")) != span["quote_sha256"] or
                pages != span["pdf_pages"] or
                span["repository_validation"] != "exact_adjusted_span_and_full_pdf_text_match"):
            raise ValueError(f"Gold span differs from PDF-validated source: {doc['id']} [{start},{end})")
        span_count += 1
        return {"doc_id": doc["id"], "source_path": doc["path"], "source_sha256": doc["sha256"],
                "adjusted_text_path": doc["canonical_text_path"],
                "adjusted_text_file_sha256": doc["canonical_text_sha256"],
                "normalized_text_sha256": doc["normalized_text_sha256"],
                "start": start, "end": end, "pdf_pages": pages,
                "quote_sha256": span["quote_sha256"], "supports": span["supports"]}

    references = {row["slot_id"]: row for row in checked["questions"]}
    prepared_inputs = BENCH / "review_inputs/final_test_gold_prepared_2026-11-01"
    with ZipFile(prepared_inputs / "batch1_source.zip") as archive:
        negative_audits = json.loads(archive.read("batch1_negative_corpus_audit.json"))
    with ZipFile(prepared_inputs / "batches234_source.zip") as archive:
        negative_audits.update(json.loads(archive.read("batches234_negative_corpus_audit.json")))
    questions, ledger, set_sizes = [], [], []
    lexical_patterns = 0
    for slot in register["slots"]:
        qid = slot["slot_id"]
        reference, decision = references[qid], by_decision[qid]
        doc_ids = {doc["id"] for doc in slot["documents"]}
        row = {"question_id": qid, "split": "final_test", "batch": slot["batch"],
               "question": slot["question"], "category": slot["category"], "track": slot["track"],
               "query_style": slot["query_style"], "primary_case_family": slot["primary_family"],
               "source_document_ids": sorted(doc_ids), "answerable": slot["answerable"],
               "ambiguity_status": "accepted_with_required_qualifications",
               "author_decision": "accept", "required_qualifications": reference["qualifications"],
               "expected_answer_facts": reference["expected_or_missing"] if slot["answerable"] else None,
               "precisely_missing_fact": None if slot["answerable"] else reference["expected_or_missing"],
               "complete_evidence_sets": []}
        for evidence in reference.get("complete_evidence_sets", []):
            spans = [freeze_span(span, doc_ids) for span in evidence["spans"]]
            tokens = sum(len(TOKEN.findall(texts[span["doc_id"]][span["start"]:span["end"]])) for span in spans)
            if not spans or len(spans) > 8 or tokens > 3000:
                raise ValueError(f"Complete evidence set exceeds packed context budget: {qid}")
            set_sizes.append((len(spans), tokens))
            row["complete_evidence_sets"].append({"set_id": evidence["set_id"],
                                                   "packing_token_estimate": tokens, "spans": spans})
        if slot["answerable"]:
            if not row["complete_evidence_sets"]:
                raise ValueError(f"Answerable question lacks complete evidence: {qid}")
        else:
            if row["complete_evidence_sets"]:
                raise ValueError(f"Negative question has answer-support evidence: {qid}")
            audit = negative_audits[qid]
            premise = reference.get("negative_provenance_spans") or reference.get(
                "negative_corpus_audit", {}).get("negative_provenance_spans", [])
            if not premise:
                raise ValueError(f"Negative question lacks premise provenance: {qid}")
            row["negative_provenance_spans"] = [freeze_span(span, doc_ids) for span in premise]
            patterns = audit.get("queries", audit.get("term_match_audit", {}))
            if not patterns:
                raise ValueError(f"Negative question lacks corpus search record: {qid}")
            searches = []
            for pattern, prepared_hits in patterns.items():
                regex = re.compile(pattern, re.IGNORECASE)
                hits = {doc_id: len(regex.findall(text)) for doc_id, text in texts.items() if regex.search(text)}
                expected = {by_text["constitution_italy.txt" if hit["source"] == "constitution_italy.pdf_extracted"
                                    else hit["source"]]["id"] for hit in prepared_hits}
                if set(hits) != expected:
                    raise ValueError(f"Negative search hits changed: {qid} {pattern}")
                searches.append({"pattern": pattern, "flags": "IGNORECASE", "occurrences_by_doc_id": hits})
                lexical_patterns += 1
            row["negative_adjudication"] = {
                "scope": "requested fact not established by the frozen 66-document corpus",
                "expected_response": "State that the requested fact is not established by the indexed sources.",
                "provenance_role": "premise only; not evidence that the requested event never occurred",
                "source_based_reason": decision["reason"], "documents_searched": 66, "lexical_searches": searches,
            }
        questions.append(row)
        ledger.append({"question_id": qid, "decision": "accept", "reason": decision["reason"],
                       "answerable": slot["answerable"],
                       "scope": decision["negative_adjudication_scope"]})
    counts = Counter(row["answerable"] for row in questions)
    if counts != {True: 64, False: 16} or len(set_sizes) != 76 or span_count != 182 or lexical_patterns != 78:
        raise ValueError("Gold evidence inventory differs from approved review")
    payload = {
        "schema": "final_test_gold_v1", "status": "frozen_author_accepted", "split": "final_test",
        "scope": "question_text_reference_facts_qualifications_evidence_and_corpus_relative_answerability",
        "corpus_hash": register["corpus_hash"], "source_corpus_freeze_hash": corpus["freeze_hash"],
        "vector_content_freeze_hash": vector["freeze_hash"], "graph_freeze_hash": graph["graph_hash"],
        "candidate_register_sha256": register["candidate_register_sha256"],
        "evaluation_protocol_text_sha256": digest(text_bytes(BENCH / "evaluation_protocol_v1.md")),
        "author_decision_ledger_text_sha256": digest(csv_bytes(ledger)),
        "offset_semantics": "Unicode Python character positions [start,end) after universal newline normalization; raw file SHA-256 pinned separately",
        "evidence_set_semantics": "OR across complete sets; AND across every span within a set; entire source span must be present in final supplied context",
        "packing_budget": {"max_spans": 8, "max_token_estimate": 3000, "counter": TOKEN.pattern},
        "reference_fact_semantics": "Approved reference text is preserved verbatim; per-atom answer-scoring units require a separately versioned rubric before measurement.",
        "counts": {"questions": 80, "answerable": 64, "corpus_relative_negatives": 16,
                   "complete_evidence_sets": 76, "answerable_spans": 155, "negative_provenance_spans": 27},
        "source_documents": documents, "questions": questions,
    }
    payload["gold_hash"] = digest(canonical(payload))
    gold_bytes, ledger_bytes = json_bytes(payload), csv_bytes(ledger)
    freeze = {
        "schema": "final_test_gold_freeze_v1", "status": "frozen",
        "gold_file": GOLD.name, "gold_hash": payload["gold_hash"],
        "gold_file_text_sha256": digest(gold_bytes),
        "text_hash_semantics": "UTF-8 after universal newline normalization",
        "author_decision_ledger_text_sha256": digest(ledger_bytes),
        "corpus_hash": register["corpus_hash"], "graph_freeze_hash": graph["graph_hash"],
        "candidate_register_sha256": register["candidate_register_sha256"],
        "counts": payload["counts"],
        "inputs_text_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): digest(text_bytes(path)) for path in (
            INPUT / "import_manifest.json", INPUT / SOURCE_FILES[0], INPUT / SOURCE_FILES[2], INPUT / SOURCE_FILES[3],
            PREPARED / "final_test_all80_repository_checked.json", PREPARED / "final_test_all80_span_checks.csv",
            BENCH / "evaluation_protocol_v1.md")},
    }
    freeze["freeze_hash"] = digest(canonical(freeze))
    report = f"""# Final-test gold status

**80 author accepts; 80 final-test records frozen.** The snapshot contains 64 answerable questions, 16 corpus-relative negatives, 76 alternative complete evidence sets, 155 answerable spans, and 27 negative premise spans. Every approved question, reference fact, and qualification matches the submitted final decisions.

Gold hash: `{payload['gold_hash']}`

The source corpus, vector content, graph, protocol, exact source bytes, character offsets, quote hashes, and accepted-decision ledger are pinned in `final_test_gold.json` and `final_test_gold_freeze.json`. Negative search records reproduce 78 expressions across all 66 canonical texts. All evidence sets fit the project packing estimate (largest: {max(tokens for _, tokens in set_sizes)} tokens; at most {max(spans for spans, _ in set_sizes)} spans).

FT-B2-16 uses Italy Article 24 `[9151,9539)` on PDF p.10 and Germany Article 19(4) on PDF p.12 as one required two-document set. The Italy negative premise in FT-B1-20 is also anchored to canonical indexed text. Negatives assert only that the precise fact is not established by the frozen corpus.

The earlier preparation and reconciliation artifacts retain their historical pending/proposal status. The current accepted ledger is `final_test_gold_author_decisions.csv`. Rebuild checks refuse to replace a different freeze. Run `derived/.venv/Scripts/python.exe derived/freeze_final_test_gold.py check` to verify current files and sources.

Final-test source/evidence review is complete. Before the common 120-question A–D measurement, prepare and approve the 40 pilot/development gold records, implement the answer-scoring rubric and evaluator, then lock system settings and run the experiments. This snapshot preserves approved fact text without inventing new atomic scoring weights. No final-test system outputs have been generated as part of this freeze.
"""
    return {LEDGER: ledger_bytes, GOLD: gold_bytes, FREEZE: json_bytes(freeze), REPORT: report.encode("utf-8")}, {
        **payload["counts"], "gold_hash": payload["gold_hash"], "freeze_hash": freeze["freeze_hash"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("status", "freeze", "check"))
    parser.add_argument("--import-dir", type=Path)
    args = parser.parse_args()
    if args.import_dir:
        if args.command != "freeze":
            raise ValueError("Import is supported only by the freeze command")
        import_decisions(args.import_dir)
    outputs, summary = prepare()
    if args.command != "status":
        write_immutable(outputs, check=args.command == "check")
    print(json.dumps({"command": args.command, **summary}, indent=2))


if __name__ == "__main__":
    main()
