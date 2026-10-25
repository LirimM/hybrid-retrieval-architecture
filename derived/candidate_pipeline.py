"""Build a separate, explicitly provisional index over every usable local source.

The original PDFs are read only. Adjusted canonical text lives under
derived/adjusted_sources/candidate_text; generated DB files live under
derived/artifacts/candidate. Final selection and legal findings are separate.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import socket
import time
import urllib.error
from pathlib import Path

import numpy as np
import pdfplumber
from pypdf import PdfReader

from font_map_repair import RULE_BYTES, repaired_pdf
from pipeline import HERE, ROOT, TOKEN, embed, model_digest, sha
from review_workflow import sources

ART = HERE / "artifacts" / "candidate"
CANON = HERE / "adjusted_sources" / "candidate_text"
EXTRACTION = "candidate-body-ranges-lato-cmap-headings-v5"
TEXT_CLEANUP_POLICY = "reviewed-constitution-fragments-austria-footers-italy-trailing-space-v2"
LABEL_POLICY = "numbered-lines-are-unverified-structural-leads-v1"
SKIP = {"resources/constitutional_court_decisions/KI185-23.pdf"}
LAYOUT = json.loads((HERE / "candidate_layout.json").read_text(encoding="utf-8"))["body_pages"]
HEADING = re.compile(r"(?im)^\s*(Article|Art|Section)\s+(\d+[A-Za-z]*|[IVXLC]+)\b")
ITALY_HEADING = re.compile(r"(?im)^[ \t]*(Art)\.[ \t]+(\d+[A-Za-z]*)[ \t]*$")
STRUCTURAL_HEADING = re.compile(r"(?m)^[ \t]*(PART|CHAPTER|TITLE|BOOK)\s+[A-Z0-9][A-Za-z0-9.-]*\b")
JUDGMENT_PARA = re.compile(r"(?m)^\s*(\d{1,3})\.\s+(?=\S)")
DENMARK_SECTION = JUDGMENT_PARA


def records() -> list[dict]:
    inventory = sources()
    selected = [path for path in sorted(inventory) if path not in SKIP]
    if len(selected) != 66 or sum(inventory[p]["kind"] == "judgment" for p in selected) != 46:
        raise RuntimeError("Candidate source coverage differs from audited 46 judgments and 20 constitutions")
    result = []
    for rel in selected:
        source = inventory[rel]
        raw = (ROOT / rel).read_bytes()
        if sha(raw) != source["sha256"]:
            raise RuntimeError(f"Source hash differs from audit: {rel}")
        kind = source["kind"]
        name = Path(rel).stem
        doc_id = ("case_" if kind == "judgment" else "constitution_") + name.lower().replace("-", "_")
        case_ids = []
        if kind == "judgment":
            cover_id = re.fullmatch(r"KI(\d+)-(\d{2})", Path(rel).stem, re.I)
            if cover_id is None:
                raise RuntimeError(f"Judgment filename lacks a primary case ID: {rel}")
            case_ids = [f"KI{int(cover_id.group(1)):02d}/{cover_id.group(2)}"]
            if rel.endswith("KI184-23.pdf"):
                case_ids.append("KI185/23")
        result.append({"id": doc_id, "path": rel, "sha256": source["sha256"],
                       "kind": kind, "origin": source["origin"],
                       "case_ids": case_ids,
                       "jurisdiction": "Kosovo" if kind == "judgment" else name,
                       "version": source["sha256"][:12],
                       "selection_status": "user_requested_all_usable_candidate_sources",
                       "source_url": source["screening"].get("source_url") if source["origin"] == "adjusted_source" else None,
                       "rights_reviewed": False})
    if len({r["id"] for r in result}) != len(result):
        raise RuntimeError("Document IDs collide")
    return result


def cleaned(text: str) -> str:
    # A missing glyph has no safe inferred replacement; mark it explicitly.
    return text.replace("\r\n", "\n").replace("\x00", "\ufffd")


def clean_constitution_page(text: str, jurisdiction: str, page: int) -> str:
    """Apply only page-specific defects in the author's 2026-10-25 PDF/TXT audit."""
    replacements = {
        ("Albania", 17): ("\nre\n", "\n"),
        ("Belgium", 15): ("\nre Article 50", "\nArticle 50"),
        ("France", 11): ("\nre ARTICLE 23", "\nARTICLE 23"),
        ("Kosovo", 29): ("\nre people", "\npeople"),
    }
    rule = replacements.get((jurisdiction, page))
    if rule:
        before, after = rule
        if text.count(before) != 1:
            raise RuntimeError(f"Reviewed stray-fragment rule no longer matches {jurisdiction} p.{page}")
        text = text.replace(before, after, 1)
    if (jurisdiction, page) in {("Bulgaria", 17), ("Kosovo", 21)}:
        if not text.endswith("\nre"):
            raise RuntimeError(f"Reviewed end-fragment rule no longer matches {jurisdiction} p.{page}")
        text = text[:-3]
    if jurisdiction == "Austria":
        footer = f") Page {page}"
        if text.count(footer) != 1 or not text.rstrip().endswith(footer):
            raise RuntimeError(f"Reviewed footer rule no longer matches Austria p.{page}")
        text = text.rstrip()[:-len(footer)].rstrip()
    return text


