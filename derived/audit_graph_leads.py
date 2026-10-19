"""Source-linked judgment section and in-corpus case-mention leads.

Neither a heading match nor a case-number mention is a reviewed attribution or
semantic/citation edge. This audit only narrows the original-page review work.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import io
import json
import re
import sqlite3

from candidate_pipeline import ART, ROOT, sha

OUT = ROOT / "derived" / "review"
CASE = re.compile(r"(?<![A-Z0-9])KI\s*0*(\d{1,3})\s*[/_-]\s*(\d{2})(?!\d)", re.I)
HEADINGS = (
    ("applicant_allegations", re.compile(r"(?im)^[ \t]*Applicants?['’\ufffd]?s? allegations[ \t]*$")),
    ("relevant_law", re.compile(r"(?im)^[ \t]*Relevant constitutional(?: and legal)? provisions[ \t]*$")),
    ("admissibility", re.compile(r"(?im)^[ \t]*(?:Assessment of (?:the )?admissibility of (?:the )?Referral|Admissibility of (?:the )?Referral)[ \t]*$")),
    ("merits", re.compile(r"(?im)^[ \t]*(?:Merits(?: of (?:the )?Referral)?|Assessment of (?:the )?merits)[ \t]*$")),
    ("operative_reasons", re.compile(r"(?im)^[ \t]*FOR THESE REASONS[ \t]*$")),
    ("operative_decides", re.compile(r"(?im)^[ \t]*DECIDES[ \t]*$")),
)
SECTION_COLUMNS = ("path", "source_sha256", "page", "start", "zone_hint", "heading")
MENTION_COLUMNS = ("path", "source_sha256", "page", "start", "matched_text",
                   "target_case_id", "target_path", "zone_hint", "support_chunk_id", "context")


def normalized_case(number: str, year: str) -> str:
    return f"KI{int(number):02d}/{year}"


def page_at(offset: int, starts: list[int]) -> int:
    return bisect.bisect_right(starts, offset)


def csv_bytes(columns: tuple[str, ...], rows: list[dict]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def generate() -> tuple[bytes, bytes, bytes]:
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = {}
    for rec in manifest:
        if rec["kind"] == "judgment":
            for case_id in rec["case_ids"]:
                match = CASE.fullmatch(case_id)
                if not match:
                    raise RuntimeError(f"Unexpected selected case ID: {case_id}")
                key = normalized_case(*match.groups())
                if key in cases and cases[key]["id"] != rec["id"]:
                    raise RuntimeError(f"Case ID maps to two source documents: {key}")
                cases[key] = rec
    sections, mentions = [], []
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for rec in manifest:
            if rec["kind"] != "judgment":
                continue
            if sha((ROOT / rec["path"]).read_bytes()) != rec["sha256"]:
                raise RuntimeError(f"Original source hash differs: {rec['path']}")
            text_path = ROOT / rec["canonical_text_path"]
            if sha(text_path.read_bytes()) != rec["canonical_text_sha256"]:
                raise RuntimeError(f"Adjusted text hash differs: {rec['path']}")
            content = text_path.read_text(encoding="utf-8")
            starts = [0] + [match.end() for match in re.finditer("\f", content)]
            chunks = db.execute("SELECT id,start,end,text FROM chunks WHERE doc_id=? ORDER BY start",
                                (rec["id"],)).fetchall()
            for chunk_id, start, end, chunk_text in chunks:
                if content[start:end] != chunk_text:
                    raise RuntimeError(f"Chunk offset differs: {chunk_id}")
            markers = []
            for zone, pattern in HEADINGS:
                for match in pattern.finditer(content):
                    markers.append((match.start(), zone, match.group().strip()))
            markers.sort()
            marker_positions = [row[0] for row in markers]
            for offset, zone, heading in markers:
                sections.append({"path": rec["path"], "source_sha256": rec["sha256"],
                                 "page": page_at(offset, starts), "start": offset,
                                 "zone_hint": zone, "heading": heading})
            own = {normalized_case(*CASE.fullmatch(case_id).groups()) for case_id in rec["case_ids"]}
            for match in CASE.finditer(content):
                case_id = normalized_case(*match.groups())
                if case_id in own or case_id not in cases:
                    continue
                offset = match.start()
                page = page_at(offset, starts)
                left, right = starts[page - 1], starts[page] - 1 if page < len(starts) else len(content)
                context = " ".join(content[max(left, offset - 100):min(right, match.end() + 120)].split())
                marker_index = bisect.bisect_right(marker_positions, offset) - 1
                zone = markers[marker_index][1] if marker_index >= 0 else "unclassified"
                support = [chunk_id for chunk_id, start, end, _ in chunks if start <= offset and match.end() <= end]
                if len(support) > 1:
                    raise RuntimeError(f"Ambiguous chunk support: {rec['path']} offset {offset}")
                mentions.append({"path": rec["path"], "source_sha256": rec["sha256"],
                                 "page": page, "start": offset, "matched_text": match.group(),
                                 "target_case_id": case_id, "target_path": cases[case_id]["path"],
                                 "zone_hint": zone, "support_chunk_id": support[0] if support else "",
                                 "context": context})
    finally:
        db.close()
    report = {"method": "candidate-graph-leads-v1",
              "warning": "Section headings and case mentions are unreviewed leads, not Court attribution or graph edges.",
              "corpus_hash": info["corpus_hash"], "collection": info["collection"],
              "source_manifest_sha256": sha(manifest_path.read_bytes()),
              "judgments": sum(rec["kind"] == "judgment" for rec in manifest),
              "in_corpus_case_ids": len(cases), "section_leads": len(sections),
              "in_corpus_case_mentions": len(mentions),
              "distinct_source_target_pairs": len({(row["path"], row["target_path"]) for row in mentions}),
              "section_counts": {zone: sum(row["zone_hint"] == zone for row in sections)
                                 for zone, _ in HEADINGS},
              "mentions_without_chunk": sum(not row["support_chunk_id"] for row in mentions)}
    return ((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
            csv_bytes(SECTION_COLUMNS, sections), csv_bytes(MENTION_COLUMNS, mentions))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Compare saved reports with current indexed sources")
    args = parser.parse_args()
    payloads = generate()
    paths = (OUT / "graph_leads_summary.json", OUT / "section_leads.csv", OUT / "case_mention_leads.csv")
    if args.check:
        for path, payload in zip(paths, payloads):
            if path.read_bytes() != payload:
                raise RuntimeError(f"Graph lead report differs; regenerate: {path}")
        print("Candidate graph leads match current source and index hashes")
    else:
        for path, payload in zip(paths, payloads):
            path.write_bytes(payload)
        print(payloads[0].decode("utf-8"))


if __name__ == "__main__":
    main()
