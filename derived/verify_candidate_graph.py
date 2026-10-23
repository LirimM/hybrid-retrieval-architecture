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
manual_rows, manual_sha = builder.manual_semantics.load()
seed_rows = json.loads(seed_bytes)["assessments"]
reviewed_cases = {row["case_id"] for row in [*seed_rows, *manual_rows]}
expected_hash = sha((builder.VERSION + build["corpus_hash"] + manifest_hash +
                     sha(seed_bytes) + manual_sha +
                     citations["graph_hash"] +
                     sha(builder.SHAPES.read_bytes()) +
                     sha(builder.ONTOLOGY.read_bytes())).encode("utf-8"))
assert index["graph_hash"] == expected_hash
assert index["ontology_sha256"] == sha(builder.ONTOLOGY.read_bytes())
assert index["semantic_shapes_sha256"] == sha(builder.SHAPES.read_bytes())
assert index["corpus_hash"] == build["corpus_hash"]
assert index["collection"] == build["collection"]
assert index["citation_graph_hash"] == citations["graph_hash"]
assert index["status"] == "development_only_candidate_system_d_disabled"
assert index["shacl_conforms"] is True
assert index["manual_semantic_assessments"] == len(manual_rows)
assert (index["judgments"], index["constitutions"], index["semantic_assessments"],
        index["semantic_assertions"], index["court_citation_occurrences"],
        index["court_citation_pairs"]) == (46, 0, 8 + len(manual_rows),
                                            40 + 5 * len(manual_rows), 25, 13)
assert index["source_manifest_documents"] == 66
assert index["indexed_constitutions"] == 20
assert index["semantic_reviewed_judgments"] == len(reviewed_cases)
assert index["semantic_unreviewed_judgments"] == 46 - len(reviewed_cases)

