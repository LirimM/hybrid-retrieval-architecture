"""Create source-page leads for review; excerpts and dates are not verified facts."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from pypdf import PdfReader

from review_workflow import HERE, REVIEW, ROOT

DATE = re.compile(r"\b\d{1,2}\s+[A-Za-z]+\s+20\d{2}\b")
REASONS = re.compile(r"(?i)\bFOR\s+THESE\s+REASONS\b")
DECIDES = re.compile(r"(?i)\bDECIDES\b")
OUT = HERE / "review" / "triage.csv"
INVENTORY = {row["path"]: row for row in json.loads((HERE / "audit" / "inventory.json").read_text(encoding="utf-8"))["records"]}


def packet(row: dict) -> dict:
    rel = row["path"]
    result = {"path": rel, "kind": row["kind"], "source_sha256": row["source_sha256"],
              "selection": row["review"]["decision"], "source_page": "", "operative_lead": "",
              "date_mention_near_lead_unverified": "", "case_ids_mentioned_unverified": "",
              "quality_flags": "", "note": "Screening only; check full source and court record"}
    if not rel.lower().endswith(".pdf"):
        result["quality_flags"] = "structured replacement candidate; inspect XML provenance and legal version"
        return result
    flags = []
    if row["screening"]["empty_pages"]:
        flags.append("empty p." + ",".join(map(str, row["screening"]["empty_pages"])))
    if row["screening"]["subsequently_amended_label"]:
        flags.append("subsequently amended label")
    if rel.endswith("Italy.pdf"):
        flags.append("defective PDF; use XML candidate")
    result["quality_flags"] = "; ".join(flags)
    if row["kind"] != "judgment":
        return result
    reader = PdfReader(str(ROOT / rel))
    result["case_ids_mentioned_unverified"] = ";".join(INVENTORY[rel]["case_ids_mentioned"])
    lead = None
    for pattern in (REASONS, DECIDES):
        for index in range(len(reader.pages) - 1, -1, -1):
            page = (reader.pages[index].extract_text() or "").replace("\r\n", "\n")
            matches = list(pattern.finditer(page))
            if matches:
                lead = (index + 1, matches[-1].start(), page)
                break
        if lead:
            break
    if lead:
        page_number, start, page = lead
        excerpt = " ".join(page[start:start + 1600].split())
        result["source_page"] = page_number
        result["operative_lead"] = excerpt
        # A later date may name the challenged decision or a remedy deadline.
        # Keep only a nearby pre-DECIDES mention as a lead, never a verified date.
        match = DATE.search(re.split(r"(?i)\bDECIDES\b", excerpt[:350], maxsplit=1)[0])
        if match:
            result["date_mention_near_lead_unverified"] = match.group()
    else:
        result["quality_flags"] += "; operative cue not found"
    return result


def main() -> None:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    records = [packet(row) for row in data["records"]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps({"rows": len(records), "judgment_leads": sum(bool(r["source_page"]) for r in records),
                      "output": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
