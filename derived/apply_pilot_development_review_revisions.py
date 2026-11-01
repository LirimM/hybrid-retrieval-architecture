"""Reproduce the ten draft corrections and their subsequent review decisions."""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import sqlite3
from collections import Counter
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
INPUT = BENCH / "review_inputs/pilot_development_2026-11-01"
OVERRIDES = INPUT / "revision_overrides.json"
CONFIRMATION = INPUT / "revision_confirmation_2026-11-01.json"
SPLITS = ("pilot_question_drafts.json", "development_question_drafts.json")
REVIEW = BENCH / "pilot_development_applied_revisions.md"
SHEET = BENCH / "question_review_sheet.md"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def evidence_from_spec(spec: dict, documents: dict, db: sqlite3.Connection) -> dict:
    doc = documents[spec["doc_id"]]
    pdf = ROOT / doc["path"]
    adjusted = ROOT / doc["canonical_text_path"]
    if sha(pdf.read_bytes()) != doc["sha256"] or sha(adjusted.read_bytes()) != doc["canonical_text_sha256"]:
        raise ValueError(f"Frozen source hash differs: {spec['doc_id']}")
    text = adjusted.read_text(encoding="utf-8")
    start, end = spec["start"], spec["end"]
    quote = text[start:end]
    if not quote or spec["paragraph"] not in {282, 283} or not quote.startswith(f"{spec['paragraph']}."):
        raise ValueError("Compensation evidence span starts at unexpected paragraph")
    if text.count("\f", 0, start) + 1 != spec["page"] or text.count("\f", 0, end - 1) + 1 != spec["page"]:
        raise ValueError("Compensation evidence span crosses a source page")
    chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                       (spec["chunk_id"],)).fetchone()
    if (chunk is None or chunk[0] != spec["doc_id"] or chunk[1] != spec["page"] or
            not chunk[2] <= start < end <= chunk[3] or text[chunk[2]:chunk[3]] != chunk[4]):
        raise ValueError("Compensation evidence span differs from frozen chunk")
    page_text = PdfReader(str(pdf)).pages[spec["page"] - 1].extract_text() or ""
    compact = lambda value: "".join(value.split()).casefold()
    if compact(quote) not in compact(page_text):
        raise ValueError("Compensation evidence quote absent from original PDF page")
    return {"doc_id": spec["doc_id"], "source_sha256": doc["sha256"],
            "page": spec["page"], "chunk_id": spec["chunk_id"],
            "quote_start": start, "quote_end": end, "quote": quote}


