"""Build a Kosovo-judgment development graph from checked findings and citations.

All 66 indexed source hashes remain checked, but comparative constitutions stay
in the vector corpus rather than becoming isolated graph nodes. The output is
not admitted to the default candidate System D or the final thesis graph.
"""
from __future__ import annotations

import csv
import json
import sqlite3

import networkx as nx
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, XSD
from rdflib.namespace import PROV, SKOS

import build_candidate_citations as citations
import transfer_pilot_semantics as transfer
import validate_candidate_semantics as manual_semantics
from candidate_pipeline import ART, HERE, ROOT, sha

HRA = Namespace("https://example.org/hybrid-retrieval/")
SEED = HERE / "review" / "candidate_semantic_seed.json"
SHAPES = HERE / "candidate_semantic_shapes.ttl"
ONTOLOGY = HERE / "kosovo_graph_ontology.ttl"
OUT = ART / "development_graph"
VERSION = "candidate-development-graph-v3-assessment-scoped"


def checked_seed(payload: bytes, build: dict, manifest_hash: str) -> dict:
    # Regeneration rechecks original PDF anchors, frozen pilot hashes, and
    # candidate text offsets. Byte identity prevents edited seed promotion.
    if payload != transfer.generate():
        raise RuntimeError("Semantic seed differs from verified pilot-to-candidate mapping")
    seed = json.loads(payload)
    if (seed["corpus_hash"] != build["corpus_hash"] or
            seed["collection"] != build["collection"] or
            seed["source_manifest_sha256"] != manifest_hash or
            seed["scope"] != "candidate_semantic_development_seed_v1"):
        raise RuntimeError("Semantic seed is incompatible with candidate corpus")
    return seed


