"""Create a source-linked, case-grouped review sheet for the provisional graph."""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import defaultdict
from datetime import date

from candidate_pipeline import HERE, ROOT, sha

REVIEW = HERE / "review"
SHEET = REVIEW / "graph_review_sheet.md"
LEDGER = REVIEW / "graph_review_decisions.csv"
CORRECTIONS = REVIEW / "graph_review_corrections.csv"
SEED = REVIEW / "candidate_semantic_seed.json"
MANUAL = REVIEW / "candidate_semantic_annotations.json"
CITATIONS = REVIEW / "case_mention_review.json"
LEADS = REVIEW / "case_mention_leads.csv"
MANIFEST = REVIEW / "vector_corpus_content_manifest.json"
PILOT = HERE / "benchmark" / "pilot_question_drafts.json"
DEVELOPMENT = HERE / "benchmark" / "development_question_drafts.json"


def one_line(value: str) -> str:
    return " ".join(value.split())


def prepared() -> tuple[bytes, list[str]]:
    content = json.loads(MANIFEST.read_text(encoding="utf-8"))
    source = {row["path"]: row for row in content["source_documents"]}
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    manual = json.loads(MANUAL.read_text(encoding="utf-8"))
    citations = json.loads(CITATIONS.read_text(encoding="utf-8"))
    if (seed["corpus_hash"] != content["corpus_hash"] or
            manual["corpus_hash"] != content["corpus_hash"]):
        raise RuntimeError("Graph annotations differ from frozen corpus")
    question_cases = set()
    for path in (PILOT, DEVELOPMENT):
        for question in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            question_cases.update(question.get("source_doc_ids") or
                                  ([question["case_id"]] if question.get("case_id") else []))
    leads = {}
    with LEADS.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["path"], int(row["page"]), int(row["start"]), row["target_case_id"])
            leads[key] = row
    by_case = defaultdict(list)
    ids = []
    for origin, records in (("pilot", seed["assessments"]),
                            ("development", manual["assessments"])):
        for row in records:
            path = row["source_path"]
            if source[path]["sha256"] != row["source_sha256"] or \
               sha((ROOT / path).read_bytes()) != row["source_sha256"]:
                raise RuntimeError(f"Assessment source changed: {row['id']}")
            review_id = f"finding:{row['id']}"
            ids.append(review_id)
            if origin == "pilot":
                rec = source[path]
                adjusted = ROOT / rec["canonical_text_path"]
                if sha(adjusted.read_bytes()) != rec["canonical_text_sha256"]:
                    raise RuntimeError(f"Pilot adjusted text changed: {row['id']}")
                support = row["candidate_support"]
                chunk = adjusted.read_text(encoding="utf-8")[support["start"]:support["end"]]
                if one_line(row["anchor"]).casefold() not in one_line(chunk).casefold():
                    raise RuntimeError(f"Pilot anchor absent from support chunk: {row['id']}")
                evidence = [(support["page"], chunk)]
            else:
                evidence = [(row["page"], row["quote"])]
            evidence.extend((item["page"], item["quote"])
                            for item in row.get("context_supports", []))
            if not evidence[0][1]:
                raise RuntimeError(f"Finding has no review quote: {row['id']}")
            by_case[row["case_id"]].append({
                "id": review_id, "type": "finding", "origin": origin,
                "path": path, "page": row["page"], "article": row["article"],
                "issue": row["issue"], "outcome": row["outcome"],
                "qualification": row["qualification"], "evidence": evidence,
            })
    for row in citations["decisions"]:
        key = (row["path"], int(row["page"]), int(row["start"]), row["target_case_id"])
        lead = leads.get(key)
        if lead is None or source[row["path"]]["sha256"] != row["source_sha256"]:
            raise RuntimeError(f"Citation source or lead changed: {key}")
        case_id = next(item["id"] for item in content["source_documents"]
                       if item["path"] == row["path"])
        review_id = f"citation:{case_id}:{row['page']}:{row['start']}:{row['target_case_id']}"
        ids.append(review_id)
        by_case[case_id].append({"id": review_id, "type": "citation",
                                 "path": row["path"], "page": int(row["page"]),
                                 "target": row["target_case_id"],
                                 "attribution": row["attribution"],
                                 "decision": row["decision"],
                                 "evidence": [(int(row["page"]), lead["context"])]})
    if len(ids) != 91 or len(set(ids)) != 91 or len(by_case) != 46:
        raise RuntimeError("Expected 63 findings and 28 mentions across 46 judgments")
    lines = ["# Kosovo graph review sheet", "",
             "Review 63 proposed findings and 28 case mentions against the original PDFs.",
             "The quoted text and page links are navigation evidence, not automatic legal approval.",
             "Record `accept`, `revise`, or `reject` and the review date in `graph_review_decisions.csv`.",
             "Use its `pdfverification` column for concise source-page evidence when confirming a finding.",
             "For `revise` or `reject`, record the reason and correction in `graph_review_corrections.csv` using the same review ID.",
             "Check the Court's own finding, article, specific issue, outcome, qualification, and any omitted issue.",
             "For case mentions, decide whether the Court itself relies on the cited case or merely reports a party's submission.",
             "The frozen corpus contains unofficial working English translations; record uncertainty in the corrections file.", "",
             f"Corpus hash: `{content['corpus_hash']}`. Question-source judgments are listed first.", ""]
    ordered = sorted(by_case, key=lambda case: (case not in question_cases, case))
    for case_id in ordered:
        entries = sorted(by_case[case_id], key=lambda item: (item["page"], item["type"], item["id"]))
        rel = entries[0]["path"]
        case_label = rel.rsplit("/", 1)[-1].removesuffix(".pdf").replace("-", "/")
        lines.extend([f"## {case_label} — {case_id} {'(question source)' if case_id in question_cases else ''}", "",
                      f"Original PDF: [`{rel}`](../../{rel})", ""])
        for item in entries:
            page_link = f"../../{rel}#page={item['page']}"
            lines.extend([f"### `{item['id']}`", "",
                          f"Source: [PDF page {item['page']}]({page_link})", ""])
            if item["type"] == "finding":
                lines.append(f"Proposed finding ({item['origin']}): Article {item['article']}; "
                             f"issue `{item['issue']}`; outcome `{item['outcome']}`.")
                lines.append(f"Qualification: {item['qualification']}")
            else:
                lines.append(f"Proposed mention: {case_id} → {item['target']}; "
                             f"`{item['decision']}` / `{item['attribution']}`.")
            lines.append("")
            for page, quote in item["evidence"]:
                lines.extend([f"Evidence on PDF page {page}: {one_line(quote)}", ""])
    return ("\n".join(lines) + "\n").encode("utf-8"), sorted(ids)


