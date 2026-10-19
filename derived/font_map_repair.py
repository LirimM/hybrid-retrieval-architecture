"""Repair two verified Constitute Lato ToUnicode ligatures in memory.

The source PDF is never written. Its rendered glyphs are already correct;
only the font's text mapping is corrected for deterministic extraction.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

HERE = Path(__file__).resolve().parent
RULE_PATH = HERE / "font_map_repair.json"
RULE_BYTES = RULE_PATH.read_bytes()
RULES = json.loads(RULE_BYTES)["rules"]
NULL_MAP = re.compile(rb"(?m)^<([0-9A-Fa-f]{4})>\s+<0000>\s*$")


def repaired_pdf(path: Path) -> tuple[io.BytesIO, dict[str, int]]:
    """Return a PDF stream with only reviewed null CMap entries repaired."""
    writer = PdfWriter(clone_from=str(path))
    visited: set[int] = set()
    patched = {code: 0 for code in RULES}
    for page in writer.pages:
        for ref in page["/Resources"].get("/Font", {}).values():
            font = ref.get_object()
            cmap_ref = font.get("/ToUnicode")
            if cmap_ref is None:
                continue
            cmap = cmap_ref.get_object()
            if id(cmap) in visited:
                continue
            visited.add(id(cmap))
            raw = cmap.get_data()
            null_codes = {match.decode("ascii").upper() for match in NULL_MAP.findall(raw)}
            if not null_codes:
                continue
            base_font = str(font.get("/BaseFont", ""))
            if base_font not in {"/Lato-Regular", "/Lato-Bold"}:
                raise RuntimeError(f"Unreviewed null font mapping {base_font} in {path}")
            unknown = null_codes - RULES.keys()
            if unknown:
                raise RuntimeError(f"Unreviewed null CIDs {sorted(unknown)} in {path}")
            fixed = raw
            for code in sorted(null_codes):
                pattern = re.compile(rb"(?m)^<" + code.encode() + rb">\s+<0000>\s*$", re.I)
                fixed, count = pattern.subn(b"<" + code.encode() + b"> <" + RULES[code].encode() + b">", fixed)
                patched[code] += count
            replacement = DecodedStreamObject()
            replacement.set_data(fixed)
            font[NameObject("/ToUnicode")] = writer._add_object(replacement)
    if not any(patched.values()):
        raise RuntimeError(f"Expected reviewed Lato font mappings absent: {path}")
    result = io.BytesIO()
    writer.write(result)
    result.seek(0)
    return result, patched
