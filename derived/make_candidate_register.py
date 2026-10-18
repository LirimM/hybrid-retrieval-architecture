"""Create an explicit review queue from the immutable source audit."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
inventory = json.loads((HERE / "audit" / "inventory.json").read_text(encoding="utf-8"))["records"]
pilot = set(json.loads((HERE / "pilot.json").read_text(encoding="utf-8"))["documents"])
fields = ["path", "kind", "sha256", "case_ids", "first_pages_date_mention_unverified", "pages",
          "source_url", "decision_date_verified", "publication_date", "effective_date",
          "translation_status", "article_numbers_mentioned", "issue_review", "operative_review",
          "citation_review", "quality_review", "selection", "reason"]
with (HERE / "audit" / "candidate_register.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in inventory:
        path = r["path"]
        selection = "pending_manual_review"
        reason = "Needs source, legal-content, and version review"
        quality = "screened_extraction_only"
        if path.endswith("KI185-23.pdf"):
            selection = "exclude_duplicate"
            reason = "Byte-identical joined judgment to KI184-23.pdf; retain both identifiers on one case record"
        elif path.endswith("Italy.pdf"):
            selection = "exclude_defective_pdf"
            reason = "Nine-page malformed PDF; complete Constitute XML stored under derived/adjusted_sources"
            quality = "visually_defective"
        elif path in pilot:
            selection = "development_pilot"
            reason = "Pilot coverage only; final-corpus inclusion pending rubric review"
        if r["empty_pages"] and selection != "exclude_defective_pdf":
            quality = "blank_pages_visually_checked" if path.endswith(("KI04-24.pdf", "KI49-20.pdf")) else "blank_pages_review_needed"
        w.writerow({"path": path, "kind": r["kind"], "sha256": r["sha256"],
            "case_ids": ";".join(r["case_ids_on_first_two_pages"]),
            "first_pages_date_mention_unverified": r["first_page_date_as_printed"] or "",
            "pages": r["pages"], "source_url": "", "decision_date_verified": "false",
            "publication_date": "", "effective_date": "",
            "translation_status": "unofficial_label" if r["unofficial_translation_label"] else "verify",
            "article_numbers_mentioned": ";".join(r["article_numbers_mentioned"]),
            "issue_review": "pending", "operative_review": "pending", "citation_review": "pending",
            "quality_review": quality, "selection": selection, "reason": reason})