def extract_pages(rec: dict) -> list[str]:
    path = ROOT / rec["path"]
    if rec["kind"] == "judgment":
        pages = [cleaned(page.extract_text() or "") for page in PdfReader(str(path)).pages]
        cover = re.sub(r"\W", "", pages[0]).upper()
        if any(re.sub(r"\W", "", case_id).upper() not in cover for case_id in rec["case_ids"]):
            raise RuntimeError(f"Selected case ID absent from judgment cover: {rec['path']}")
        rec["indexed_pages"] = [1, len(pages)]
        rec["page_kind"] = "pdf_page"
        return pages
    body = LAYOUT.get(rec["jurisdiction"])
    if not body:
        raise RuntimeError(f"No checked body-page layout: {rec['path']}")
    if rec["jurisdiction"] == "Italy":
        all_pages = ["\n".join(line.rstrip() for line in cleaned(page.extract_text() or "").split("\n")).strip()
                     for page in PdfReader(str(path)).pages]
        if len(all_pages) != 51 or not all("Art." in all_pages[i] for i in (4, 20, 40)):
            raise RuntimeError("Italy court PDF layout differs from reviewed 51-page version")
        pages = [page if body[0] <= i <= body[1] else "" for i, page in enumerate(all_pages, 1)]
        rec["indexed_pages"] = body
        rec["page_kind"] = "pdf_page"
        rec["extraction_method"] = "pypdf_official_court_pdf_v1"
        return pages
    pages = []
    repaired, rec["font_map_patches"] = repaired_pdf(path)
    rec["font_map_rules_sha256"] = sha(RULE_BYTES)
    with pdfplumber.open(repaired) as pdf:
        if not 1 <= body[0] <= body[1] <= len(pdf.pages):
            raise RuntimeError(f"Body-page range outside PDF: {rec['path']}")
        for number, page in enumerate(pdf.pages, 1):
            if body[0] <= number <= body[1]:
                page_text = page.crop((180, 0, page.width, page.height)).extract_text() or ""
                page_text = re.sub(r"(?m)^PDF generated:.*\n?", "", page_text)
                page_text = re.sub(r"(?m)^Page \d+\s*$", "", page_text)
                if "\x00" in page_text:
                    raise RuntimeError(f"Unrepaired null glyph: {rec['path']} page {number}")
                pages.append(clean_constitution_page(cleaned(page_text).strip(), rec["jurisdiction"], number))
            else:
                pages.append("")
    rec["indexed_pages"] = body
    rec["page_kind"] = "pdf_page"
    return pages


def page_units(text: str, kind: str, jurisdiction: str, current: tuple[str, int]) -> tuple[list[tuple[int, int, str, int]], tuple[str, int]]:
    label, sequence = current
    if kind == "judgment":
        # Numbered quoted provisions resemble court paragraphs; attribution needs review.
        matches = [(m.start(), "numbered_" + m.group(1)) for m in JUDGMENT_PARA.finditer(text)]
    elif jurisdiction == "Denmark":
        matches = [(m.start(), "section_" + m.group(1)) for m in DENMARK_SECTION.finditer(text)]
    else:
        heading_rule = ITALY_HEADING if jurisdiction == "Italy" else HEADING
        matches = [(m.start(), m.group(1).lower() + "_" + m.group(2).lower())
                   for m in heading_rule.finditer(text)]
    if kind == "constitution":
        matches.extend((m.start(), "heading_" + m.group(1).lower())
                       for m in STRUCTURAL_HEADING.finditer(text))
    starts = sorted({0, len(text), *(pos for pos, _ in matches)})
    by_start = dict(matches)
    units = []
    for begin, end in zip(starts, starts[1:]):
        if begin in by_start:
            label = by_start[begin]
            sequence += 1
        if text[begin:end].strip():
            units.append((begin, end, label, sequence))
    return units, (label, sequence)


