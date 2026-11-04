"""Prespecified retrieval controls. Never modifies the reviewed graph or its index."""
from __future__ import annotations

import re

import bm25s
import networkx as nx

from evidence_packing import pack_ranked, pack_assessment_bundles
from graph_retrieval import BASE, CASE
from pipeline import TOKEN

CONTROLS = ("bm25_only", "structure_citations", "no_citations", "flat_metadata", "gold_context")


def seeds(question, doc_ids, graph):
    explicit = [f"case_ki{int(n):02d}_{year}" for n, year in CASE.findall(question)]
    return [cid for cid in dict.fromkeys([*explicit, *doc_ids]) if cid in graph.cases][:4]


class ControlIndex:
    def __init__(self, graph):
        self.original = graph
        # Semantics stay in a flat row. No neighbour lookup or shared-issue join.
        self.rows = sorted((dict(row) for rows in graph.cases.values() for row in rows), key=lambda r: r["id"])
        self.metadata = bm25s.BM25()
        self.metadata.index(bm25s.tokenize([" ".join(str(r[k]).replace("_", " ") for k in
            ("case_id", "right", "issue", "article", "outcome")) for r in self.rows], show_progress=False))
        self.citations = nx.DiGraph()
        self.citations.add_nodes_from(graph.projection.nodes)
        self.citations.add_edges_from((u, v) for u, v, d in graph.projection.edges(data=True) if d.get("relation") == "cites")

    def expand(self, policy, question, seed_docs, eligible, by_id, limit=20):
        if policy == "no_citations":
            result = self.original.expand(question, seed_docs, eligible, by_id, limit)
            return {**result, "control_policy": policy,
                    "operational_equivalence": "D does not consume citation edges; its active expansion is unchanged."}
        selected = seeds(question, seed_docs, self.original)
        paths, ranked = [], []
        if policy == "flat_metadata":
            indices, scores = self.metadata.retrieve(bm25s.tokenize([question], show_progress=False), k=len(self.rows))
            compare = bool(re.search(r"\b(compare|comparison|versus|between|similar|different|other cases|which cases)\b", question, re.I))
            for idx, lexical in zip(indices[0], scores[0]):
                row = self.rows[int(idx)]
                if row["case_id"] not in selected and (not compare or lexical <= 0):
                    continue
                prior = 4 / (1 + selected.index(row["case_id"])) if row["case_id"] in selected else 0
                ranked.append((float(lexical) + prior, row))
        elif policy == "structure_citations":
            # One outgoing citation hop only. No Article-31 hub or semantic issue edge.
            cases = {cid: 1 / (1 + i) for i, cid in enumerate(selected)}
            for cid in selected:
                node = BASE + "case/" + cid
                for target in sorted(self.citations.successors(node)) if node in self.citations else []:
                    linked = target.removeprefix(BASE + "case/")
                    cases.setdefault(linked, .45 * cases[cid])
                    paths.append({"nodes": [node, target], "relation": "cites"})
            for cid, score in cases.items():
                for row in self.original.cases.get(cid, []):
                    ranked.append((score, row))
        else:
            raise ValueError("Unknown graph control")
        ranked.sort(key=lambda x: (-x[0], x[1]["id"]))
        candidates, bundles = {}, []
        for score, row in ranked:
            usable = [cid for cid in row["support_chunks"] if cid in eligible and cid in by_id]
            if not usable or len(set(candidates) | set(usable)) > limit:
                continue
            # Structure-only has supports but does not consult right/issue/article/outcome values.
            bundles.append({"assessment": row["id"], "case_id": row["case_id"], "score": score, "support_chunks": usable})
            for cid in usable:
                candidates.setdefault(cid, {"id": cid, "score": score, "case_id": row["case_id"]})
        return {"candidates": list(candidates.values()), "assessment_bundles": bundles, "paths": paths,
                "seed_nodes": [BASE + "case/" + cid for cid in selected],
                "graph_hash": self.original.index["graph_hash"], "control_policy": policy}


