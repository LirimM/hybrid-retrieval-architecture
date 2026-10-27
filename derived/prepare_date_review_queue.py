"""Separate printed judgment headers, first-page screening dates, and operative dates."""
from __future__ import annotations

import argparse
import csv
import io
import json

from review_workflow import HERE, REVIEW

TRIAGE = HERE / "review" / "triage.csv"
OUTPUT = HERE / "review" / "date_review_queue.csv"


def generate() -> bytes:
    with TRIAGE.open(encoding="utf-8", newline="") as stream:
        leads = {r["path"]: r for r in csv.DictReader(stream)}
    records = json.loads(REVIEW.read_text(encoding="utf-8"))["records"]
    rows = []
    for rec in records:
        if rec["kind"] != "judgment" or rec["review"]["decision"] != "include":
            continue
        lead = leads[rec["path"]]
        dates = rec["review"]["dates"]
        evidence = dates.get("source_date_evidence") or {}
        rows.append({
            "path": rec["path"], "source_sha256": rec["source_sha256"],
            "first_page_header_as_printed": evidence.get("header_line") or "",
            "first_page_header_date": evidence.get("header_date") or "",
            "first_page_header_status": evidence.get("header_status") or "not_scanned",
            "first_page_any_date_screening_lead": rec["screening"]["first_pages_date_mention_unverified"] or "",
            "operative_page": lead["source_page"],
            "operative_decision_date_lead": lead["date_mention_near_lead_unverified"],
            "decision_date_recorded": dates["decision_date"] or "",
            "publication_date_recorded": dates["publication_date"] or "",
            "publication_unknown_reason": dates.get("publication_unknown_reason") or "",
            "dates_checked": str(bool(dates["checked"])).lower(),
            "review_instruction": (
                "Decision date checked; exact Gazette AKGJ publication date remains unresolved."
                if not dates["publication_date"] else
                "Decision and Gazette publication dates recorded in candidates.json."
                if dates["checked"] else
                "Decision date source-extracted from the operative clause; verify it and find Gazette publication. A blank or malformed header needs separate checking."
            ),
        })
    if len(rows) != 46:
        raise RuntimeError("Expected 46 included judgments")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = generate()
    if args.check:
        if OUTPUT.read_bytes() != payload:
            raise SystemExit("Date queue differs")
    else:
        OUTPUT.write_bytes(payload)
    print(json.dumps({"judgments": 46, "operative_date_leads": sum(bool(r["date_mention_near_lead_unverified"])
                      for r in csv.DictReader(TRIAGE.open(encoding="utf-8", newline=""))
                      if r["kind"] == "judgment" and r["selection"] == "include"),
                      "checked": args.check}))
