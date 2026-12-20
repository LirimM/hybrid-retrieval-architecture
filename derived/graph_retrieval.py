"""Bounded two-hop expansion over the reviewed pilot projection."""
from __future__ import annotations

import json
import re
from pathlib import Path

import networkx as nx
from rdflib import Graph, URIRef

from pipeline import ART

BASE = "https://example.org/hybrid-retrieval/"
CASE = re.compile(r"\bKI\s*0*(\d{1,3})\s*[/\-]\s*(\d{2})\b", re.I)
ARTICLE = re.compile(r"\bArticle\s+(\d{1,3}[A-Za-z]?)\b", re.I)


class PilotGraph:
    def __init__(self, corpus_hash: str):
        folder = ART / "graph"
        self.index = json.loads((folder / "graph_index.json").read_text(encoding="utf-8"))
        if self.index["corpus_hash"] != corpus_hash or not self.index["shacl_conforms"]:
            raise RuntimeError("Graph and vector corpus versions are incompatible")
        self.graph = nx.read_graphml(folder / "pilot_projection.graphml")

    def expand(self, question: str, seed_doc_ids: list[str], eligible_ids: set[str],
               by_id: dict, limit: int = 20) -> dict:
        seeds = set()
        for doc_id in seed_doc_ids:
            node = BASE + "case/" + doc_id
            if node in self.graph: seeds.add(node)
        for number, year in CASE.findall(question):
            node = BASE + f"case/case_ki{int(number):02d}_{year}"
            if node in self.graph: seeds.add(node)
        for article in ARTICLE.findall(question):
            node = BASE + "article/Kosovo/" + article
            if node in self.graph: seeds.add(node)
        if not seeds:
            return {"candidates": [], "paths": [], "seed_nodes": [],
                    "graph_hash": self.index["graph_hash"]}
        bounded = set(seeds)
        frontier = set(seeds)
        for _ in range(2):
            next_frontier = set()
            for node in sorted(frontier):
                for neighbour in sorted(self.graph.neighbors(node))[:20]:
                    if len(bounded) >= 200: break
                    if neighbour not in bounded:
                        next_frontier.add(neighbour)
                        bounded.add(neighbour)
            frontier = next_frontier
        subgraph = self.graph.subgraph(bounded)
        personal = {n: (1.0 / len(seeds) if n in seeds else 0.0) for n in subgraph}
        scores = nx.pagerank(subgraph, alpha=0.85, personalization=personal)
        by_chunk = {}
        paths = []
        for row in self.index["assessments"]:
            case_node = BASE + "case/" + row["case_id"]
            cid = row["support"]["chunk_id"]
            if case_node not in bounded or cid not in eligible_ids or cid not in by_id:
                continue
            entry = by_chunk.setdefault(cid, {"id": cid, "score": scores.get(case_node, 0.0),
                                              "assessments": [], "case_id": row["case_id"]})
            entry["assessments"].append(row["id"])
            nearest = min((nx.shortest_path(subgraph, seed, case_node) for seed in seeds
                           if nx.has_path(subgraph, seed, case_node)), key=len, default=[])
            paths.append({"assessment": row["id"], "nodes": nearest,
                          "support_chunk": cid})
        candidates = sorted(by_chunk.values(), key=lambda x: (-x["score"], x["id"]))
        return {"candidates": candidates[:limit], "paths": paths,
                "seed_nodes": sorted(seeds), "graph_hash": self.index["graph_hash"]}


