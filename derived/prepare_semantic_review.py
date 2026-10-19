"""Create reproducible per-judgment review packets from candidate sources.

Section markers and excerpts are navigation aids, never accepted findings.
Packets are generated under ignored artifacts; original PDFs are read only.
"""
from __future__ import annotations

import argparse
import csv
import json

from candidate_pipeline import ART, HERE, ROOT, sha
import validate_candidate_semantics as manual_semantics

OUT = ART / "semantic_review_packets"
SECTIONS = HERE / "review" / "section_leads.csv"
LEADS = HERE / "review" / "case_mention_leads.csv"
SEED = HERE / "review" / "candidate_semantic_seed.json"
SNIPPET = 1200


def generate() -> dict[str, bytes]:
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    section_rows = list(csv.DictReader(SECTIONS.open(encoding="utf-8", newline="")))
    mention_rows = list(csv.DictReader(LEADS.open(encoding="utf-8", newline="")))
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    if (seed["corpus_hash"] != build["corpus_hash"] or
            seed["source_manifest_sha256"] != sha(manifest_path.read_bytes())):
        raise RuntimeError("Semantic seed and candidate manifest disagree")
    seed_ids = {row["case_id"] for row in seed["assessments"]}
    manual_rows, manual_digest = manual_semantics.load()
    manual_ids = {row["case_id"] for row in manual_rows}
    outputs = {}
    queue = []
    for rec in sorted(manifest, key=lambda row: row["id"]):
        if rec["kind"] != "judgment":
            continue
        raw_path = ROOT / rec["path"]
        canonical_path = ROOT / rec["canonical_text_path"]
        if sha(raw_path.read_bytes()) != rec["sha256"] or \
           sha(canonical_path.read_bytes()) != rec["canonical_text_sha256"]:
            raise RuntimeError(f"Source identity changed: {rec['id']}")
        content = canonical_path.read_text(encoding="utf-8")
        sections = []
        for row in section_rows:
            if row["path"] != rec["path"]:
                continue
            if row["source_sha256"] != rec["sha256"]:
                raise RuntimeError(f"Section lead source differs: {rec['id']}")
            start, page = int(row["start"]), int(row["page"])
            if not content[start:start + len(row["heading"]) + 80].lstrip().startswith(row["heading"]) or \
               content.count("\f", 0, start) + 1 != page:
                raise RuntimeError(f"Section lead offset differs: {rec['id']}")
            next_break = content.find("\f", start)
            page_end = len(content) if next_break < 0 else next_break
            excerpt_end = min(page_end, start + SNIPPET)
            sections.append({"zone_hint": row["zone_hint"], "heading": row["heading"],
                             "page": page, "start": start, "excerpt_end": excerpt_end,
                             "excerpt": content[start:excerpt_end].strip()})
        mentions = []
        for row in mention_rows:
            if row["path"] != rec["path"]:
                continue
            if row["source_sha256"] != rec["sha256"] or \
               content[int(row["start"]):int(row["start"]) + len(row["matched_text"])] != row["matched_text"]:
                raise RuntimeError(f"Case-mention lead differs: {rec['id']}")
            mentions.append({"page": int(row["page"]), "start": int(row["start"]),
                             "target_case_id": row["target_case_id"],
                             "context_unreviewed": row["context"]})
        packet = {"scope": "candidate_semantic_review_packet_v1",
                  "warning": "Navigation leads only; verify Court attribution and findings against original PDF pages.",
                  "corpus_hash": build["corpus_hash"], "collection": build["collection"],
                  "source_manifest_sha256": sha(manifest_path.read_bytes()),
                  "case_id": rec["id"], "case_identifiers": rec["case_ids"],
                  "original_pdf": rec["path"], "source_sha256": rec["sha256"],
                  "adjusted_text": rec["canonical_text_path"],
                  "adjusted_text_sha256": rec["canonical_text_sha256"],
                  "semantic_status": ("assistant_source_checked_development" if rec["id"] in manual_ids
                                      else "pilot_development_seed_only" if rec["id"] in seed_ids
                                      else "unreviewed"),
                  "section_leads": sections, "case_mention_leads": mentions}
        outputs[f"{rec['id']}.json"] = (json.dumps(packet, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        queue.append({"case_id": rec["id"], "case_identifiers": ";".join(rec["case_ids"]),
                      "semantic_status": packet["semantic_status"], "section_leads": len(sections),
                      "merits_leads": sum(x["zone_hint"] == "merits" for x in sections),
                      "operative_leads": sum(x["zone_hint"] in {"operative_reasons", "operative_decides"}
                                             for x in sections),
                      "case_mention_leads": len(mentions), "packet": f"{rec['id']}.json"})
    remaining = 46 - len(seed_ids | manual_ids)
    if len(outputs) != 46 or sum(row["semantic_status"] == "unreviewed" for row in queue) != remaining:
        raise RuntimeError("Judgment review coverage changed")
    outputs["queue.json"] = (json.dumps({"scope": "candidate_semantic_review_queue_v1",
        "corpus_hash": build["corpus_hash"], "judgments": 46, "unreviewed": remaining,
        "manual_semantic_intake_sha256": manual_digest,
        "rows": queue}, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = generate()
    if args.check:
        if {p.name for p in OUT.glob("*.json")} != set(outputs):
            raise RuntimeError("Review packet set differs from candidate manifest")
        for name, payload in outputs.items():
            if (OUT / name).read_bytes() != payload:
                raise RuntimeError(f"Review packet changed: {name}")
        print("46 judgment packets match current sources, graph leads, and semantic intake")
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, payload in outputs.items():
            (OUT / name).write_bytes(payload)
        print(json.dumps({"judgment_packets": 46,
                          "unreviewed": json.loads(outputs["queue.json"])["unreviewed"],
                          "output": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