def prepare() -> tuple[dict[Path, bytes], dict[Path, bytes]]:
    overrides = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    confirmation = json.loads(CONFIRMATION.read_text(encoding="utf-8"))
    if (confirmation["source_review"] != "revision_confirmation_review.txt" or
            sha((INPUT / confirmation["source_review"]).read_bytes()) !=
            confirmation["source_review_sha256"]):
        raise ValueError("Follow-up review source differs")
    with (INPUT / "question_review_decisions_imported.csv").open(encoding="utf-8-sig", newline="") as stream:
        review = list(csv.DictReader(stream))
    revised = {r["question_id"] for r in review if r["decision"] == "revise"}
    if (len(review) != 40 or Counter(r["decision"] for r in review) != {"accept": 30, "revise": 10} or
            revised != set(overrides["questions"]) | {"dev_comparative_002"}):
        raise ValueError("Revision overrides differ from the supplied 40-row review")
    confirmed = confirmation["decisions"]
    if set(confirmed) != revised or any(entry["decision"] != "accept" or
                                        not entry["comment"].strip() for entry in confirmed.values()):
        raise ValueError("Follow-up review does not confirm exactly the ten revisions")
    documents = {row["id"]: row for row in json.loads(
        (ROOT / "derived/artifacts/candidate/source_manifest.json").read_text(encoding="utf-8"))}
    outputs: dict[Path, bytes] = {}
    snapshots: dict[Path, bytes] = {}
    old_by_id: dict[str, dict] = {}
    new_by_id: dict[str, dict] = {}
    db = sqlite3.connect(ROOT / "derived/artifacts/candidate/lookup.sqlite3")
    try:
        for name in SPLITS:
            path = BENCH / name
            snapshot = INPUT / name.replace(".json", "_before_revision.json")
            old_bytes = snapshot.read_bytes() if snapshot.exists() else path.read_bytes()
            if sha(old_bytes) != overrides["base_sha256"][name]:
                raise ValueError(f"Base draft hash differs: {name}")
            snapshots[snapshot] = old_bytes
            payload = json.loads(old_bytes)
            old_rows = {row["id"]: copy.deepcopy(row) for row in payload["questions"]}
            for row in payload["questions"]:
                qid = row["id"]
                if qid in overrides["questions"]:
                    row["question"] = overrides["questions"][qid]
                if qid == "dev_kosovo_004":
                    fix = overrides[qid]
                    row["expected_atomic_facts"] = fix["expected_atomic_facts"]
                    row["required_qualifications"] = fix["required_qualifications"]
                    row["explicit_case_query_variant"] = fix["explicit_case_query_variant"]
                    row["source_evidence"] = [evidence_from_spec(s, documents, db)
                                              for s in fix["evidence_spans"]]
                    row["acceptable_evidence_sets"] = [[s["chunk_id"] for s in fix["evidence_spans"]]]
                elif qid == "dev_comparative_002":
                    fact = overrides[qid]["expected_atomic_facts_to_append"]
                    if fact in row["expected_atomic_facts"]:
                        raise ValueError("Finland residual fact is already present in base draft")
                    row["expected_atomic_facts"].append(fact)
                if qid in confirmed and row["answerable"] is False:
                    row["review_status"] = "draft_corpus_relative_negative_reviewed_not_gold"
                    row["required_qualifications"] = [
                        "The frozen 66-document corpus does not establish the requested later fact; do not claim the event never occurred."]
                    row["unanswerability_review"]["status"] = "corpus_relative_reviewed_not_gold"
                    row["unanswerability_review"]["audit_reference"] = (
                        "review_inputs/pilot_development_2026-11-01/pilot_development_negative_corpus_audit.csv")
                old_by_id[qid] = old_rows[qid]
                new_by_id[qid] = row
            outputs[path] = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    finally:
        db.close()
    if len(old_by_id) != 40 or len(new_by_id) != 40:
        raise ValueError("Draft inventory is incomplete")
    for qid, new in new_by_id.items():
        old = old_by_id[qid]
        changed = {key for key in new if new[key] != old[key]}
        expected = ({"question", "expected_atomic_facts", "required_qualifications",
                     "source_evidence", "acceptable_evidence_sets", "explicit_case_query_variant"}
                    if qid == "dev_kosovo_004" else
                    {"expected_atomic_facts"} if qid == "dev_comparative_002" else
                    {"question", "review_status", "required_qualifications", "unanswerability_review"}
                    if qid in overrides["questions"] else set())
        if changed != expected:
            raise ValueError(f"Unexpected changed fields for {qid}: {changed ^ expected}")
    lines = ["# Applied pilot/development draft revisions", "",
             "The ten revisions are applied to the draft JSON and accepted in the question review ledger after the supplied follow-up review. The eight negatives are supported only as corpus-relative abstention questions by the recorded 66-document audit. No gold evidence or scoring record is frozen.", ""]
    for qid in sorted(revised):
        old, new = old_by_id[qid], new_by_id[qid]
        lines += [f"## {qid}", "", f"- Previous question: {old['question']}",
                  f"- Revised question: {new['question']}"]
        if qid == "dev_kosovo_004":
            lines += ["- Revised facts: " + "; ".join(new["expected_atomic_facts"]),
                      "- New source spans: KI185/21 original PDF p.54 §§282–283; exact adjusted-text offsets 188773–188986 and 189282–189648.",
                      "- Date guard: neither 7 nor 9 August 2019 is scored."]
        elif qid == "dev_comparative_002":
            lines += ["- Added fact: " + overrides[qid]["expected_atomic_facts_to_append"]]
        else:
            lines += ["- Review: accepted as a corpus-relative negative; the frozen corpus does not establish the later fact, and the event must not be described as never occurring."]
        lines += [""]
    lines += ["All eight negative stems use `if so`; this shared phrasing may cue answerability. These pilot/development questions are exploratory. Address that cue in scoring or a documented wording revision before gold freeze, and report negative results separately.", ""]
    outputs[REVIEW] = "\n".join(lines).encode("utf-8")
    ledger = io.StringIO(newline="")
    writer = csv.DictWriter(ledger, fieldnames=["question_id", "decision", "comment"],
                            lineterminator="\n")
    writer.writeheader()
    for entry in review:
        qid = entry["question_id"]
        if qid in confirmed:
            if confirmed[qid]["question"] != new_by_id[qid]["question"]:
                raise ValueError(f"Follow-up review confirms a different question: {qid}")
            writer.writerow({"question_id": qid, **{key: confirmed[qid][key]
                                                      for key in ("decision", "comment")}})
        else:
            writer.writerow(entry)
    outputs[BENCH / "question_review_decisions.csv"] = ledger.getvalue().encode("utf-8")
    return outputs, snapshots


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, snapshots = prepare()
    for path, data in {**snapshots, **outputs}.items():
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise ValueError(f"Draft revision output differs: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    from prepare_question_review import OUTPUT as REVIEW_SHEET, generate
    sheet = generate()
    if args.check:
        if REVIEW_SHEET.read_bytes() != sheet:
            raise ValueError("Question review sheet differs after draft revision")
    else:
        REVIEW_SHEET.write_bytes(sheet)
    print(json.dumps({"drafts": 40, "changed": 10, "accepted": 40,
                      "ledger_revisions_open": 0,
                      "check": args.check}, indent=2))


if __name__ == "__main__":
    main()