class CandidateDevelopmentGraph(PilotGraph):
    """Opt-in, assessment-scoped retrieval over the provisional candidate graph."""

    retrieval_policy = "candidate-assessment-issue-v2"

    def __init__(self, corpus_hash: str, *, folder: Path | None = None,
                 expected_status: str = "development_only_candidate_system_d_disabled",
                 rdf_name: str = "development_graph.ttl",
                 projection_name: str = "development_projection.graphml"):
        folder = folder or ART / "candidate" / "development_graph"
        self.index = json.loads((folder / "graph_index.json").read_text(encoding="utf-8"))
        if (self.index.get("corpus_hash") != corpus_hash or
                self.index.get("status") != expected_status or
                self.index.get("shacl_conforms") is not True):
            raise RuntimeError("Candidate graph is incompatible or unvalidated")
        directed = nx.read_graphml(folder / projection_name)
        cases = {}
        assessments = {}
        for source, target, data in directed.edges(data=True):
            if data.get("relation") == "hasAssessment":
                case_id = source.removeprefix(BASE + "case/")
                assessment_id = target.removeprefix(BASE + "assessment/")
                if not source.startswith(BASE + "case/") or not target.startswith(BASE + "assessment/"):
                    raise RuntimeError("Malformed case-assessment relation")
                row = assessments.setdefault(assessment_id, {"id": assessment_id,
                    "case_id": case_id, "support_chunks": []})
                if row["case_id"] != case_id:
                    raise RuntimeError("Assessment belongs to multiple cases")
                cases.setdefault(case_id, []).append(row)
                if data.get("support_chunk"):
                    row["support_chunks"].append(data["support_chunk"])
        relations = {"hasRight": "right", "hasIssue": "issue",
                     "underArticle": "article", "meritsOutcome": "outcome"}
        for source, target, data in directed.edges(data=True):
            field = relations.get(data.get("relation"))
            if field is None:
                continue  # Citations are provisional and do not drive retrieval.
            assessment_id = source.removeprefix(BASE + "assessment/")
            if not source.startswith(BASE + "assessment/") or assessment_id not in assessments:
                raise RuntimeError("Concept relation has no assessment")
            row = assessments[assessment_id]
            if field in row and row[field] != target.rsplit("/", 1)[-1]:
                raise RuntimeError("Assessment has multiple values for one relation")
            row[field] = target.rsplit("/", 1)[-1]
            if data.get("support_chunk"):
                row["support_chunks"].append(data["support_chunk"])
        rdf = Graph().parse(folder / rdf_name, format="turtle")
        for row in assessments.values():
            support_uris = list(rdf.objects(URIRef(BASE + "assessment/" + row["id"]),
                                            URIRef(BASE + "supportSpan")))
            if any(not str(span).startswith(BASE + "span/") for span in support_uris):
                raise RuntimeError(f"Malformed RDF support span: {row['id']}")
            linked = sorted(str(span).removeprefix(BASE + "span/") for span in support_uris)
            if not linked or not set(row["support_chunks"]) <= set(linked):
                raise RuntimeError(f"Projection and RDF supports differ: {row['id']}")
            row["support_chunks"].extend(linked)
            if not all(row.get(key) for key in (*relations.values(), "support_chunks")):
                raise RuntimeError(f"Incomplete assessment projection: {row['id']}")
            row["support_chunks"] = list(dict.fromkeys(row["support_chunks"]))
        self.cases = cases
        self.by_issue = {}
        for row in assessments.values():
            self.by_issue.setdefault((row["right"], row["issue"], row["article"]), []).append(row)
        self.rdf = rdf
        self.projection = directed

    @staticmethod
    def _terms(value: str) -> set[str]:
        stop = {"a", "an", "and", "article", "both", "case", "cases", "court", "did",
                "do", "does", "for", "from", "how", "in", "is", "its", "judgment",
                "kosovo", "of", "on", "or", "the", "their", "to", "under", "was",
                "were", "what", "which", "with", "violation", "violated"}
        aliases = {"licence": "license", "lawful": "law"}
        return {aliases.get(word, word)
                for word in re.findall(r"[a-z0-9]+", value.lower()) if word not in stop}

    def expand(self, question: str, seed_doc_ids: list[str], eligible_ids: set[str],
               by_id: dict, limit: int = 20) -> dict:
        if limit < 1:
            return {"candidates": [], "paths": [], "seed_nodes": [],
                    "graph_hash": self.index["graph_hash"],
                    "retrieval_policy": self.retrieval_policy}
        explicit = [f"case_ki{int(n):02d}_{year}" for n, year in CASE.findall(question)]
        seeds = list(dict.fromkeys([*explicit, *seed_doc_ids]))
        seeds = [case_id for case_id in seeds if case_id in self.cases][:4]
        terms = self._terms(question)
        articles = {number.lower() for number in ARTICLE.findall(question)}
        ranked = []
        for seed_rank, case_id in enumerate(seeds):
            local = []
            for row in self.cases[case_id]:
                issue_overlap = len(terms & self._terms(row["issue"]))
                right_overlap = len(terms & self._terms(row["right"]))
                score = (4.0 / (1 + seed_rank) + 3.0 * issue_overlap + right_overlap +
                         (2.0 if row["article"].lower() in articles else 0.0))
                local.append((score, row, "seed"))
            local.sort(key=lambda item: (-item[0], item[1]["id"]))
            ranked.extend(local[:3])
        # Cross-case expansion requires the same right, issue, and article.
        # Shared Article 31 or a citation alone never expands the candidate set.
        linked = {}
        comparison = bool(re.search(r"\b(compare|comparison|versus|vs\.?|between|similar|different|other cases|which cases)\b", question, re.I))
        if comparison and len(set(explicit)) < 2:
            for score, row, _ in ranked:
                if not terms & self._terms(row["issue"]):
                    continue
                for other in self.by_issue[(row["right"], row["issue"], row["article"])]:
                    if other["case_id"] in seeds:
                        continue
                    link_score = 0.45 * score
                    prior = linked.get(other["id"])
                    if prior is None or link_score > prior[0]:
                        linked[other["id"]] = (link_score, other, row)
        ranked.extend((score, row, origin) for score, row, origin in linked.values())
        ranked.sort(key=lambda item: (-item[0], item[1]["case_id"], item[1]["id"]))
        candidates = {}
        paths = []
        bundles = []
        for score, row, origin in ranked:
            usable = [chunk for chunk in row["support_chunks"]
                      if chunk in eligible_ids and chunk in by_id]
            if not usable or len(candidates) >= limit and not all(c in candidates for c in usable):
                continue
            new_chunks = [chunk for chunk in usable if chunk not in candidates]
            if len(candidates) + len(new_chunks) > limit:
                continue  # Keep an assessment's issue and outcome evidence together.
            bundles.append({"assessment": row["id"], "case_id": row["case_id"],
                            "score": score, "support_chunks": usable})
            for chunk in usable:
                item = candidates.setdefault(chunk, {"id": chunk, "score": score,
                    "assessments": [], "case_id": row["case_id"]})
                item["score"] = max(item["score"], score)
                if row["id"] not in item["assessments"]:
                    item["assessments"].append(row["id"])
                route = ([BASE + "case/" + row["case_id"], BASE + "assessment/" + row["id"]]
                         if origin == "seed" else
                         [BASE + "case/" + origin["case_id"],
                          BASE + "assessment/" + origin["id"],
                          BASE + "issue/" + row["issue"],
                          BASE + "assessment/" + row["id"],
                          BASE + "case/" + row["case_id"]])
                paths.append({"assessment": row["id"], "nodes": route,
                              "support_chunk": chunk,
                              "match_type": "seed" if origin == "seed" else "same_scoped_issue"})
        ordered = sorted(candidates.values(), key=lambda item: (-item["score"], item["id"]))
        return {"candidates": ordered, "paths": paths, "assessment_bundles": bundles,
                "seed_nodes": [BASE + "case/" + case_id for case_id in seeds],
                "graph_hash": self.index["graph_hash"],
                "retrieval_policy": self.retrieval_policy}


