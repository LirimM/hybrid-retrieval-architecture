"""Build a provisional, attribution-checked citation layer for the candidate corpus.

Assistant visual review is not final thesis-author review. This output is kept
separate from the pilot/final semantic graph and does not enable system D.
"""
from __future__ import annotations

import csv
import json
import sqlite3
from collections import defaultdict

import networkx as nx
from pypdf import PdfReader
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, XSD
from rdflib.namespace import PROV

from audit_graph_leads import CASE
from candidate_pipeline import ART, HERE, ROOT, sha

HRA = Namespace("https://example.org/hybrid-retrieval/")
REVIEW = HERE / "review" / "case_mention_review.json"
LEADS = HERE / "review" / "case_mention_leads.csv"
SHAPES = HERE / "candidate_citation_shapes.ttl"
OUT = ART / "provisional_citations"
VERSION = "candidate-provisional-citations-v1"
IDENTITY = ("path", "source_sha256", "page", "start", "target_case_id",
            "target_path", "support_chunk_id")


def key(row: dict) -> tuple:
    return tuple(str(row[field]) for field in IDENTITY)


def build() -> dict:
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_path = {rec["path"]: rec for rec in manifest}
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    if review.get("scope") != "candidate_citation_attribution_review_v1":
        raise RuntimeError("Unexpected citation-review scope")
    leads = list(csv.DictReader(LEADS.open(encoding="utf-8", newline="")))
    lead_keys = {key(row) for row in leads}
    decisions = review["decisions"]
    decision_keys = [key(row) for row in decisions]
    if len(lead_keys) != len(leads) or len(set(decision_keys)) != len(decisions) or set(decision_keys) != lead_keys:
        raise RuntimeError("Citation review does not cover exactly the current leads")
    if any(row.get("review_status") != "assistant_visual_check_provisional" or not row.get("note")
           for row in decisions):
        raise RuntimeError("Citation review status or note missing")
    if any((row["decision"], row["attribution"]) not in
           {("court_citation", "court_reasoning"), ("applicant_citation", "applicant_submission")}
           for row in decisions):
        raise RuntimeError("Citation decision and attribution disagree")

    graph = Graph()
    graph.bind("hra", HRA)
    graph.bind("prov", PROV)
    projection = nx.DiGraph()
    occurrences = []
    edges = defaultdict(list)
    checked_sources = set()
    db = sqlite3.connect(ART / "lookup.sqlite3")
    try:
        for row in decisions:
            source = by_path[row["path"]]
            target = by_path[row["target_path"]]
            if source["kind"] != "judgment" or target["kind"] != "judgment" or \
               row["target_case_id"] not in target["case_ids"]:
                raise RuntimeError(f"Citation endpoint mismatch: {key(row)}")
            for endpoint in (source, target):
                if endpoint["path"] not in checked_sources:
                    if sha((ROOT / endpoint["path"]).read_bytes()) != endpoint["sha256"] or \
                       sha((ROOT / endpoint["canonical_text_path"]).read_bytes()) != endpoint["canonical_text_sha256"]:
                        raise RuntimeError(f"Citation endpoint hash differs: {endpoint['path']}")
                    checked_sources.add(endpoint["path"])
            content = (ROOT / source["canonical_text_path"]).read_text(encoding="utf-8")
            page, start = int(row["page"]), int(row["start"])
            match = CASE.match(content, start)
            if match is None or page != content.count("\f", 0, start) + 1:
                raise RuntimeError(f"Citation offset or page differs: {key(row)}")
            normalized = f"KI{int(match.group(1)):02d}/{match.group(2)}"
            if normalized != row["target_case_id"]:
                raise RuntimeError(f"Citation target differs from indexed text: {key(row)}")
            pdf_page = "".join((PdfReader(str(ROOT / source["path"])).pages[page - 1].extract_text() or "").split()).upper()
            if "".join(normalized.split()).upper() not in pdf_page:
                raise RuntimeError(f"Citation target absent from original PDF page: {key(row)}")
            chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                               (row["support_chunk_id"],)).fetchone()
            if chunk is None or chunk[0] != source["id"] or chunk[1] != page or \
               not chunk[2] <= start < match.end() <= chunk[3] or content[chunk[2]:chunk[3]] != chunk[4]:
                raise RuntimeError(f"Citation support chunk differs: {key(row)}")
            if row["decision"] != "court_citation":
                continue
            source_node = HRA[f"case/{source['id']}"]
            target_node = HRA[f"case/{target['id']}"]
            span = HRA[f"span/{row['support_chunk_id']}"]
            assertion = HRA[f"citation_occurrence/{source['id']}/{start}"]
            graph.add((source_node, RDF.type, HRA.Case))
            graph.add((target_node, RDF.type, HRA.Case))
            graph.add((span, RDF.type, HRA.SourceSpan))
            graph.add((span, HRA.documentId, Literal(source["id"])))
            graph.add((span, HRA.page, Literal(page, datatype=XSD.integer)))
            graph.add((span, HRA.startOffset, Literal(chunk[2], datatype=XSD.integer)))
            graph.add((span, HRA.endOffset, Literal(chunk[3], datatype=XSD.integer)))
            graph.add((source_node, HRA.cites, target_node))
            for predicate, obj in (
                (RDF.type, HRA.ProvisionalCitationAssertion),
                (HRA.subject, source_node), (HRA.predicate, HRA.cites),
                (HRA.object, target_node), (HRA.supportSpan, span),
                (HRA.attribution, Literal(row["attribution"])),
                (HRA.reviewStatus, Literal(row["review_status"])),
                (HRA.page, Literal(page, datatype=XSD.integer)),
                (HRA.mentionStartOffset, Literal(start, datatype=XSD.integer)),
                (HRA.mentionEndOffset, Literal(match.end(), datatype=XSD.integer)),
                (HRA.sourceSha256, Literal(source["sha256"])),
                (HRA.targetCaseId, Literal(row["target_case_id"])),
                (HRA.reviewNote, Literal(row["note"])),
                (PROV.wasDerivedFrom, span),
            ):
                graph.add((assertion, predicate, obj))
            occurrence = {"source_doc_id": source["id"], "target_doc_id": target["id"],
                          "target_case_id": row["target_case_id"], "source_path": source["path"],
                          "source_sha256": source["sha256"], "page": page, "start": start,
                          "end": match.end(), "support_chunk_id": row["support_chunk_id"],
                          "attribution": row["attribution"], "review_status": row["review_status"]}
            occurrences.append(occurrence)
            edges[(source["id"], target["id"])].append(occurrence)
    finally:
        db.close()
    shapes = Graph().parse(SHAPES, format="turtle")
    conforms, _, report = validate(graph, shacl_graph=shapes, inference="none")
    if not conforms:
        raise RuntimeError(str(report))
    for (source, target), supports in sorted(edges.items()):
        projection.add_edge(source, target, relation="cites",
                            review_status="assistant_visual_check_provisional",
                            occurrence_count=len(supports),
                            support_chunks=";".join(sorted({r["support_chunk_id"] for r in supports})))
    graph_hash = sha((VERSION + info["corpus_hash"] + sha(manifest_path.read_bytes()) +
                     sha(REVIEW.read_bytes()) + sha(SHAPES.read_bytes())).encode("utf-8"))
    index = {"scope": VERSION, "status": "provisional_not_for_candidate_system_d",
             "corpus_hash": info["corpus_hash"], "collection": info["collection"],
             "graph_hash": graph_hash, "source_manifest_sha256": sha(manifest_path.read_bytes()),
             "review_sha256": sha(REVIEW.read_bytes()), "shapes_sha256": sha(SHAPES.read_bytes()),
             "reviewed_leads": len(decisions), "court_citation_occurrences": len(occurrences),
             "applicant_citation_occurrences_excluded": len(decisions) - len(occurrences),
             "court_citation_edges": len(edges), "shacl_conforms": bool(conforms),
             "occurrences": occurrences}
    OUT.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=OUT / "provisional_citations.ttl", format="turtle")
    nx.write_graphml(projection, OUT / "provisional_citations.graphml")
    with (OUT / "citation_edges.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("source_doc_id", "target_doc_id", "occurrences", "support_chunks"))
        for source, target, attrs in projection.edges(data=True):
            writer.writerow((source, target, attrs["occurrence_count"], attrs["support_chunks"]))
    (OUT / "citation_index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return index


if __name__ == "__main__":
    result = build()
    print(json.dumps({key: result[key] for key in ("corpus_hash", "graph_hash", "reviewed_leads",
        "court_citation_occurrences", "applicant_citation_occurrences_excluded", "court_citation_edges",
        "shacl_conforms", "status")}, indent=2))
