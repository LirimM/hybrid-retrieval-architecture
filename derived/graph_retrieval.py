"""Bounded two-hop expansion over the reviewed pilot projection."""
from __future__ import annotations

import json
import re
from pathlib import Path

import networkx as nx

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
