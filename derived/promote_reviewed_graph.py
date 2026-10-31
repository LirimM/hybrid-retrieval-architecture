"""Admit the author-reviewed Kosovo graph without changing development inputs.

The source corpus, adjusted text, development annotations, and original PDFs stay
unchanged. A tracked freeze pins the separately generated reviewed graph.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import json
import re

import networkx as nx
from pypdf import PdfReader
from pyshacl import validate
from rdflib import Graph, Literal, RDF, XSD

import build_candidate_graph as builder
import prepare_graph_review as review
from candidate_pipeline import ART, HERE, ROOT, sha

OUT = ART / "reviewed_graph"
FREEZE = HERE / "review" / "reviewed_graph_freeze.json"
COVERAGE = HERE / "review" / "reviewed_graph_coverage.json"
RECONCILIATION = HERE / "review" / "ki11321_citation_reconciliation.md"
ONTOLOGY = HERE / "reviewed_graph_ontology.ttl"
SHAPES = HERE / "reviewed_graph_shapes.ttl"
VERSION = "candidate-author-reviewed-graph-v1"
STATUS = "author_reviewed_candidate_system_d_ready"
ARTICLE = re.compile(r"\bArticle\s+(\d{1,3})(?:\s*\[[^\]]{1,120}\])?\s+of\s+the\s+Constitution", re.I)


def canonical_rdf_hash(graph: Graph) -> str:
    return sha(("\n".join(sorted(graph.serialize(format="nt").splitlines())) + "\n").encode("utf-8"))


def projection_hash(graph: nx.MultiDiGraph) -> str:
    nodes = sorted((node, sorted(attrs.items())) for node, attrs in graph.nodes(data=True))
    edges = sorted((source, target, sorted(attrs.items()))
                   for source, target, attrs in graph.edges(data=True))
    return sha(json.dumps({"nodes": nodes, "edges": edges}, sort_keys=True).encode("utf-8"))


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def accepted_review() -> dict[str, dict]:
    _, ids = review.prepared()
    counts = review.check_ledger(ids)
    if counts != {"pending": 0, "accept": 91, "revise": 0, "reject": 0}:
        raise RuntimeError(f"Graph review is not fully accepted: {counts}")
    rows = {row["review_id"]: row for row in review.ledger_rows()}
    if len(rows) != 91 or set(rows) != set(ids):
        raise RuntimeError("Review ledger IDs changed")
    return rows


def reconcile_name_variant(rows: dict[str, dict]) -> None:
    key = "citation:case_ki185_21:54:189193:KI113/21"
    if rows[key]["decision"] != "accept" or not RECONCILIATION.exists():
        raise RuntimeError("KI113/21 case-number citation is not reconciled")
    citing = PdfReader(str(ROOT / "resources/constitutional_court_decisions/KI185-21.pdf"))
    target = PdfReader(str(ROOT / "resources/constitutional_court_decisions/KI113-21.pdf"))
    page = citing.pages[53].extract_text() or ""
    cover = target.pages[0].extract_text() or ""
    target_text = (ROOT / "derived/adjusted_sources/candidate_text/case_ki113_21.txt").read_text(encoding="utf-8")
    if not all(part in page for part in ("KI113/21", "Beauty Haxhimurati", "20 December 2021", "148")) or \
            not all(part in cover for part in ("KI113/21", "Bukurije Haxhimurati")) or \
            "148. The Court" not in target_text:
        raise RuntimeError("KI113/21 source-text reconciliation no longer matches the PDFs")


def coverage_audit(manifest: list[dict], assessments: list[dict]) -> dict:
    by_case = defaultdict(list)
    for row in assessments:
        by_case[row["case_id"]].append(row)
    with (HERE / "review" / "section_leads.csv").open(encoding="utf-8", newline="") as stream:
        leads = list(csv.DictReader(stream))
    records = []
    for source in sorted((row for row in manifest if row["kind"] == "judgment"), key=lambda row: row["id"]):
        entries = by_case[source["id"]]
        markers = [int(row["start"]) for row in leads if row["path"] == source["path"]
                   and row["zone_hint"] == "operative_decides"]
        if not entries or len(markers) != 1:
            raise RuntimeError(f"Missing assessment or unique operative section: {source['id']}")
        content = (ROOT / source["canonical_text_path"]).read_text(encoding="utf-8")
        operative_articles = sorted(set(ARTICLE.findall(content[markers[0]:])), key=int)
        graph_articles = sorted({row["article"] for row in entries}, key=int)
        missing = sorted(set(operative_articles) - set(graph_articles), key=int)
        if missing:
            raise RuntimeError(f"Operative constitutional article absent from graph: {source['id']} {missing}")
        records.append({"case_id": source["id"], "source_path": source["path"],
                        "assessment_ids": sorted(row["id"] for row in entries),
                        "graph_articles": graph_articles,
                        "operative_constitution_articles": operative_articles})
    if len(records) != 46 or sum(len(row["assessment_ids"]) for row in records) != 63:
        raise RuntimeError("Graph coverage count changed")
    return {"scope": "reviewed_graph_operative_article_coverage_v1",
            "method": "Exact constitutional Article references after the DECIDES heading are checked against graph article links for every judgment.",
            "limit": "This checks article coverage, not exhaustive legal-issue or allegation coverage. The graph is a selected-issue representation.",
            "judgments_checked": 46, "assessments_checked": 63,
            "missing_operative_articles": 0, "cases": records}


def prepare() -> tuple[dict, dict, Graph, nx.MultiDiGraph]:
    rows = accepted_review()
    reconcile_name_variant(rows)
    development = builder.build_graph()  # Revalidates source bytes, spans, citations, and base SHACL.
    manifest = json.loads((ART / "source_manifest.json").read_text(encoding="utf-8"))
    seed = json.loads(builder.SEED.read_text(encoding="utf-8"))["assessments"]
    manual, _ = builder.manual_semantics.load()
    assessments = [*seed, *manual]
    coverage = coverage_audit(manifest, assessments)
    graph = Graph().parse(builder.OUT / "development_graph.ttl", format="turtle")
    graph += Graph().parse(ONTOLOGY, format="turtle")
    for row in assessments:
        decision = rows[f"finding:{row['id']}"]
        note = decision["pdfverification"].strip()
        expected_case = row["source_path"].rsplit("/", 1)[-1].removesuffix(".pdf").replace("-", "/")
        if not note.startswith(expected_case + " ") or f"Article {row['article']}" not in note or \
                row["outcome"] not in note:
            raise RuntimeError(f"PDF verification differs from finding: {row['id']}")
        assessment = builder.HRA[f"assessment/{row['id']}"]
        graph.add((assessment, builder.HRA.authorReviewStatus, Literal("accept")))
        graph.add((assessment, builder.HRA.authorReviewDate,
                   Literal(decision["reviewed_on"], datatype=XSD.date)))
        graph.add((assessment, builder.HRA.pdfVerification, Literal(note)))
    assertions = list(graph.subjects(RDF.type, builder.HRA.ReviewedAssertion))
    for assertion in assertions:
        token = str(assertion).removeprefix(str(builder.HRA) + "assertion/")
        assessment_id = token.rsplit("/", 1)[0]
        decision = rows.get(f"finding:{assessment_id}")
        if decision is None:
            raise RuntimeError(f"Unreviewed assertion: {assertion}")
        graph.add((assertion, builder.HRA.authorReviewStatus, Literal("accept")))
        graph.add((assertion, builder.HRA.authorReviewDate,
                   Literal(decision["reviewed_on"], datatype=XSD.date)))
    citation_index = json.loads((builder.citations.OUT / "citation_index.json").read_text(encoding="utf-8"))
    for item in citation_index["occurrences"]:
        key = f"citation:{item['source_doc_id']}:{item['page']}:{item['start']}:{item['target_case_id']}"
        decision = rows.get(key)
        if decision is None:
            raise RuntimeError(f"Unreviewed Court citation: {key}")
        assertion = builder.HRA[f"citation_occurrence/{item['source_doc_id']}/{item['start']}"]
        if (assertion, RDF.type, builder.HRA.ProvisionalCitationAssertion) not in graph:
            raise RuntimeError(f"Court citation assertion absent: {key}")
        graph.remove((assertion, RDF.type, builder.HRA.ProvisionalCitationAssertion))
        graph.add((assertion, RDF.type, builder.HRA.ReviewedCitationAssertion))
        graph.add((assertion, builder.HRA.authorReviewStatus, Literal("accept")))
        graph.add((assertion, builder.HRA.authorReviewDate,
                   Literal(decision["reviewed_on"], datatype=XSD.date)))
    if len(assertions) != 315 or len(citation_index["occurrences"]) != 25:
        raise RuntimeError("Reviewed assertion or citation count changed")
    conforms, _, report = validate(graph, shacl_graph=Graph().parse(SHAPES, format="turtle"),
                                   inference="none", abort_on_first=False)
    if not conforms:
        raise RuntimeError(str(report))
    projection = nx.read_graphml(builder.OUT / "development_projection.graphml")
    for _, _, attrs in projection.edges(data=True):
        attrs["source_check_status"] = attrs["status"]
        attrs["status"] = "thesis_author_accepted"
    if projection.number_of_nodes() != 178 or projection.number_of_edges() != 340:
        raise RuntimeError("Reviewed graph projection size changed")
    coverage_bytes = json_bytes(coverage)
    rdf_hash = canonical_rdf_hash(graph)
    graphml_hash = projection_hash(projection)
    fingerprints = {"development_graph_hash": development["graph_hash"],
                    "review_ledger_sha256": sha(review.LEDGER.read_bytes()),
                    "review_input_sha256": sha((HERE / "review/review_inputs/graph_findings_author_review_2026-10-31.csv").read_bytes()),
                    "coverage_sha256": sha(coverage_bytes),
                    "reconciliation_sha256": sha(RECONCILIATION.read_bytes()),
                    "reviewed_ontology_sha256": sha(ONTOLOGY.read_bytes()),
                    "reviewed_shapes_sha256": sha(SHAPES.read_bytes()),
                    "rdf_triples_sha256": rdf_hash,
                    "projection_sha256": graphml_hash}
    graph_hash = sha((VERSION + json.dumps(fingerprints, sort_keys=True)).encode("utf-8"))
    index = {"scope": VERSION, "status": STATUS, "graph_hash": graph_hash,
             "corpus_hash": development["corpus_hash"], "collection": development["collection"],
             "judgments": 46, "assessments": 63, "semantic_assertions": 315,
             "court_citation_occurrences": 25, "court_citation_pairs": 13,
             "applicant_mentions_excluded": 3, "author_accepted_review_entries": 91,
             "coverage_boundary": "selected_issues_all_operative_constitution_articles_covered",
             "shacl_conforms": True, **fingerprints}
    return index, coverage, graph, projection


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    index, coverage, graph, projection = prepare()
    frozen = json_bytes(index)
    coverage_bytes = json_bytes(coverage)
    if FREEZE.exists() and FREEZE.read_bytes() != frozen:
        raise RuntimeError("Reviewed graph freeze differs; make an explicit new version")
    if args.check:
        if not FREEZE.exists() or COVERAGE.read_bytes() != coverage_bytes:
            raise RuntimeError("Reviewed graph freeze or coverage report is absent/stale")
        saved = json.loads((OUT / "graph_index.json").read_text(encoding="utf-8"))
        rdf = Graph().parse(OUT / "reviewed_graph.ttl", format="turtle")
        saved_projection = nx.read_graphml(OUT / "reviewed_projection.graphml")
        if saved != index or canonical_rdf_hash(rdf) != index["rdf_triples_sha256"] or \
                projection_hash(saved_projection) != index["projection_sha256"]:
            raise RuntimeError("Saved reviewed graph artifacts differ from freeze")
    else:
        if not FREEZE.exists():
            FREEZE.write_bytes(frozen)
        COVERAGE.write_bytes(coverage_bytes)
        OUT.mkdir(parents=True, exist_ok=True)
        graph.serialize(destination=OUT / "reviewed_graph.ttl", format="turtle")
        nx.write_graphml(projection, OUT / "reviewed_projection.graphml")
        (OUT / "graph_index.json").write_bytes(frozen)
    print(json.dumps({key: index[key] for key in ("status", "graph_hash", "judgments",
                      "assessments", "court_citation_occurrences", "author_accepted_review_entries",
                      "coverage_boundary", "shacl_conforms")}, indent=2))


if __name__ == "__main__":
    main()
