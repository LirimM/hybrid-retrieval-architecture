"""Verify the isolated candidate development graph and its admission boundary."""
from __future__ import annotations

import csv
import json

import networkx as nx
from rdflib import Graph, RDF

import build_candidate_graph as builder
from candidate_pipeline import ART, sha

folder = builder.OUT
index = json.loads((folder / "graph_index.json").read_text(encoding="utf-8"))
build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
citations = json.loads((builder.citations.OUT / "citation_index.json").read_text(encoding="utf-8"))
manifest_hash = sha((ART / "source_manifest.json").read_bytes())
seed_bytes = builder.SEED.read_bytes()
expected_hash = sha((builder.VERSION + build["corpus_hash"] + manifest_hash +
                     sha(seed_bytes) + citations["graph_hash"] +
                     sha(builder.SHAPES.read_bytes())).encode("utf-8"))
assert index["graph_hash"] == expected_hash
assert index["corpus_hash"] == build["corpus_hash"]
assert index["collection"] == build["collection"]
assert index["citation_graph_hash"] == citations["graph_hash"]
assert index["status"] == "development_only_candidate_system_d_disabled"
assert index["shacl_conforms"] is True
assert (index["judgments"], index["constitutions"], index["semantic_assessments"],
        index["semantic_assertions"], index["court_citation_occurrences"],
        index["court_citation_pairs"]) == (46, 20, 8, 40, 25, 13)

graph = Graph().parse(folder / "development_graph.ttl", format="turtle")
assert len(set(graph.subjects(RDF.type, builder.HRA.Case))) == 46
assert len(set(graph.subjects(RDF.type, builder.HRA.ConstitutionText))) == 20
assert len(set(graph.subjects(RDF.type, builder.HRA.Assessment))) == 8
assert len(set(graph.subjects(RDF.type, builder.HRA.ReviewedAssertion))) == 40
assert len(set(graph.subjects(RDF.type, builder.HRA.ProvisionalCitationAssertion))) == 25
assert len(list(graph.triples((None, builder.HRA.cites, None)))) == 13

rows = list(csv.DictReader((folder / "semantic_coverage.csv").open(encoding="utf-8", newline="")))
assert len(rows) == 46 and len({row["case_id"] for row in rows}) == 46
assert sum(int(row["semantic_assessments"]) for row in rows) == 8
assert sum(row["semantic_status"] == "pilot_source_checked_development_seed" for row in rows) == 6
assert sum(row["semantic_status"] == "unreviewed_no_semantic_claim" for row in rows) == 40
assert sum(int(row["citation_occurrences_out"]) for row in rows) == 25
assert sum(int(row["citation_occurrences_in"]) for row in rows) == 25
assert all(row["citation_status"] == "assistant_visual_check_provisional" for row in rows)

projection = nx.read_graphml(folder / "development_projection.graphml")
assert projection.is_directed()
assert len([1 for _, _, attrs in projection.edges(data=True) if attrs["relation"] == "cites"]) == 25
assert len([1 for _, _, attrs in projection.edges(data=True) if attrs["relation"] != "cites"]) == 40

altered = json.loads(seed_bytes)
altered["assessments"][0]["outcome"] = "no_violation"
try:
    builder.checked_seed(json.dumps(altered).encode("utf-8"), build, manifest_hash)
except RuntimeError as error:
    assert "differs from verified" in str(error)
else:
    raise AssertionError("Edited semantic outcome was admitted")

print(json.dumps({"documents": 66, "semantic_assessments": 8,
                  "reviewed_semantic_assertions": 40, "provisional_citation_occurrences": 25,
                  "unreviewed_judgments": 40, "shacl_conforms": True,
                  "tampered_seed_rejected": True}, indent=2))