def chunks_from_units(units: list[dict]) -> list[dict]:
    chunks: list[dict] = []
    current: list[dict] = []
    token_count = 0

    def flush() -> None:
        nonlocal current, token_count
        if current:
            first, last = current[0], current[-1]
            chunks.append({"doc_id": first["doc_id"], "page": first["page"],
                           "start": first["start"], "end": last["end"], "label": first["label"],
                           "unit_ids": [u["id"] for u in current]})
        current, token_count = [], 0

    for unit in units:
        offsets = [m.start() for m in TOKEN.finditer(unit["text"])]
        if len(offsets) > 768:
            flush()
            for index in range(0, len(offsets), 600):
                begin = offsets[index]
                end = offsets[index + 600] if index + 600 < len(offsets) else len(unit["text"])
                piece = dict(unit, start=unit["start"] + begin, end=unit["start"] + end,
                             text=unit["text"][begin:end])
                current = [piece]
                flush()
            continue
        if current and (token_count + len(offsets) > 512 or unit["page"] != current[0]["page"] or
                        unit["doc_id"] != current[0]["doc_id"] or
                        (unit["kind"] == "constitution" and unit["sequence"] != current[0]["sequence"])):
            flush()
        current.append(unit)
        token_count += len(offsets)
    flush()
    for chunk in chunks:
        chunk["id"] = sha(f'{chunk["doc_id"]}:{chunk["start"]}:{chunk["end"]}:{EXTRACTION}'.encode())[:24]
    return chunks


