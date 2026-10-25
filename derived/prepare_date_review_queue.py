"""Separate judgment cover dates from operative decision-date leads."""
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
        rows.append({
            "path": rec["path"], "source_sha256": rec["source_sha256"],
            "cover_date_mention_not_decision_date": rec["screening"]["first_pages_date_mention_unverified"] or "",
            "operative_page": lead["source_page"],
            "operative_decision_date_lead": lead["date_mention_near_lead_unverified"],
            "decision_date_recorded": dates["decision_date"] or "",
            "publication_date_recorded": dates["publication_date"] or "",
            "dates_checked": str(bool(dates["checked"])).lower(),
            "review_instruction": (
                "Date evidence recorded in candidates.json; no further date review queued."
                if dates["checked"] else
                "Confirm decision date in operative clause; find publication date in a publication record. Cover date may be issuance/date of challenged act."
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
