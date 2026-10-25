"""Replace the retired Italy XML candidate with the user's complete court PDF."""
from __future__ import annotations

import json
from pathlib import Path

from review_workflow import HERE

REVIEW = HERE / "review" / "candidates.json"
INVENTORY = HERE / "audit" / "inventory.json"
OLD_XML = "derived/adjusted_sources/Italy_2020_constitute.xml"
ITALY = "resources/constitutions/Italy.pdf"
URL = "https://www.cortecostituzionale.it/documenti/download/pdf/Costituzione_italiana_english_version_ott2023.pdf"


def main() -> None:
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    old = [r for r in data["records"] if r["path"] == OLD_XML]
    if len(old) != 1 or old[0]["source_sha256"] != "392cd14c1e3bf8e329197bb8a3b2bb9834f9692e6849f76e022654c46e32b52e":
        raise RuntimeError("Expected the retired Italy XML review record")
    inventory = {r["path"]: r for r in json.loads(INVENTORY.read_text(encoding="utf-8"))["records"]}
    source = inventory[ITALY]
    if source["sha256"] != "ccff9bad266beeee658e2197143aa97cf79d4e931bccfc798f71f9a89a4b601b" or source["pages"] != 51:
        raise RuntimeError("Italy court PDF differs from the user-supplied 51-page file")
    rows = [r for r in data["records"] if r["path"] == ITALY]
    if len(rows) != 1 or rows[0]["source_sha256"] != "c880e10030a0085093381a3634d9630b46f4fb71e0c1970281a79205cf659268":
        raise RuntimeError("Expected the formerly defective Italy PDF record")
    row = rows[0]
    data["records"].remove(old[0])
    row.update(source_sha256=source["sha256"], canonical_text_path=None,
               canonical_text_sha256=None, replaces=None,
               screening={"first_pages_date_mention_unverified": None,
                          "article_numbers_mentioned_unverified": source["article_numbers_mentioned"],
                          "empty_pages": source["empty_pages"], "pdf_generated_as_printed": None,
                          "subsequently_amended_label": False,
                          "development_pilot": False})
    review = row["review"]
    review.update(decision="include",
                  reason="Complete English Italian Constitution PDF supplied by the thesis author from the Italian Constitutional Court; supersedes the malformed nine-page Constitute PDF and the provisional XML candidate.",
                  decision_evidence=f"Thesis author supplied {URL} on 2026-10-25; local 51-page PDF SHA-256 {source['sha256']}.",
                  identifiers_checked=True)
    review["source"] = {
        "url": URL, "checked": True, "matched_identifiers": True,
        "record_url": None, "provenance_method": "author_named_direct_pdf_and_document_match",
        "acquisition_attestation": "Thesis author, 2026-10-25: supplied this replacement English PDF and its Italian Constitutional Court download URL.",
        "note": "The local 51-page PDF cover identifies the Constitutional Court and Constitution of the Italian Republic; its text includes Articles 1-139 and a 2023 amendment note. The direct URL resolves to a 51-page PDF with the same title. A remote/local byte match has not been asserted.",
    }
    review["dates"] = {
        "decision_date": None, "publication_date": None, "publication_unknown_reason": "",
        "effective_date": None,
        "effective_unknown_reason": "This consolidated English PDF does not state one effective date for all provisions.",
        "amendments_through": "At least Constitutional Law No. 1 of 26 September 2023, noted at Article 33 on PDF page 13; later amendment coverage not asserted.",
        "revision_label": "Italian Constitutional Court English PDF, October 2023 filename",
        "checked": True,
        "evidence": "Official-court PDF filename ends ott2023; PDF page 13 footnote cites Constitutional Law No. 1 of 26 September 2023 and Official Gazette of 7 October 2023. This records the visible snapshot, not current-law completeness.",
    }
    review["translation"] = {
        "status": "unofficial", "checked": True,
        "evidence": "Thesis-author 2026-10-25 policy: use every indexed English text as an unofficial working translation; this is not a claim about the court publisher's legal designation.",
    }
    review["text_quality"] = {"checked": False, "sample_pages": [],
                              "attribution_checked": False,
                              "note": "New 51-page court PDF replaces the previously defective nine-page Constitute PDF; extraction review follows the candidate rebuild."}
    review["legal_content"] = {"checked": False, "articles": [], "rights": [], "issues": [],
                               "findings": [], "remedies": [], "case_citations": [],
                               "distinct_contribution": "", "note": ""}
    if len(data["records"]) != 67:
        raise RuntimeError("Expected 67 current source records")
    REVIEW.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"retired_xml": OLD_XML, "included_pdf": ITALY,
                      "source_sha256": source["sha256"], "records": len(data["records"])}, indent=2))


if __name__ == "__main__":
    main()
