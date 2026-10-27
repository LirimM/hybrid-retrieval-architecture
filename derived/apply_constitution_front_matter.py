"""Record Constitute PDF first-page version labels without inferring legal currency.

The PDF generation timestamp is distinct from founding, amendment, and effective
dates. Denmark's front matter has no amendments-through label.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re

from pypdf import PdfReader

from review_workflow import REVIEW, ROOT

FOUNDING = re.compile(r"\bConstitution of\s+(\d{4})\b", re.I)
AMENDMENTS = re.compile(r"\bAmendments through\s+(\d{4})\b", re.I)
REINSTATED = re.compile(r"\bReinstated in\s+(\d{4})\b", re.I)
GENERATED = re.compile(r"\bPDF generated:\s*([^\n]+)", re.I)


def generate() -> tuple[bytes, dict[str, int]]:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    counts = {"constitute_pdfs": 0, "founding_years": 0,
              "amendment_years": 0, "amendment_years_added": 0,
              "amendment_year_absent": 0, "italy_separate_source": 0}
    for record in data["records"]:
        if record["kind"] != "constitution" or record["review"]["decision"] != "include":
            continue
        if record["path"] == "resources/constitutions/Italy.pdf":
            counts["italy_separate_source"] += 1
            continue
        rel = record["path"]
        source = ROOT / rel
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != record["source_sha256"]:
            raise RuntimeError(f"PDF hash changed: {rel}")
        raw = PdfReader(str(source)).pages[0].extract_text() or ""
        compact = " ".join(raw.split())
        founding = FOUNDING.search(compact)
        amendments = AMENDMENTS.search(compact)
        reinstated = REINSTATED.search(compact)
        generated = GENERATED.search(raw)
        if not founding or not generated:
            raise RuntimeError(f"Expected Constitute front matter missing: {rel}")
        counts["constitute_pdfs"] += 1
        counts["founding_years"] += 1
        amendment_year = amendments.group(1) if amendments else None
        counts["amendment_years" if amendment_year else "amendment_year_absent"] += 1
        dates = record["review"]["dates"]
        if dates["amendments_through"] and amendment_year and str(dates["amendments_through"]) != amendment_year:
            raise RuntimeError(f"Existing amendment year conflicts with front matter: {rel}")
        if not dates["amendments_through"] and amendment_year:
            dates["amendments_through"] = amendment_year
            counts["amendment_years_added"] += 1
        if not dates["revision_label"]:
            label = f"Constitute front matter: constitution of {founding.group(1)}"
            if reinstated:
                label += f", reinstated in {reinstated.group(1)}"
            if amendment_year:
                label += f", amendments through {amendment_year}"
            dates["revision_label"] = label
        dates["front_matter_evidence"] = {
            "method": "original_pdf_first_page_constitute_label_v1",
            "source_sha256": digest,
            "page": 1,
            "founding_year": founding.group(1),
            "reinstated_year": reinstated.group(1) if reinstated else None,
            "amendments_through_year": amendment_year,
            "subsequently_amended_label": bool(re.search(r"\bSubsequently amended\b", compact, re.I)),
            "pdf_generated_as_printed": generated.group(1).strip(),
        }
    if counts["constitute_pdfs"] != 19 or counts["amendment_years"] != 18 or counts["italy_separate_source"] != 1:
        raise RuntimeError(f"Unexpected constitution label coverage: {counts}")
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload, summary = generate()
    if args.check:
        if REVIEW.read_bytes() != payload:
            raise SystemExit("Constitution front-matter evidence differs")
    else:
        REVIEW.write_bytes(payload)
    print(json.dumps({**summary, "checked": args.check}))
