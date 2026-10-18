"""Build the source-checked pilot RDF graph and retrieval projection."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from pathlib import Path

import networkx as nx
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD
from rdflib.namespace import PROV, SKOS

from pipeline import ART, HERE

HRA = Namespace("https://example.org/hybrid-retrieval/")
ANN = HERE / "graph_annotations.json"
OUT = ART / "graph"


def support_chunk(db: sqlite3.Connection, case_id: str, page: int, anchor: str) -> dict:
    rows = db.execute("SELECT id,start,end,text FROM chunks WHERE doc_id=? AND page=?",
                      (case_id, page)).fetchall()
    pattern = re.compile(r"\s+".join(map(re.escape, anchor.split())), re.I)
    matches = [r for r in rows if pattern.search(r[3])]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one supporting chunk for {case_id} p.{page}: {anchor}; got {len(matches)}")
    cid, start, end, text = matches[0]
    return {"chunk_id": cid, "doc_id": case_id, "page": page,
            "start": start, "end": end, "text": text}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
    annotations = json.loads(ANN.read_text(encoding="utf-8"))
    graph_hash = hashlib.sha256((info["corpus_hash"] + info["extraction"] +
        hashlib.sha256(ANN.read_bytes()).hexdigest()).encode()).hexdigest()
    db = sqlite3.connect(ART / "lookup.sqlite3")
    g = Graph()
    g.bind("hra", HRA); g.bind("prov", PROV); g.bind("skos", SKOS)
    projection = nx.Graph()
    enriched = []
    assertions = 0
    for row in annotations["assessments"]:
        if row["review_status"] != "source_checked" or row["attribution"] != "court_finding":
            raise RuntimeError("Unreviewed semantic assertion")
        support = support_chunk(db, row["case_id"], row["page"], row["anchor"])
        row = {**row, "support": support}
        enriched.append(row)
        case = HRA[f'case/{row["case_id"]}']
        assessment = HRA[f'assessment/{row["id"]}']
        article = HRA[f'article/Kosovo/{row["article"]}']
        right = HRA[f'right/{row["right"]}']
        issue = HRA[f'issue/{row["issue"]}']
        outcome = HRA[f'outcome/{row["outcome"]}']
        span = HRA[f'span/{support["chunk_id"]}']
        g.add((case, RDF.type, HRA.Case)); g.add((assessment, RDF.type, HRA.Assessment))
        g.add((article, RDF.type, HRA.Article)); g.add((right, RDF.type, HRA.Right))
        g.add((issue, RDF.type, HRA.LegalIssue)); g.add((outcome, RDF.type, HRA.Outcome))
        g.add((span, RDF.type, HRA.SourceSpan))
        g.add((span, HRA.documentId, Literal(support["doc_id"])))
        g.add((span, HRA.page, Literal(support["page"], datatype=XSD.integer)))
        g.add((span, HRA.startOffset, Literal(support["start"], datatype=XSD.integer)))
        g.add((span, HRA.endOffset, Literal(support["end"], datatype=XSD.integer)))
        g.add((assessment, HRA.supportSpan, span))
        g.add((assessment, HRA.qualification, Literal(row["qualification"])))
        g.add((right, SKOS.prefLabel, Literal(row["right"].replace("_", " "), lang="en")))
        g.add((issue, SKOS.prefLabel, Literal(row["issue"].replace("_", " "), lang="en")))
        links = [(case, HRA.concernsRight, right), (case, HRA.concernsIssue, issue),
                 (case, HRA.hasAssessment, assessment), (assessment, HRA.underArticle, article),
                 (assessment, HRA.meritsOutcome, outcome)]
        for subject, predicate, object_ in links:
            g.add((subject, predicate, object_))
            assertion = HRA[f'assertion/{row["id"]}/{assertions}']
            assertions += 1
            g.add((assertion, RDF.type, HRA.ReviewedAssertion))
            for p, o in ((HRA.subject, subject), (HRA.predicate, predicate),
                         (HRA.object, object_), (HRA.supportSpan, span),
                         (HRA.attribution, Literal(row["attribution"])),
                         (HRA.reviewStatus, Literal(row["review_status"])),
                         (PROV.wasDerivedFrom, span)):
                g.add((assertion, p, o))
            projection.add_edge(str(subject), str(object_), relation=predicate.split("/")[-1],
                                support_chunk=support["chunk_id"])
    shapes = Graph().parse(HERE / "graph_shapes.ttl", format="turtle")
    conforms, _, report = validate(g, shacl_graph=shapes, inference="none", abort_on_first=False)
    if not conforms:
        raise RuntimeError(str(report))
    g.serialize(destination=OUT / "pilot_semantic.ttl", format="turtle")
    nx.write_graphml(projection, OUT / "pilot_projection.graphml")
    with (OUT / "pilot_edges.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream); writer.writerow(["subject", "relation", "object", "support_chunk"])
        for u, v, attrs in projection.edges(data=True):
            writer.writerow([u, attrs["relation"], v, attrs["support_chunk"]])
    index = {"corpus_hash": info["corpus_hash"], "graph_hash": graph_hash,
             "review_scope": annotations["scope"], "assessments": enriched,
             "nodes": projection.number_of_nodes(), "edges": projection.number_of_edges(),
             "reviewed_assertions": assertions, "shacl_conforms": conforms}
    (OUT / "graph_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(json.dumps({k: index[k] for k in ("corpus_hash", "graph_hash", "nodes", "edges", "reviewed_assertions", "shacl_conforms")}, indent=2))


if __name__ == "__main__":
    main()
