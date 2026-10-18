"""Inventory source PDFs without changing them or inferring legal conclusions."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "audit"
CASE = re.compile(r"\bKI\s*0*(\d{1,3})\s*[/\-]\s*(\d{2})\b", re.I)
ARTICLE = re.compile(r"\bArticle\s+(\d{1,3}[A-Za-z]?)\b", re.I)
DATE = re.compile(r"\b(?:on\s+)?(\d{1,2}\s+[A-Za-z]+\s+20\d{2})\b")


def normalized_case(value: tuple[str, str]) -> str:
    return f"KI{int(value[0]):02d}/{value[1]}"


def audit(path: Path) -> dict:
    rel = path.relative_to(ROOT).as_posix()
    raw = path.read_bytes()
    reader = PdfReader(str(path))
    pages = [(p.extract_text() or "").replace("\r\n", "\n") for p in reader.pages]
    head = "\n".join(pages[:2])
    full = "\n".join(pages)
    kind = "judgment" if "constitutional_court_decisions" in rel else "constitution"
    matches = sorted({normalized_case(m) for m in CASE.findall(head)})
    mentions = sorted({normalized_case(m) for m in CASE.findall(full)})
    date = DATE.search(head[:1800])
    amendment = re.search(r"Amendments through\s+(\d{4})", head, re.I)
    generated = re.search(r"PDF generated:\s*([^\n]+)", head)
    return {
        "path": rel, "kind": kind, "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw), "pages": len(pages),
        "empty_pages": [i + 1 for i, p in enumerate(pages) if len(p.strip()) < 30],
        "extracted_characters": len(full), "replacement_characters": full.count("\ufffd"),
        "first_page_date_as_printed": date.group(1) if date and kind == "judgment" else None,
        "decision_date_verified": False,
        "publication_date": None, "effective_date": None,
        "case_ids_on_first_two_pages": matches if kind == "judgment" else [],
        "case_ids_mentioned": mentions if kind == "judgment" else [],
        "article_numbers_mentioned": sorted(set(ARTICLE.findall(full)), key=lambda s: (int(re.match(r"\d+", s).group()), s)),
        "constitution_amendments_through_as_printed": amendment.group(1) if amendment else None,
        "pdf_generated_as_printed": generated.group(1).strip() if generated else None,
        "subsequently_amended_label": bool(re.search(r"Subsequently amended", head, re.I)),
        "unofficial_translation_label": bool(re.search(r"translation is unofficial", head, re.I)),
    }


def main() -> None:
    OUT.mkdir(exist_ok=True)
    paths = sorted((ROOT / "resources").rglob("*.pdf"))
    records = [audit(p) for p in paths]
    by_hash = {}
    for record in records:
        by_hash.setdefault(record["sha256"], []).append(record["path"])
    duplicate_groups = [v for v in by_hash.values() if len(v) > 1]
    (OUT / "inventory.json").write_text(json.dumps({"records": records,
        "duplicate_hash_groups": duplicate_groups}, indent=2, ensure_ascii=False), encoding="utf-8")
    columns = ["path", "kind", "sha256", "bytes", "pages", "empty_pages",
               "extracted_characters", "replacement_characters", "first_page_date_as_printed",
               "case_ids_on_first_two_pages", "constitution_amendments_through_as_printed",
               "pdf_generated_as_printed", "subsequently_amended_label", "unofficial_translation_label"]
    with (OUT / "inventory.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for rec in records:
            writer.writerow({k: json.dumps(rec[k], ensure_ascii=False) if isinstance(rec[k], list) else rec[k]
                             for k in columns})
    summary = {"pdfs": len(records), "judgments": sum(r["kind"] == "judgment" for r in records),
               "constitutions": sum(r["kind"] == "constitution" for r in records),
               "duplicate_hash_groups": duplicate_groups,
               "empty_page_files": [{"path": r["path"], "pages": r["empty_pages"]}
                                    for r in records if r["empty_pages"]],
               "short_constitutions": [{"path": r["path"], "pages": r["pages"]}
                                       for r in records if r["kind"] == "constitution" and r["pages"] < 15]}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