def build_graph() -> dict:
    build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    manifest_path = ART / "source_manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    manifest_hash = sha(manifest_bytes)
    judgments = {row["id"]: row for row in manifest if row["kind"] == "judgment"}
    if len(manifest) != 66 or len(judgments) != 46:
        raise RuntimeError("Candidate document coverage changed")
    seed_bytes = SEED.read_bytes()
    seed = checked_seed(seed_bytes, build, manifest_hash)
    manual_rows, manual_sha = manual_semantics.load()
    seed_ids = {row["id"] for row in seed["assessments"]}

    # The citation builder independently checks every mention against the
    # current lead queue, both endpoint files, original PDF page, and chunk.
    citation_index = citations.build()
    if citation_index["corpus_hash"] != build["corpus_hash"] or not citation_index["shacl_conforms"]:
        raise RuntimeError("Citation layer is incompatible with candidate corpus")
    citation_rdf = Graph().parse(citations.OUT / "provisional_citations.ttl", format="turtle")
    if (len(list(citation_rdf.subjects(RDF.type, HRA.ProvisionalCitationAssertion))) !=
            citation_index["court_citation_occurrences"]):
        raise RuntimeError("Citation RDF and index disagree")

    graph = Graph()
    graph.bind("hra", HRA)
    graph.bind("prov", PROV)
    graph.bind("skos", SKOS)
    graph += citation_rdf
    graph += Graph().parse(ONTOLOGY, format="turtle")
    projection = nx.MultiDiGraph()
    by_id = {row["id"]: row for row in manifest}
    coverage = {case_id: {"case_id": case_id, "case_identifiers": row["case_ids"],
                          "source_path": row["path"], "source_sha256": row["sha256"],
                          "semantic_assessments": 0, "citation_occurrences_out": 0,
                          "citation_occurrences_in": 0}
                for case_id, row in judgments.items()}
    for row in manifest:
        if sha((ROOT / row["path"]).read_bytes()) != row["sha256"]:
            raise RuntimeError(f"Candidate source bytes changed: {row['path']}")
        if row["kind"] != "judgment":
            continue
        node = HRA[f"case/{row['id']}"]
        graph.add((node, RDF.type, HRA.Case))
        graph.add((node, HRA.sourceSha256, Literal(row["sha256"])))
        graph.add((node, HRA.documentId, Literal(row["id"])))
        projection.add_node(str(node), kind="judgment", document_id=row["id"])

    db = sqlite3.connect(ART / "lookup.sqlite3")
    assertions = 0
    try:
        for row in [*seed["assessments"], *manual_rows]:
            rec = by_id.get(row["case_id"])
            support = row["candidate_support"]
            if (rec is None or rec["kind"] != "judgment" or
                    rec["path"] != row["source_path"] or rec["sha256"] != row["source_sha256"] or
                    row["attribution"] != "court_finding" or row["review_status"] != "source_checked" or
                    support["doc_id"] != row["case_id"] or support["page"] != row["page"]):
                raise RuntimeError(f"Invalid semantic assessment identity: {row['id']}")
            chunk = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                               (support["chunk_id"],)).fetchone()
            if chunk is None or chunk[:4] != (support["doc_id"], support["page"], support["start"], support["end"]):
                raise RuntimeError(f"Semantic support chunk changed: {row['id']}")
            content = (ROOT / rec["canonical_text_path"]).read_text(encoding="utf-8")
            if (sha((ROOT / rec["canonical_text_path"]).read_bytes()) != rec["canonical_text_sha256"] or
                    content[support["start"]:support["end"]] != chunk[4]):
                raise RuntimeError(f"Semantic adjusted source changed: {row['id']}")
            case = HRA[f"case/{row['case_id']}"]
            assessment = HRA[f"assessment/{row['id']}"]
            article = HRA[f"article/Kosovo/{row['article']}"]
            right = HRA[f"right/{row['right']}"]
            issue = HRA[f"issue/{row['issue']}"]
            outcome = HRA[f"outcome/{row['outcome']}"]
            span = HRA[f"span/{support['chunk_id']}"]
            additional_supports = row.get("additional_supports", [])
            outcome_support = additional_supports[0] if additional_supports else support
            outcome_span = HRA[f"span/{outcome_support['chunk_id']}"]
            for subject, klass in ((assessment, HRA.Assessment), (article, HRA.Article),
                                   (right, HRA.Right), (issue, HRA.LegalIssue),
                                   (outcome, HRA.Outcome)):
                graph.add((subject, RDF.type, klass))
            for evidence in [support, *additional_supports]:
                evidence_span = HRA[f"span/{evidence['chunk_id']}"]
                graph.add((evidence_span, RDF.type, HRA.SourceSpan))
                for predicate, obj in ((HRA.documentId, Literal(row["case_id"])),
                                       (HRA.page, Literal(evidence["page"], datatype=XSD.integer)),
                                       (HRA.startOffset, Literal(evidence["start"], datatype=XSD.integer)),
                                       (HRA.endOffset, Literal(evidence["end"], datatype=XSD.integer))):
                    graph.add((evidence_span, predicate, obj))
                graph.add((assessment, HRA.supportSpan, evidence_span))
            graph.add((assessment, HRA.qualification, Literal(row["qualification"])))
            graph.add((right, SKOS.prefLabel, Literal(row["right"].replace("_", " "), lang="en")))
            graph.add((issue, SKOS.prefLabel, Literal(row["issue"].replace("_", " "), lang="en")))
            for subject, predicate, obj in ((case, HRA.hasAssessment, assessment),
                                            (assessment, HRA.hasRight, right),
                                            (assessment, HRA.hasIssue, issue),
                                            (assessment, HRA.underArticle, article),
                                            (assessment, HRA.meritsOutcome, outcome)):
                graph.add((subject, predicate, obj))
                assertion = HRA[f"assertion/{row['id']}/{assertions}"]
                assertions += 1
                graph.add((assertion, RDF.type, HRA.ReviewedAssertion))
                relation_support = (outcome_span if predicate in
                    {HRA.hasRight, HRA.underArticle, HRA.meritsOutcome} else span)
                for p, o in ((HRA.subject, subject), (HRA.predicate, predicate),
                             (HRA.object, obj), (HRA.supportSpan, relation_support),
                             (HRA.attribution, Literal(row["attribution"])),
                             (HRA.reviewStatus, Literal(row["review_status"])),
                             (PROV.wasDerivedFrom, relation_support)):
                    graph.add((assertion, p, o))
                projection.add_edge(str(subject), str(obj), relation=str(predicate).removeprefix(str(HRA)),
                                    support_chunk=outcome_support["chunk_id"] if relation_support == outcome_span
                                                  else support["chunk_id"],
                                    status=("pilot_source_checked_development_seed" if row["id"] in seed_ids
                                            else "manual_source_checked_development"))
            coverage[row["case_id"]]["semantic_assessments"] += 1
    finally:
        db.close()
    for occurrence in citation_index["occurrences"]:
        source, target = occurrence["source_doc_id"], occurrence["target_doc_id"]
        if source not in coverage or target not in coverage:
            raise RuntimeError("Citation endpoint is outside judgment cohort")
        coverage[source]["citation_occurrences_out"] += 1
        coverage[target]["citation_occurrences_in"] += 1
        projection.add_edge(str(HRA[f"case/{source}"]), str(HRA[f"case/{target}"]),
                            relation="cites", support_chunk=occurrence["support_chunk_id"],
                            status="assistant_visual_check_provisional")
    manual_case_ids = {row["case_id"] for row in manual_rows}
    for row in coverage.values():
        row["semantic_status"] = ("manual_source_checked_development" if row["case_id"] in manual_case_ids
                                  else "pilot_source_checked_development_seed" if row["semantic_assessments"]
                                  else "unreviewed_no_semantic_claim")
        row["citation_status"] = "assistant_visual_check_provisional"

    conforms, _, report = validate(graph, shacl_graph=Graph().parse(SHAPES, format="turtle"),
                                   inference="none", abort_on_first=False)
    if not conforms:
        raise RuntimeError(str(report))
    conforms_citations, _, report = validate(graph,
        shacl_graph=Graph().parse(citations.SHAPES, format="turtle"),
        inference="none", abort_on_first=False)
    if not conforms_citations:
        raise RuntimeError(str(report))
    if assertions != 5 * (8 + len(manual_rows)) or len(seed["assessments"]) != 8:
        raise RuntimeError("Semantic assertion counts changed")
    graph_hash = sha((VERSION + build["corpus_hash"] + manifest_hash +
                     sha(seed_bytes) + manual_sha + citation_index["graph_hash"] +
                     sha(SHAPES.read_bytes()) + sha(ONTOLOGY.read_bytes())).encode("utf-8"))
    index = {"scope": VERSION, "status": "development_only_candidate_system_d_disabled",
             "corpus_hash": build["corpus_hash"], "collection": build["collection"],
             "graph_hash": graph_hash, "source_manifest_sha256": manifest_hash,
             "semantic_seed_sha256": sha(seed_bytes),
             "manual_semantic_intake_sha256": manual_sha,
             "citation_graph_hash": citation_index["graph_hash"],
             "ontology_sha256": sha(ONTOLOGY.read_bytes()),
             "semantic_shapes_sha256": sha(SHAPES.read_bytes()),
             "source_manifest_documents": len(manifest),
             "judgments": len(judgments), "constitutions": 0,
             "indexed_constitutions": len(manifest) - len(judgments),
             "semantic_assessments": len(seed["assessments"]) + len(manual_rows),
             "manual_semantic_assessments": len(manual_rows),
             "semantic_assertions": assertions,
             "court_citation_occurrences": citation_index["court_citation_occurrences"],
             "court_citation_pairs": citation_index["court_citation_edges"],
             "semantic_reviewed_judgments": sum(bool(x["semantic_assessments"]) for x in coverage.values()),
             "semantic_unreviewed_judgments": sum(not x["semantic_assessments"] for x in coverage.values()),
             "shacl_conforms": bool(conforms and conforms_citations)}
    OUT.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=OUT / "development_graph.ttl", format="turtle")
    nx.write_graphml(projection, OUT / "development_projection.graphml")
    with (OUT / "semantic_coverage.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(next(iter(coverage.values())).keys()))
        writer.writeheader()
        for row in sorted(coverage.values(), key=lambda item: item["case_id"]):
            writer.writerow({**row, "case_identifiers": ";".join(row["case_identifiers"])})
    (OUT / "graph_index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return index


if __name__ == "__main__":
    print(json.dumps(build_graph(), indent=2))
