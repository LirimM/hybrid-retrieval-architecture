"""Close source-printed chronology with explicit unknowns, without inventing dates.

This verifies the PDF-supported decision dates and constitution version labels.
Gazette publication and constitutional effective dates are recorded as unknown
where the reviewed evidence does not establish an exact date. It does not assert
that a constitution PDF is current law.
"""
from __future__ import annotations

import argparse
import hashlib
import json

from review_workflow import REVIEW, ROOT

UNRESOLVED_GAZETTE = {
    "KI105/24", "KI106/25", "KI115/24", "KI121/23", "KI136/24",
    "KI171/24", "KI18/24", "KI190/22", "KI202/25", "KI266/24",
    "KI41/22", "KI49/20", "KI73/24",
}


def generate() -> tuple[bytes, dict[str, int]]:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    counts = {"judgments": 0, "gazette_dates": 0, "gazette_unknown": 0,
              "constitutions": 0, "effective_unknown": 0,
              "amendment_scope_unknown": 0}
    seen_unresolved = set()
    for record in data["records"]:
        if record["review"]["decision"] != "include":
            continue
        rel = record["path"]
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if digest != record["source_sha256"]:
            raise RuntimeError(f"Source PDF changed: {rel}")
        dates = record["review"]["dates"]
        if record["kind"] == "judgment":
            counts["judgments"] += 1
            source = dates.get("source_date_evidence") or {}
            if source.get("source_sha256") != digest or not dates.get("decision_date"):
                raise RuntimeError(f"Decision date lacks pinned source evidence: {rel}")
            if dates.get("publication_date"):
                counts["gazette_dates"] += 1
                if dates.get("checked") is not True:
                    raise RuntimeError(f"Publication date is not reviewed: {rel}")
                continue
            case_id = record["case_ids"][0]
            if case_id not in UNRESOLVED_GAZETTE:
                raise RuntimeError(f"Unexpected missing Gazette date: {rel}")
            seen_unresolved.add(case_id)
            counts["gazette_unknown"] += 1
            dates["publication_unknown_reason"] = (
                "Exact judgment AKGJ ActDetail publication date was not verified in the "
                "Official Gazette lookup through 2026-10-27; no date is inferred "
                "from the PDF header, search results, or dissenting opinions."
            )
            dates["checked"] = True
            dates["evidence"] = (
                f"Decision date: original PDF p.{source.get('operative_page') or source['header_page']} "
                "(source_date_evidence). Publication remains unresolved; see "
                "gazette_publication_lookup_2026-10-27.md."
            )
        else:
            counts["constitutions"] += 1
            if rel.endswith("/Italy.pdf"):
                if dates.get("checked") is not True or not dates.get("effective_unknown_reason"):
                    raise RuntimeError("Italy snapshot review is incomplete")
                counts["effective_unknown"] += 1
                continue
            front = dates.get("front_matter_evidence") or {}
            if front.get("source_sha256") != digest or front.get("page") != 1:
                raise RuntimeError(f"Constitution label lacks pinned first-page evidence: {rel}")
            if not dates.get("revision_label") or not front.get("founding_year"):
                raise RuntimeError(f"Constitution version label missing: {rel}")
            if front.get("amendments_through_year"):
                if str(dates.get("amendments_through")) != front["amendments_through_year"]:
                    raise RuntimeError(f"Amendment-year label mismatch: {rel}")
            else:
                if not rel.endswith("/Denmark.pdf") or dates.get("amendments_through"):
                    raise RuntimeError(f"Unexpected absent amendment label: {rel}")
                dates["amendments_unknown_reason"] = (
                    "The Constitute PDF first page says Constitution of 1953 but gives "
                    "no amendments-through year; amendment coverage is not inferred."
                )
                counts["amendment_scope_unknown"] += 1
            if dates.get("effective_date"):
                raise RuntimeError(f"Unexpected unverified effective date: {rel}")
            dates["effective_unknown_reason"] = (
                "The first-page constitution and amendment-year labels identify this "
                "PDF snapshot but do not establish a single exact effective date "
                "for its full text."
            )
            counts["effective_unknown"] += 1
            dates["checked"] = True
            dates["evidence"] = (
                "Original PDF p.1 first-page version label, pinned in "
                "front_matter_evidence; this is snapshot coverage only. Later "
                "amendments and current-law status are not asserted."
            )
    if seen_unresolved != UNRESOLVED_GAZETTE or counts != {
        "judgments": 46, "gazette_dates": 33, "gazette_unknown": 13,
        "constitutions": 20, "effective_unknown": 20,
        "amendment_scope_unknown": 1,
    }:
        raise RuntimeError(f"Unexpected chronology coverage: {counts}")
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"), counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload, summary = generate()
    if args.check:
        if REVIEW.read_bytes() != payload:
            raise SystemExit("Chronology review differs from source-supported scope")
    else:
        REVIEW.write_bytes(payload)
    print(json.dumps({**summary, "checked": args.check}))
