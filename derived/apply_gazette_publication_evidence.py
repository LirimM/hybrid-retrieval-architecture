"""Apply individually checked Official Gazette judgment publication records.

The input contains exact judgment act numbers, not dissent (MEND) or correction
records. It was checked against official Gazette ActDetail pages on 2026-10-27.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date

from review_workflow import HERE, REVIEW

INPUT = HERE / "review" / "review_inputs" / "gazette_judgment_publications_2026-10-27.json"
GAZETTE_URL = re.compile(r"https://gzk\.rks-gov\.net/ActDetail\.aspx\?ActID=\d+\Z")


def generate() -> tuple[bytes, dict[str, int]]:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    evidence = json.loads(INPUT.read_text(encoding="utf-8"))
    if evidence["scope"] != "official_gazette_judgment_act_detail_manual_check_v1":
        raise RuntimeError("Unexpected Gazette evidence scope")
    checked_on = date.fromisoformat(evidence["checked_on"]).isoformat()
    records = {case_id: rec for rec in data["records"]
               if rec["kind"] == "judgment" and rec["review"]["decision"] == "include"
               for case_id in rec["case_ids"]}
    if len(evidence["records"]) != 28:
        raise RuntimeError("Expected 28 individually checked Gazette records")
    seen = set()
    updated = 0
    for item in evidence["records"]:
        case_id = item["case_id"]
        if case_id in seen or case_id not in records:
            raise RuntimeError(f"Duplicate or unknown case: {case_id}")
        seen.add(case_id)
        expected_act = ("GJK-KI184/23 dhe KI185/23-AKGJ" if case_id == "KI184/23"
                        else f"GJK-{case_id}-AKGJ")
        if item["act_number"] != expected_act or not GAZETTE_URL.fullmatch(item["record_url"]):
            raise RuntimeError(f"Wrong judgment act or Gazette URL: {case_id}")
        published = date.fromisoformat(item["publication_date"])
        rec = records[case_id]
        dates = rec["review"]["dates"]
        decision = date.fromisoformat(dates["decision_date"])
        source_evidence = dates.get("source_date_evidence") or {}
        if published < decision or source_evidence.get("operative_date") != decision.isoformat():
            raise RuntimeError(f"Gazette date predates or lacks operative support: {case_id}")
        if dates["publication_date"] and dates["publication_date"] != published.isoformat():
            raise RuntimeError(f"Existing publication date conflicts: {case_id}")
        source = rec["review"]["source"]
        if source.get("record_url") and source["record_url"] != item["record_url"]:
            raise RuntimeError(f"Existing record URL conflicts: {case_id}")
        if not dates["publication_date"]:
            updated += 1
        source["record_url"] = item["record_url"]
        dates["publication_date"] = published.isoformat()
        dates["publication_unknown_reason"] = ""
        dates["checked"] = True
        dates["evidence"] = (f"Decision date: original PDF p.{source_evidence['operative_page']} "
                             f"immediately before DECIDES. Publication date and judgment act "
                             f"{item['act_number']}: Official Gazette {item['record_url']}")
        dates["gazette_check"] = {
            "method": "gazette_act_number_and_date_plus_local_operative_clause",
            "record_url": item["record_url"],
            "act_number": item["act_number"],
            "decision_date": decision.isoformat(),
            "publication_date": published.isoformat(),
            "operative_page": source_evidence["operative_page"],
            "checked_on": checked_on,
        }
    payload = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    return payload, {"input_records": len(seen), "new_publication_dates": updated}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload, summary = generate()
    if args.check:
        if REVIEW.read_bytes() != payload:
            raise SystemExit("Gazette publication evidence differs")
    else:
        REVIEW.write_bytes(payload)
    print(json.dumps({**summary, "checked": args.check}))