def fuse(baseline, expanded, by_id, rerank, question):
    ranks = {}
    for branch, ids in (("baseline", [x["id"] for x in baseline["results"]]),
                        ("control", [x["id"] for x in expanded["candidates"]])):
        for rank, cid in enumerate(ids, 1):
            item = ranks.setdefault(cid, {"score": 0., "methods": []})
            item["score"] += 1 / (60 + rank)
            item["methods"].append(branch)
    ordered = sorted(ranks, key=lambda cid: (-ranks[cid]["score"], cid))[:50]
    items, status = rerank(question, [{**by_id[cid], **ranks[cid]} for cid in ordered])
    stages = {"baseline_" + k: v for k, v in baseline["stage_ids"].items()}
    stages.update(graph_expansion=[x["id"] for x in expanded["candidates"]],
                  fusion_candidates=ordered, reranked_candidates=[x["id"] for x in items])
    stages["bundle_pool"] = list(dict.fromkeys(cid for b in expanded.get("assessment_bundles", []) for cid in b["support_chunks"]))
    stages["retrieval_pool"] = list(dict.fromkeys(baseline["stage_ids"]["retrieval_pool"] + stages["graph_expansion"] + stages["bundle_pool"]))
    return {"results": items, "stage_ids": stages, "reranker_status": status, **expanded}


def oracle_context(gold, q):
    """First eligible approved OR-set; no generated answer is consulted."""
    if not q["answerable"]:
        return {"status": "not_applicable_negative", "evidence": [], "tokens": 0, "set_id": None}
    for evidence_set in q["complete_evidence_sets"]:
        items = []
        for span in evidence_set["spans"]:
            text = gold.span(span)
            doc = gold.docs[span["doc_id"]]
            items.append({"id": f"oracle:{span['doc_id']}:{span['start']}:{span['end']}",
                "doc_id": span["doc_id"], "start": span["start"], "end": span["end"], "text": text,
                "path": doc["path"], "page": span.get("pdf_pages", [0])[0],
                "source_location": "PDF p." + ",".join(map(str, span.get("pdf_pages", [])))})
        tokens = sum(len(TOKEN.findall(x["text"])) for x in items)
        if len(items) <= 8 and tokens <= 3000:
            return {"status": "ready", "evidence": items, "tokens": tokens, "set_id": evidence_set["set_id"]}
    return {"status": "no_complete_set_fits_budget", "evidence": [], "tokens": 0, "set_id": None}


def pack_control(api, policy, question):
    api.query_embedding.cache_clear()
    api.state["reranker"].score_cache.clear()
    if policy == "bm25_only":
        retrieved = api.search(api.SearchRequest(query=question, mode="bm25", top_k=50, rerank=False))
        selected = []
        evidence, used = pack_ranked(retrieved["results"])
    else:
        baseline = api.search(api.SearchRequest(query=question, mode="hybrid", top_k=50, rerank=True))
        index = api.state.setdefault("control_index", ControlIndex(api.state["graph"])) if "control_index" not in api.state else api.state["control_index"]
        expanded = index.expand(policy, question, [x["doc_id"] for x in baseline["results"][:10]],
                                api.eligible_ids(None, None), api.state["by_id"])
        retrieved = fuse(baseline, expanded, api.state["by_id"], api.state["reranker"].rerank, question)
        candidates = retrieved["results"]
        # Match D's named-article shortcut and packer in every graph ablation.
        articles = {m.group(1).lower() for m in re.finditer(r"\b(?:Article|Art\.?|Section)\s+(\d+[A-Za-z]?)\b", question, re.I)}
        comparative = bool(re.search(r"\b(compare|versus|vs\.?|between|alongside|relation to)\b", question, re.I))
        country = api.named_article_jurisdiction(question, {x["jurisdiction"] for x in api.state["items"]})
        targeted = []
        if (len(articles) == 1 and country and not CASE.search(question) and not comparative and
            not re.search(r"\b(?:court|judgment|case|dispute|applicant|municipality|proceedings|claim|licen[cs]e)\b", question, re.I)):
            targeted = [x for x in candidates if x["kind"] == "constitution" and x["jurisdiction"] == country and
                        x["label"] in {p + next(iter(articles)) for p in ("article_", "art_", "section_")}]
        if targeted:
            candidates = sorted(targeted, key=lambda x: (x["doc_id"], x["page"], x["start"]))
            evidence, used = pack_ranked(candidates); selected = []
        else:
            evidence, used, selected = pack_assessment_bundles(candidates, retrieved.get("assessment_bundles", []), api.state["by_id"], comparative)
        retrieved["results"] = candidates
    retrieved["stage_ids"].update(packing_candidates=[x["id"] for x in retrieved["results"]], final_context=[x["id"] for x in evidence])
    return evidence, used, retrieved, selected
