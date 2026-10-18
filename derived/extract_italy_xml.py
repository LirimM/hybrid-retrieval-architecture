"""Create an English reading copy from Constitute's complete structured XML."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "adjusted_sources" / "Italy_2020_constitute.xml"
TARGET = HERE / "adjusted_sources" / "Italy_2020.en.txt"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def main() -> None:
    root = ET.parse(SOURCE).getroot()
    lines = []
    article_ids = []
    for section in root.iter("section"):
        english = [c.text.strip() for c in section.findall("content")
                   if c.get(XML_LANG) == "en" and c.text and c.text.strip()]
        if not english:
            continue
        text = " ".join(english)
        if section.get("type") == "title":
            m = re.fullmatch(r"Art\s+(\d+[A-Za-z]?)", text, re.I)
            if m:
                article_ids.append(m.group(1))
            lines.append("\n" + text)
        else:
            lines.append(text)
    if len(article_ids) < 130 or "1" not in article_ids or "139" not in article_ids:
        raise RuntimeError("Italy XML article coverage is incomplete")
    TARGET.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    metadata = {"source_url": "https://www.constituteproject.org/constitution/Italy_2020.xml?lang=en",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "output_sha256": hashlib.sha256(TARGET.read_bytes()).hexdigest(),
        "revision_label": "Italy 1947 (rev. 2020)", "subsequently_amended": True,
        "article_count": len(article_ids), "first_article": article_ids[0], "last_article": article_ids[-1],
        "status": "replacement_candidate_not_frozen"}
    (HERE / "adjusted_sources" / "Italy_2020.provenance.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
