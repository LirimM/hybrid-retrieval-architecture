"""Pin printed header and operative decision-date evidence from judgment PDFs.

The first-page header is kept separate from the Court's operative decision date.
This step does not infer Gazette publication or mark the full date review checked.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from datetime import datetime

from pypdf import PdfReader

from review_workflow import HERE, REVIEW, ROOT

TRIAGE = HERE / "review" / "triage.csv"
DATE = re.compile(r"\b(\d{1,2})\s*\.?\s+([A-Za-z]+)\s+(20\d{2})\b")
HEADER = re.compile(r"^\s*Prishtina\s*,?\s*(.*)$", re.I)


def iso_date(value: str) -> str | None:
    match = DATE.search(value)
    if not match:
        return None
    normalized = " ".join(match.groups())
    try:
        return datetime.strptime(normalized, "%d %B %Y").date().isoformat()
    except ValueError:
        return None


def first_page_header(text: str) -> tuple[str, str | None, str]:
    for line in text.splitlines()[:30]:
        match = HEADER.match(line)
        if not match:
            continue
        printed = line.strip()
        date = iso_date(match.group(1))
        if date is None:
            status = "blank" if not match.group(1).strip(" ,-.") else "malformed"
        elif len(DATE.findall(match.group(1))) > 1 or re.search(r"\b20\d{2}\b", match.group(1)[DATE.search(match.group(1)).end():]):
            status = "extra_year"
        else:
            status = "parsed"
        return printed, date, status
    return "", None, "missing"


def generate() -> tuple[bytes, dict[str, int]]:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    with TRIAGE.open(encoding="utf-8", newline="") as stream:
        leads = {row["path"]: row for row in csv.DictReader(stream)}
    counts = {"judgments": 0, "header_parsed": 0, "header_problem": 0,
              "operative_dates": 0, "decision_dates_added": 0,
              "publication_dates_unchanged": 0}
    for record in data["records"]:
        if record["kind"] != "judgment" or record["review"]["decision"] != "include":
            continue
        counts["judgments"] += 1
        rel = record["path"]
        source = ROOT / rel
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != record["source_sha256"]:
            raise RuntimeError(f"PDF hash changed: {rel}")
        reader = PdfReader(str(source))
        header_line, header_date, header_status = first_page_header(reader.pages[0].extract_text() or "")
        counts["header_parsed" if header_date else "header_problem"] += 1
        lead = leads[rel]
        if lead["source_sha256"] != digest:
            raise RuntimeError(f"Triage hash changed: {rel}")
        page = int(lead["source_page"])
        if not 1 <= page <= len(reader.pages):
            raise RuntimeError(f"Invalid operative page: {rel}")
        excerpt = lead["operative_lead"]
        before_decides = re.split(r"\bDECIDES\b", excerpt[:350], maxsplit=1, flags=re.I)[0]
        if not before_decides.startswith("FOR THESE REASONS"):
            raise RuntimeError(f"Unexpected operative lead: {rel}")
        operative_date = iso_date(before_decides)
        if bool(operative_date) != bool(lead["date_mention_near_lead_unverified"]):
            raise RuntimeError(f"Operative date lead changed: {rel}")
        if operative_date and operative_date != iso_date(lead["date_mention_near_lead_unverified"]):
            raise RuntimeError(f"Operative date mismatch: {rel}")
        original_page = reader.pages[page - 1].extract_text() or ""
        if "FOR THESE REASONS" not in " ".join(original_page.split()).upper():
            raise RuntimeError(f"Operative cue missing from original PDF: {rel}")
        dates = record["review"]["dates"]
        if operative_date:
            counts["operative_dates"] += 1
            if dates["decision_date"] and dates["decision_date"] != operative_date:
                raise RuntimeError(f"Existing decision date conflicts with operative clause: {rel}")
            if not dates["decision_date"]:
                dates["decision_date"] = operative_date
                counts["decision_dates_added"] += 1
        elif dates["decision_date"] and dates["decision_date"] != header_date:
            raise RuntimeError(f"Decision date lacks source support: {rel}")
        dates["source_date_evidence"] = {
            "method": "original_pdf_header_and_operative_clause_v1",
            "source_sha256": digest,
            "header_page": 1,
            "header_line": header_line,
            "header_date": header_date,
            "header_status": header_status,
            "operative_page": page,
            "operative_date": operative_date,
            "operative_excerpt": excerpt[:350],
        }
        if dates["publication_date"]:
            counts["publication_dates_unchanged"] += 1
    if counts["judgments"] != 46 or counts["operative_dates"] != 45:
        raise RuntimeError(f"Unexpected judgment/date coverage: {counts}")
    payload = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    return payload, counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output, summary = generate()
    if args.check:
        if REVIEW.read_bytes() != output:
            raise SystemExit("Judgment date evidence differs")
    else:
        REVIEW.write_bytes(output)
    print(json.dumps({**summary, "checked": args.check}))