graph = Graph().parse(folder / "development_graph.ttl", format="turtle")
assert len(set(graph.subjects(RDF.type, builder.HRA.Case))) == 46
assert len(set(graph.subjects(RDF.type, builder.HRA.ConstitutionText))) == 0
assert len(set(graph.subjects(RDF.type, builder.HRA.Assessment))) == 8 + len(manual_rows)
assert len(set(graph.subjects(RDF.type, builder.HRA.ReviewedAssertion))) == 40 + 5 * len(manual_rows)
assert len(set(graph.subjects(RDF.type, builder.HRA.ProvisionalCitationAssertion))) == 25
assert len(list(graph.triples((None, builder.HRA.cites, None)))) == 13
assert not list(graph.triples((None, builder.HRA.concernsRight, None)))
assert not list(graph.triples((None, builder.HRA.concernsIssue, None)))
assert len(list(graph.triples((None, builder.HRA.hasRight, None)))) == 8 + len(manual_rows)
assert len(list(graph.triples((None, builder.HRA.hasIssue, None)))) == 8 + len(manual_rows)
for assessment_id, primary_chunk, outcome_chunk in (
    ("ki11325_adversarial", "af59bab9941b5fdc5709bc45", "4fd26b78b7dc6fc8e64e9dc3"),
    ("ki12122_access", "b8d0a83a1a127450a3d2eafc", "74587005c00cffca2fa8c978"),
    ("ki24123_access", "a29d91508cb2105d1050a2d2", "d520f74ec4f8587dae6d13fd"),
    ("ki20225_hearing", "0abb404800d5fc07ba823ad7", "87b018ab5a89c5231f852301"),
    ("ki16822_reasoned_security_measure", "2a1c0e2cc4be98e8fd41569b", "fe52c80947fd3cc90677e75c"),
    ("ki32225_guidelines_access", "41ac1392c48ce066a601b222", "8bb775c715c7edde0ea5ac96"),
    ("ki17722_hearing_request", "02a62da546186d4b3be727cb", "f6ad3fb3888301bf14f6a1dd"),
    ("ki18423_revision_access", "9836d285ad3b4e4400590e1c", "52d8e8923b00ecd936a23d3e"),
    ("ki1926_medical_death_investigation", "2e66035dd88153dd3b671b54", "84a7d83455eb28f4d02bc860"),
    ("ki19621_objective_impartiality", "e2d36df7a97d91a9ee381d5e", "af41ec618f5ae41ab1001a6a"),
    ("ki4122_hearing", "0da58ab814a861b005fe47ed", "ee81ea5e7b1f4f7de250ebea"),
    ("ki19022_case_law_consistency", "62c3d6056f6cf2b74797fa8a", "6180ea3886aff1c7722e7d58"),
    ("ki26624_arbitration_res_judicata", "fe35d22ee311a83221dd52ce", "efd15c91e16b6a6733833b2d"),
    ("ki21423_property_restriction", "c8410c9227f407d8cce833ab", "ea78f61e47bd80a3f8960da2"),
    ("ki17223_revision_access", "3d703b1fbe5abbea1963066b", "8d9742086c21aa2d69c4bff2"),
    ("ki15925_reasoned_decision", "db1c2e2dd75f98e32cf6b6e0", "27bb5ac3641976f232908c7e"),
    ("ki23724_defense_consultation", "9a736fa1ce28ea0f39b6a4e1", "7f4817af99ab4a73323ae11c"),
    ("ki23724_legal_remedies", "5a26ac4f0f47864600381023", "7f4817af99ab4a73323ae11c"),
    ("ki23724_judicial_protection", "5a26ac4f0f47864600381023", "7f4817af99ab4a73323ae11c"),
    ("ki7324_reasonable_time", "49a6777dc9f7b6f436f85e49", "d2ed664cb0e9baa29bb33f53"),
    ("ki11321_sms_privacy", "7bdbb0f87f24ba8690f74682", "1baea68c4a2134c97479daef"),
    ("ki11321_sms_fair_trial", "6787fb379fd3b424faffbe32", "c85833a5c01025cf54028dfd"),
    ("ki15620_lawful_court", "2becdac2e2323b8ff9718f55", "9c29c2c391215521351634b3"),
    ("ki15620_legal_certainty", "3a74398eeac11e040cefc5d4", "9c29c2c391215521351634b3"),
    ("ki15620_expert_equality", "3a74398eeac11e040cefc5d4", "9c29c2c391215521351634b3"),
    ("ki15920_trademark_property", "f6ba3fb548090d5d88efa528", "6cc86ba051152da2de4a789b"),
    ("ki18521_license_property", "89cc578426c11e74d3abb893", "761335591486c46313f28408"),
    ("ki18521_reasoned_decision", "d8b9d9a923722ec54e1d144d", "761335591486c46313f28408"),
    ("ki27823_final_decision_enforcement", "cadb2c5583d85ee357a8a324", "69619c84039e8fb8e42097f2"),
    ("ki27823_property_possession", "18f8dc63d1e228020a2713c4", "69619c84039e8fb8e42097f2"),
):
    assessment = builder.HRA[f"assessment/{assessment_id}"]
    expected_supports = {builder.HRA[f"span/{primary_chunk}"],
                         builder.HRA[f"span/{outcome_chunk}"]}
    if assessment_id == "ki18521_license_property":
        expected_supports.add(builder.HRA["span/50251e76828df2732c91a722"])
    assert set(graph.objects(assessment, builder.HRA.supportSpan)) == expected_supports
    outcomes = [assertion for assertion in graph.subjects(builder.HRA.subject, assessment)
                if (assertion, builder.HRA.predicate, builder.HRA.meritsOutcome) in graph]
    assert len(outcomes) == 1
    assert list(graph.objects(outcomes[0], builder.HRA.supportSpan)) == [
        builder.HRA[f"span/{outcome_chunk}"]]

assert list(graph.objects(builder.HRA["assessment/ki1926_medical_death_investigation"],
                          builder.HRA.meritsOutcome)) == [builder.HRA["outcome/no_violation"]]

# KI159/25 contains two different, issue-scoped Article 31 conclusions.
for assessment_id, expected_outcome in (("ki15925_lawful_court", "no_violation"),
                                        ("ki15925_reasoned_decision", "violation")):
    assessment = builder.HRA[f"assessment/{assessment_id}"]
    assert list(graph.objects(assessment, builder.HRA.underArticle)) == [
        builder.HRA["article/Kosovo/31"]]
    assert list(graph.objects(assessment, builder.HRA.meritsOutcome)) == [
        builder.HRA[f"outcome/{expected_outcome}"]]

