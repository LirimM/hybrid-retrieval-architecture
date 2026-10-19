"""Check the isolated candidate citation layer and its admission guard."""
from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

import networkx as nx
from rdflib import Graph, RDF

import build_candidate_citations as builder
from candidate_pipeline import ART, sha

folder = ART / "provisional_citations"
index = json.loads((folder / "citation_index.json").read_text(encoding="utf-8"))
build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
review = json.loads(builder.REVIEW.read_text(encoding="utf-8"))
expected_hash = sha((builder.VERSION + build["corpus_hash"] +
                    sha((ART / "source_manifest.json").read_bytes()) +
                    sha(builder.REVIEW.read_bytes()) + sha(builder.SHAPES.read_bytes())).encode("utf-8"))
assert index["graph_hash"] == expected_hash
assert index["corpus_hash"] == build["corpus_hash"]
assert index["status"] == "provisional_not_for_candidate_system_d"
assert index["reviewed_leads"] == len(review["decisions"]) == 28
assert index["court_citation_occurrences"] == 25
assert index["applicant_citation_occurrences_excluded"] == 3
assert index["court_citation_edges"] == 13
assert index["shacl_conforms"] is True
assert all(row["attribution"] == "court_reasoning" and
           row["review_status"] == "assistant_visual_check_provisional"
           for row in index["occurrences"])

rdf = Graph().parse(folder / "provisional_citations.ttl", format="turtle")
assert len(list(rdf.subjects(RDF.type, builder.HRA.ProvisionalCitationAssertion))) == 25
assert len(list(rdf.triples((None, builder.HRA.cites, None)))) == 13
projection = nx.read_graphml(folder / "provisional_citations.graphml")
assert projection.number_of_edges() == 13
assert not projection.has_edge("case_ki113_25", "case_ki177_22")
assert not projection.has_edge("case_ki159_25", "case_ki172_23")

with tempfile.TemporaryDirectory(dir=ART) as temporary:
    altered = copy.deepcopy(review)
    altered["decisions"][0]["target_case_id"] = "KI999/99"
    substitute = Path(temporary) / "bad_review.json"
    substitute.write_text(json.dumps(altered), encoding="utf-8")
    original = builder.REVIEW
    try:
        builder.REVIEW = substitute
        try:
            builder.build()
        except RuntimeError as error:
            assert "does not cover exactly the current leads" in str(error)
        else:
            raise AssertionError("Builder admitted a review record absent from the lead queue")
    finally:
        builder.REVIEW = original

print(json.dumps({"provisional_citation_occurrences": 25, "distinct_edges": 13,
                  "applicant_mentions_excluded": 3, "shacl_conforms": True,
                  "tampered_review_rejected": True}, indent=2))