def prepare() -> tuple[list[dict], list[dict]]:
    ART.mkdir(parents=True, exist_ok=True)
    CANON.mkdir(parents=True, exist_ok=True)
    selected = records()
    all_units = []
    for index, rec in enumerate(selected, 1):
        pages = extract_pages(rec)
        rec["pages"] = len(pages)
        rec["empty_pages"] = [i + 1 for i, page in enumerate(pages)
                              if rec["indexed_pages"][0] <= i + 1 <= rec["indexed_pages"][1]
                              and len(page.strip()) < 30]
        rec["replacement_glyphs"] = sum(page.count("\ufffd") for page in pages)
        rec["extracted_chars"] = sum(map(len, pages))
        canonical = "\f".join(pages)
        target = CANON / f'{rec["id"]}.txt'
        target.write_text(canonical, encoding="utf-8")
        rec["canonical_text_path"] = target.relative_to(ROOT).as_posix()
        rec["canonical_text_sha256"] = sha(target.read_bytes())
        base = 0
        carry = ("unclassified", 0)
        for number, page in enumerate(pages, 1):
            if not rec["indexed_pages"][0] <= number <= rec["indexed_pages"][1]:
                base += len(page) + 1
                continue
            parts, carry = page_units(page, rec["kind"], rec["jurisdiction"], carry)
            for begin, end, label, sequence in parts:
                fragment = page[begin:end]
                if len(fragment.strip()) < 25:
                    continue
                start, stop = base + begin, base + end
                all_units.append({"id": sha(f'{rec["id"]}:{start}:{stop}:{EXTRACTION}'.encode())[:24],
                                  "doc_id": rec["id"], "page": number, "start": start, "end": stop,
                                  "label": label, "sequence": sequence, "kind": rec["kind"], "text": fragment})
            base += len(page) + 1
        print(f"extracted {index}/{len(selected)} {rec['path']} ({rec['extracted_chars']} chars)", flush=True)
    chunks = chunks_from_units(all_units)
    by_id = {r["id"]: r for r in selected}
    canonical_cache = {r["id"]: (ROOT / r["canonical_text_path"]).read_text(encoding="utf-8") for r in selected}
    for chunk in chunks:
        chunk["text"] = canonical_cache[chunk["doc_id"]][chunk["start"]:chunk["end"]]
    for rec in selected:
        rec["units"] = sum(u["doc_id"] == rec["id"] for u in all_units)
        rec["chunks"] = sum(c["doc_id"] == rec["id"] for c in chunks)
        if rec["chunks"] == 0:
            raise RuntimeError(f"No searchable chunks extracted: {rec['path']}")
    (ART / "source_manifest.json").write_text(json.dumps(selected, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    db = sqlite3.connect(ART / "lookup.sqlite3")
    db.executescript("DROP TABLE IF EXISTS documents; DROP TABLE IF EXISTS units; DROP TABLE IF EXISTS chunks; DROP TABLE IF EXISTS chunk_units;"
                     "CREATE TABLE documents(id TEXT PRIMARY KEY,path TEXT,sha256 TEXT,kind TEXT,jurisdiction TEXT,version TEXT);"
                     "CREATE TABLE units(id TEXT PRIMARY KEY,doc_id TEXT,page INTEGER,start INTEGER,end INTEGER,label TEXT,text TEXT);"
                     "CREATE TABLE chunks(id TEXT PRIMARY KEY,doc_id TEXT,page INTEGER,start INTEGER,end INTEGER,label TEXT,text TEXT);"
                     "CREATE TABLE chunk_units(chunk_id TEXT,unit_id TEXT,PRIMARY KEY(chunk_id,unit_id));")
    db.executemany("INSERT INTO documents VALUES(?,?,?,?,?,?)", [tuple(r[k] for k in ("id", "path", "sha256", "kind", "jurisdiction", "version")) for r in selected])
    db.executemany("INSERT INTO units VALUES(?,?,?,?,?,?,?)", [tuple(u[k] for k in ("id", "doc_id", "page", "start", "end", "label", "text")) for u in all_units])
    db.executemany("INSERT INTO chunks VALUES(?,?,?,?,?,?,?)", [tuple(c[k] for k in ("id", "doc_id", "page", "start", "end", "label", "text")) for c in chunks])
    db.executemany("INSERT INTO chunk_units VALUES(?,?)", [(c["id"], u) for c in chunks for u in c["unit_ids"]])
    db.commit()
    db.close()
    return selected, chunks


def load_prepared() -> tuple[list[dict], list[dict]]:
    """Resume only when saved canonical text and chunk IDs match current inputs."""
    selected = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
    current = {rec["path"]: rec for rec in records()}
    if len(selected) != len(current) or {rec["path"] for rec in selected} != set(current):
        raise RuntimeError("Prepared candidate source set differs from current inventory")
    canonical = {}
    for rec in selected:
        if rec["sha256"] != current[rec["path"]]["sha256"]:
            raise RuntimeError(f"Prepared source hash differs: {rec['path']}")
        target = ROOT / rec["canonical_text_path"]
        if target.parent.resolve() != CANON.resolve() or sha(target.read_bytes()) != rec["canonical_text_sha256"]:
            raise RuntimeError(f"Prepared canonical text differs: {rec['path']}")
        if rec["kind"] == "constitution" and rec["jurisdiction"] != "Italy":
            if rec.get("font_map_rules_sha256") != sha(RULE_BYTES):
                raise RuntimeError(f"Prepared font-map rules differ: {rec['path']}")
        canonical[rec["id"]] = target.read_text(encoding="utf-8")
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        chunks = []
        for chunk_id, doc_id, page, start, end, label, content in db.execute(
                "SELECT id,doc_id,page,start,end,label,text FROM chunks ORDER BY rowid"):
            if doc_id not in canonical or canonical[doc_id][start:end] != content:
                raise RuntimeError(f"Prepared chunk offset differs: {chunk_id}")
            expected = sha(f"{doc_id}:{start}:{end}:{EXTRACTION}".encode())[:24]
            if chunk_id != expected:
                raise RuntimeError(f"Prepared extraction version differs: {chunk_id}")
            chunks.append({"id": chunk_id, "doc_id": doc_id, "page": page,
                           "start": start, "end": end, "label": label, "text": content})
    finally:
        db.close()
    if len(chunks) != sum(rec["chunks"] for rec in selected):
        raise RuntimeError("Prepared chunk count differs from manifest")
    return selected, chunks


def embed_with_retry(texts: list[str]) -> np.ndarray:
    for attempt in range(1, 4):
        try:
            return embed(texts)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionResetError) as error:
            if attempt == 3:
                raise
            print(f"Ollama transport retry {attempt}/2: {error}", flush=True)
            time.sleep(2 * attempt)
    raise AssertionError("Unreachable retry state")


def build(*, resume: bool = False) -> None:
    import chromadb

    for port in (8000, 8001):
        with socket.socket() as connection:
            connection.settimeout(0.3)
            if connection.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Stop Chroma and search API before building (port {port} is open)")
    digest = model_digest()
    prior_build = ART / "build.json"
    prior_info = json.loads(prior_build.read_text(encoding="utf-8")) if prior_build.exists() else None
    selected, chunks = load_prepared() if resume else prepare()
    corpus_hash = sha(json.dumps([(r["path"], r["sha256"], r["canonical_text_sha256"]) for r in selected], sort_keys=True).encode())
    name = "candidate_nomic_" + corpus_hash[:8] + "_" + sha(EXTRACTION.encode())[:4]
    client = chromadb.PersistentClient(path=str(ART / "chroma"))
    try:
        collection = client.get_collection(name)
        if collection.metadata.get("model_digest") != digest or collection.metadata.get("extraction") != EXTRACTION:
            raise RuntimeError("Candidate collection fingerprint mismatch")
    except chromadb.errors.NotFoundError:
        collection = client.create_collection(name=name,
            metadata={"corpus_hash": corpus_hash, "model_digest": digest, "extraction": EXTRACTION},
            configuration={"hnsw": {"space": "cosine", "max_neighbors": 16,
                                    "ef_construction": 200, "ef_search": 100}})
    existing = set(collection.get(include=[], limit=collection.count())["ids"]) if collection.count() else set()
    by_id = {r["id"]: r for r in selected}
    def metadata(chunk: dict) -> dict:
        return {"doc_id": chunk["doc_id"], "page": chunk["page"],
                "jurisdiction": by_id[chunk["doc_id"]]["jurisdiction"],
                "version": by_id[chunk["doc_id"]]["version"],
                "start": chunk["start"], "end": chunk["end"]}

    reused = 0
    if (prior_info and prior_info["collection"] != name and
            prior_info.get("model_digest") == digest and prior_info.get("extraction") == EXTRACTION):
        try:
            prior = client.get_collection(prior_info["collection"])
        except chromadb.errors.NotFoundError:
            prior = None
        if prior is not None and prior.metadata.get("model_digest") != digest:
            raise RuntimeError("Prior collection model fingerprint differs")
        prior_batches = range(0, len(chunks), 300) if prior is not None else ()
        for start in prior_batches:
            batch = [c for c in chunks[start:start + 300] if c["id"] not in existing]
            if not batch:
                continue
            old = prior.get(ids=[c["id"] for c in batch], include=["documents", "embeddings"])
            by_old = {chunk_id: (document, vector) for chunk_id, document, vector in
                      zip(old["ids"], old["documents"], old["embeddings"])}
            same = [c for c in batch if c["id"] in by_old and by_old[c["id"]][0] == c["text"]]
            if same:
                collection.add(ids=[c["id"] for c in same],
                    embeddings=[by_old[c["id"]][1].tolist() for c in same],
                    documents=[c["text"] for c in same],
                    metadatas=[metadata(c) for c in same])
                existing.update(c["id"] for c in same)
                reused += len(same)
        print(f"reused {reused} unchanged embeddings from {prior_info['collection']}", flush=True)
    remaining = [c for c in chunks if c["id"] not in existing]
    for index in range(0, len(remaining), 24):
        batch = remaining[index:index+24]
        vectors = embed_with_retry(["search_document: " + c["text"] for c in batch])
        collection.add(ids=[c["id"] for c in batch], embeddings=vectors.tolist(),
            documents=[c["text"] for c in batch],
            metadatas=[metadata(c) for c in batch])
        if index % 240 == 0 or index + 24 >= len(remaining):
            print(f"embedded {min(index+24,len(remaining))}/{len(remaining)}", flush=True)
    if collection.count() != len(chunks):
        raise RuntimeError(f"Chroma count {collection.count()} != chunk count {len(chunks)}")
    ids, vectors = [], []
    for index in range(0, len(chunks), 500):
        data = collection.get(ids=[c["id"] for c in chunks[index:index+500]], include=["embeddings"])
        ids.extend(data["ids"])
        vectors.extend(data["embeddings"])
    np.savez_compressed(ART / "exact_vectors.npz", ids=np.asarray(ids), vectors=np.asarray(vectors, dtype=np.float32))
    info = {"collection": name, "corpus_hash": corpus_hash, "model": "nomic-embed-text:latest",
            "model_digest": digest, "extraction": EXTRACTION, "documents": len(selected),
            "text_cleanup_policy": TEXT_CLEANUP_POLICY,
            "reused_embeddings": reused,
            "new_embeddings": len(remaining),
            "label_policy": LABEL_POLICY,
            "font_map_rules_sha256": sha(RULE_BYTES),
            "judgments": sum(r["kind"] == "judgment" for r in selected),
            "constitutions": sum(r["kind"] == "constitution" for r in selected),
            "chunks": len(chunks), "dimension": len(vectors[0]),
            "status": "all_usable_sources_candidate_not_finally_reviewed"}
    (ART / "build.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "build"])
    parser.add_argument("--resume", action="store_true", help="Verify and reuse prepared text after an interrupted build")
    args = parser.parse_args()
    if args.command == "prepare":
        selected, chunks = prepare()
        print(json.dumps({"documents": len(selected), "chunks": len(chunks)}))
    else:
        build(resume=args.resume)