for assessment_id, article, expected_outcome in (
    ("ki11321_sms_privacy", "36", "violation"),
    ("ki11321_sms_fair_trial", "31", "no_violation"),
    ("ki15920_trademark_property", "46", "no_violation"),
    ("ki15920_judicial_protection", "54", "no_violation"),
    ("ki27823_final_decision_enforcement", "31", "violation"),
    ("ki27823_property_possession", "46", "violation"),
    ("ki27823_equality", "24", "no_violation"),
):
    assessment = builder.HRA[f"assessment/{assessment_id}"]
    assert list(graph.objects(assessment, builder.HRA.underArticle)) == [
        builder.HRA[f"article/Kosovo/{article}"]]
    assert list(graph.objects(assessment, builder.HRA.meritsOutcome)) == [
        builder.HRA[f"outcome/{expected_outcome}"]]

for assessment_id, article in (("ki18025_detention_review", "29"),
                               ("ki18025_legal_remedy", "32")):
    assessment = builder.HRA[f"assessment/{assessment_id}"]
    assert list(graph.objects(assessment, builder.HRA.underArticle)) == [
        builder.HRA[f"article/Kosovo/{article}"]]
    assert list(graph.objects(assessment, builder.HRA.supportSpan)) == [
        builder.HRA["span/429769bbf81456c3f4c4a8be"]]

for assessment_id, article in (("ki13624_language_article5", "5"),
                               ("ki13624_language_article31", "31")):
    assessment = builder.HRA[f"assessment/{assessment_id}"]
    assert list(graph.objects(assessment, builder.HRA.underArticle)) == [
        builder.HRA[f"article/Kosovo/{article}"]]
    assert list(graph.objects(assessment, builder.HRA.supportSpan)) == [
        builder.HRA["span/8edc64ec81e8e3e22b84d31c"]]

rows = list(csv.DictReader((folder / "semantic_coverage.csv").open(encoding="utf-8", newline="")))
assert len(rows) == 46 and len({row["case_id"] for row in rows}) == 46
assert sum(int(row["semantic_assessments"]) for row in rows) == 8 + len(manual_rows)
assert sum(row["semantic_status"] == "unreviewed_no_semantic_claim" for row in rows) == 46 - len(reviewed_cases)
assert sum(row["semantic_status"] == "manual_source_checked_development" for row in rows) == len({r["case_id"] for r in manual_rows})
assert sum(int(row["citation_occurrences_out"]) for row in rows) == 25
assert sum(int(row["citation_occurrences_in"]) for row in rows) == 25
assert all(row["citation_status"] == "assistant_visual_check_provisional" for row in rows)
assert next(row for row in rows if row["case_id"] == "case_ki124_24")["semantic_assessments"] == "1"
assert not any(row["case_id"] == "case_ki124_24" and row["outcome"] == "no_violation"
               for row in manual_rows)

projection = nx.read_graphml(folder / "development_projection.graphml")
assert projection.is_directed()
assert len([1 for _, attrs in projection.nodes(data=True) if attrs.get("kind") == "judgment"]) == 46
assert not any(attrs.get("kind") == "constitution" for _, attrs in projection.nodes(data=True))
assert len([1 for _, _, attrs in projection.edges(data=True) if attrs["relation"] == "cites"]) == 25
assert len([1 for _, _, attrs in projection.edges(data=True) if attrs["relation"] != "cites"]) == 40 + 5 * len(manual_rows)

altered = json.loads(seed_bytes)
altered["assessments"][0]["outcome"] = "no_violation"
try:
    builder.checked_seed(json.dumps(altered).encode("utf-8"), build, manifest_hash)
except RuntimeError as error:
    assert "differs from verified" in str(error)
else:
    raise AssertionError("Edited semantic outcome was admitted")

print(json.dumps({"indexed_documents": 66, "graph_judgments": 46, "graph_constitutions": 0,
                  "semantic_assessments": 8 + len(manual_rows),
                  "reviewed_semantic_assertions": 40 + 5 * len(manual_rows),
                  "provisional_citation_occurrences": 25,
                  "unreviewed_judgments": 46 - len(reviewed_cases), "shacl_conforms": True,
                  "tampered_seed_rejected": True}, indent=2))
