"""Reproduce the pre-repair null-glyph audit from archived Constitute PDFs."""
from __future__ import annotations

import json

import pdfplumber

from candidate_pipeline import HERE, LAYOUT, ROOT, records, sha


def main() -> None:
    findings = []
    for rec in records():
        if rec["kind"] != "constitution" or rec["origin"] == "adjusted_source":
            continue
        body = LAYOUT[rec["jurisdiction"]]
        nulls = replacements = 0
        pages_affected = []
        with pdfplumber.open(ROOT / rec["path"]) as pdf:
            for number in range(body[0], body[1] + 1):
                page = pdf.pages[number - 1]
                text = page.crop((180, 0, page.width, page.height)).extract_text() or ""
                page_nulls = text.count("\x00")
                nulls += page_nulls
                replacements += text.count("\ufffd")
                if page_nulls:
                    pages_affected.append(number)
        findings.append({"path": rec["path"], "source_sha256": rec["sha256"],
                         "body_pages": body, "null_glyphs": nulls,
                         "other_replacement_glyphs": replacements,
                         "pages_with_null_glyphs": pages_affected})
        print(f'{rec["path"]}: {nulls} null glyphs', flush=True)
    report = {"method": "pdfplumber 0.11.9, original PDF, checked body range, x >= 180 PDF points",
              "sources": findings, "total_null_glyphs": sum(f["null_glyphs"] for f in findings),
              "total_other_replacement_glyphs": sum(f["other_replacement_glyphs"] for f in findings)}
    target = HERE / "review" / "font_map_baseline.json"
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f'Wrote {target} (SHA-256 {sha(target.read_bytes())})')


if __name__ == "__main__":
    main()