class CandidateReviewedGraph(CandidateDevelopmentGraph):
    """Full-corpus System D; refuses stale or edited author-reviewed artifacts."""

    def __init__(self, corpus_hash: str):
        from candidate_pipeline import HERE, sha
        from promote_reviewed_graph import canonical_rdf_hash, projection_hash

        folder = ART / "candidate" / "reviewed_graph"
        super().__init__(corpus_hash, folder=folder,
                         expected_status="author_reviewed_candidate_system_d_ready",
                         rdf_name="reviewed_graph.ttl",
                         projection_name="reviewed_projection.graphml")
        freeze = (HERE / "review" / "reviewed_graph_freeze.json").read_bytes()
        files = {
            "review_ledger_sha256": HERE / "review/graph_review_decisions.csv",
            "review_input_sha256": HERE / "review/review_inputs/graph_findings_author_review_2026-10-31.csv",
            "coverage_sha256": HERE / "review/reviewed_graph_coverage.json",
            "reconciliation_sha256": HERE / "review/ki11321_citation_reconciliation.md",
            "reviewed_ontology_sha256": HERE / "reviewed_graph_ontology.ttl",
            "reviewed_shapes_sha256": HERE / "reviewed_graph_shapes.ttl",
        }
        mismatches = [key for key, path in files.items() if self.index[key] != sha(path.read_bytes())]
        if self.index != json.loads(freeze):
            mismatches.append("reviewed_graph_freeze.json")
        if self.index["development_graph_hash"] != json.loads((ART / "candidate" /
                "development_graph/graph_index.json").read_text(encoding="utf-8"))["graph_hash"]:
            mismatches.append("development_graph_hash")
        if canonical_rdf_hash(self.rdf) != self.index["rdf_triples_sha256"]:
            mismatches.append("rdf_triples_sha256")
        if projection_hash(self.projection) != self.index["projection_sha256"]:
            mismatches.append("projection_sha256")
        if mismatches:
            raise RuntimeError("Reviewed candidate graph differs from its frozen review or content: " +
                               ", ".join(mismatches))
