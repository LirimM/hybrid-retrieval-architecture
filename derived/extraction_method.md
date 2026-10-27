# Candidate text extraction and font-map repair

This is the reproducible method for the 66-document candidate index. It is a
technical extraction method, not a review of legal accuracy or source version.
The original files in `resources/` are read only.

## Pinned inputs and tools

- `requirements.txt` pins `pypdf==6.10.0` and `pdfplumber==0.11.9`.
- `candidate_layout.json` gives one-based, inclusive constitution body pages.
- `font_map_repair.json` records two glyph-code repairs and source-page evidence.
- `review/font_map_baseline.json` records null-glyph counts on the original PDFs.
- Source and canonical-text SHA-256 hashes are in the candidate source manifest.

## Deterministic steps

1. Check the archived source SHA-256 against the audited inventory. Exclude the
   byte-identical KI185/23 copy. The author replaced the defective nine-page
   Italy PDF with a complete 51-page official-court PDF; its current hash is
   pinned in the inventory. The former XML candidate is retired.
2. Read judgment pages with `pypdf`. Read the Italian Constitutional Court
   PDF directly with `pypdf` on body pages 4–51, including the promulgation and
   article text; strip only trailing line whitespace in its derived text.
   Match its `Art. N` headings only when they occupy a standalone line so
   amendment footnotes do not create false article units. For each of the 19 Constitute PDFs, clone
   the PDF **in memory** and repair only Lato font `/ToUnicode` entries
   `CID 00D8: U+0000 -> "fi"` and `CID 00D9: U+0000 -> "fl"`. An unknown null
   mapping fails the build. The source PDF bytes are never saved or changed.
3. Extract each Constitute constitution's main column with `pdfplumber` at `x >= 180 PDF
   points`, limited to its recorded body pages. Drop the generated page stamp
   and footer. Preserve original one-based PDF page references. Normalize CRLF
   line endings. Any remaining NUL fails; any other unreadable character is
   marked `U+FFFD` and counted, never inferred from context.
   Apply the six page-specific stray-fragment removals and 80 Austria footer
   removals confirmed in the author's [25 October PDF/TXT audit](review/text_fidelity_review_2026-10-25.md).
   Each rule fails if its expected source-page pattern changes. These edits affect
   only derived constitution text; judgment text and original PDFs are unchanged.
4. Identify numbered judgment paragraphs, constitution articles or sections,
   and separate PART/CHAPTER/TITLE/BOOK headings with the explicit regular
   expressions in `candidate_pipeline.py`. Candidate judgment labels are
   deliberately `numbered_*`: the same pattern appears in quoted provisions,
   so it does not establish Court attribution. Retain
   document, page, structural label, and exact character offsets. Group units
   within a page up to a 512 regex-token target; split oversize units at 600
   regex tokens. These counts are **not model-token counts**.
5. Save the canonical UTF-8 texts under `adjusted_sources/candidate_text/`.
   Build SQLite offsets, Chroma embeddings, and exact vectors from those same
   texts under ignored `artifacts/candidate/`. The API builds its in-memory
   BM25 index from the SQLite chunk text when it starts.

The two CID identities were checked against rendered Albania PDF pages 7 and
8: the source visibly reads “influence” and “flag” where extraction previously
returned `in\u0000uence` and `\u0000ag`. Every affected PDF uses the same Lato
font mappings; the pipeline checks each font map before applying the rules.
This repairs encoding metadata, not words inferred by a language model or OCR.

## Reproduction and limits

With the pinned environment and Ollama embedding model digest recorded in the
build manifest, stop the candidate services, then run:

```powershell
derived/.venv/Scripts/python.exe derived/audit_font_maps.py
derived/.venv/Scripts/python.exe derived/candidate_pipeline.py build
derived/.venv/Scripts/python.exe derived/verify_candidate.py
```

After an interrupted embedding run, `candidate_pipeline.py build --resume`
verifies every saved source, adjusted-text hash, chunk offset, and extraction
version before adding only missing vectors. Local transport timeouts get at most
two retries. A fresh build still runs all extraction steps from the originals.

The audit reports original nulls by file and page. The verifier checks original
and adjusted hashes, repair-rule hash, zero remaining replacement glyphs in
Constitute PDFs, all chunk offsets, Chroma count, exact vectors, and sampled
approximate-neighbor integrity. It does not certify legal meaning, judgment
attribution, translation, or retrieval accuracy on gold questions. Those need
separate source-page and legal-content review before graph or gold admission;
they are not prerequisites for the frozen source corpus.
The author PDF/TXT audit documents remaining judgment spacing and transferred
page-number artifacts. They are retained in the source-linked adjusted text so
existing evidence offsets and graph anchors remain valid; they are not evidence
of missing non-whitespace legal content. Evaluate any retrieval-only normalization
on development questions before changing the final corpus representation.
The judgment numbering triage is generated with `audit_candidate_spans.py` and
verified with `audit_candidate_spans.py --check`; it reports possible quoted
blocks by page without asserting legal attribution.