def ledger_rows() -> list[dict]:
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_ledger(ids: list[str]) -> dict[str, int]:
    rows = ledger_rows()
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        if csv.DictReader(stream).fieldnames != ["review_id", "decision", "reviewed_on", "pdfverification"]:
            raise RuntimeError("Graph decision ledger has unexpected columns")
    if len(rows) != len(ids) or {row["review_id"] for row in rows} != set(ids):
        raise RuntimeError("Graph decision ledger IDs differ from review sheet")
    with CORRECTIONS.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["review_id", "correction"]:
            raise RuntimeError("Graph corrections file has unexpected columns")
        notes = list(reader)
    corrections = {row["review_id"]: row["correction"].strip() for row in notes}
    if len(corrections) != len(notes):
        raise RuntimeError("Duplicate graph correction ID")
    counts = {key: 0 for key in ("pending", "accept", "revise", "reject")}
    for row in rows:
        decision = row["decision"]
        if decision not in counts:
            raise RuntimeError(f"Invalid graph review decision: {row['review_id']}")
        counts[decision] += 1
        if decision != "pending":
            if not row["reviewed_on"]:
                raise RuntimeError(f"Graph decision lacks date: {row['review_id']}")
            date.fromisoformat(row["reviewed_on"])
        if decision == "accept" and row["review_id"].startswith("finding:") and \
                not row["pdfverification"].strip():
            raise RuntimeError(f"Accepted finding lacks PDF verification: {row['review_id']}")
        if decision in {"revise", "reject"} and not corrections.get(row["review_id"]):
            raise RuntimeError(f"Graph revision/rejection lacks correction: {row['review_id']}")
        if decision in {"pending", "accept"} and row["review_id"] in corrections:
            raise RuntimeError(f"Graph correction has no revise/reject decision: {row['review_id']}")
    if set(corrections) - set(ids):
        raise RuntimeError("Graph correction ID is absent from review sheet")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload, ids = prepared()
    if args.check:
        if not SHEET.exists() or SHEET.read_bytes() != payload:
            raise SystemExit("Graph review sheet is stale")
    else:
        SHEET.write_bytes(payload)
        if not LEDGER.exists():
            output = io.StringIO(newline="")
            writer = csv.DictWriter(output, fieldnames=["review_id", "decision", "reviewed_on", "pdfverification"])
            writer.writeheader()
            writer.writerows({"review_id": review_id, "decision": "pending", "reviewed_on": "",
                              "pdfverification": ""}
                             for review_id in ids)
            LEDGER.write_bytes(output.getvalue().encode("utf-8"))
        if not CORRECTIONS.exists():
            CORRECTIONS.write_text("review_id,correction\n", encoding="utf-8")
    print(json.dumps({"items": len(ids), "decisions": check_ledger(ids),
                      "sheet": str(SHEET), "ledger": str(LEDGER), "checked": args.check}))
