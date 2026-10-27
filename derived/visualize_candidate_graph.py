"""Build an offline, read-only view of the validated candidate development graph."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import json
import webbrowser

import networkx as nx

import build_candidate_graph as builder
from candidate_pipeline import ART, HERE, ROOT, sha

TEMPLATE = HERE / "graph_viewer_template.html"
OUTPUT = builder.OUT / "view.html"
BASE = str(builder.HRA)


def graph_payload(index: dict) -> dict:
    graph_path = builder.OUT / "development_projection.graphml"
    graph = nx.read_graphml(graph_path)
    manifest = {row["id"]: row for row in json.loads(
        (ART / "source_manifest.json").read_text(encoding="utf-8"))}
    seed = json.loads(builder.SEED.read_text(encoding="utf-8"))["assessments"]
    manual, _ = builder.manual_semantics.load()
    assessments = {row["id"]: row for row in [*seed, *manual]}
    coverage = {row["case_id"]: row for row in csv.DictReader(
        (builder.OUT / "semantic_coverage.csv").open(encoding="utf-8", newline=""))}
    citation_index = json.loads((builder.citations.OUT / "citation_index.json").read_text(encoding="utf-8"))
    citations = defaultdict(list)
    with builder.citations.LEADS.open(encoding="utf-8", newline="") as stream:
        citation_contexts = {
            (row["path"], int(row["page"]), int(row["start"]), row["target_case_id"]): row["context"]
            for row in csv.DictReader(stream)
        }
    for occurrence in citation_index["occurrences"]:
        key = (occurrence["source_doc_id"], occurrence["target_doc_id"],
               occurrence["support_chunk_id"])
        citations[key].append(occurrence)

    document_nodes = sum(attrs.get("kind") in {"judgment", "constitution"}
                         for _, attrs in graph.nodes(data=True))
    assessment_nodes = sum(uri.startswith(BASE + "assessment/") for uri in graph.nodes)
    if (document_nodes != index["judgments"] + index["constitutions"] or
            assessment_nodes != index["semantic_assessments"] or
            graph.number_of_edges() != index["semantic_assertions"] +
            index["court_citation_occurrences"]):
        raise RuntimeError("Unexpected projection size; review the graph before exporting")
    nodes = []
    for uri, attrs in graph.nodes(data=True):
        kind = attrs.get("kind") or uri.removeprefix(BASE).split("/", 1)[0]
        token = uri.removeprefix(BASE).split("/", 1)[-1]
        detail = {}
        if kind in {"judgment", "constitution"}:
            source = manifest[attrs["document_id"]]
            label = (source["case_ids"][0] if kind == "judgment" and source["case_ids"]
                     else source.get("jurisdiction", token))
            detail = {"source_path": source["path"], "source_sha256": source["sha256"],
                      "source_url": (ROOT / source["path"]).as_uri()}
            if kind == "judgment":
                detail.update({"semantic_status": coverage[source["id"]]["semantic_status"],
                               "semantic_assessments": int(coverage[source["id"]]["semantic_assessments"])})
        elif kind == "assessment":
            row = assessments[token]
            label = f"Article {row['article']} · {row['issue'].replace('_', ' ')}"
            support = row["candidate_support"]
            additional = row.get("additional_supports", [])
            pdf_url = (ROOT / row["source_path"]).as_uri()
            if "quote" in row:
                evidence = [{"page": row["page"], "role": "court finding",
                             "quote": row["quote"], "source_url": pdf_url + f"#page={row['page']}"}]
                evidence.extend({"page": item["page"], "role": item["role"].replace("_", " "),
                                 "quote": item["quote"], "source_url": pdf_url + f"#page={item['page']}"}
                                for item in row.get("context_supports", []))
            else:
                evidence = [{"page": row["page"], "role": "pilot source anchor",
                             "quote": row["anchor"], "source_url": pdf_url + f"#page={row['page']}"}]
            detail = {"case_id": row["case_id"], "article": row["article"],
                      "right": row["right"], "issue": row["issue"],
                      "outcome": row["outcome"], "qualification": row["qualification"],
                      "reviewer": row.get("reviewer", "pilot seed"),
                      "source_path": row["source_path"],
                      "evidence": evidence,
                      "supports": [{"page": item["page"], "chunk_id": item["chunk_id"],
                                    "source_url": (ROOT / row["source_path"]).as_uri() +
                                                  f"#page={item['page']}"}
                                   for item in [support, *additional]]}
        else:
            label = token.replace("_", " ")
        nodes.append({"id": uri, "kind": kind, "label": label, "detail": detail})

    edges = []
    for source, target, attrs in graph.edges(data=True):
        relation = attrs["relation"]
        detail = {"support_chunk_id": attrs["support_chunk"], "status": attrs["status"]}
        if relation == "cites":
            source_id = source.removeprefix(BASE + "case/")
            target_id = target.removeprefix(BASE + "case/")
            matches = citations[(source_id, target_id, attrs["support_chunk"])]
            if not matches:
                raise RuntimeError("Citation edge has no reviewed occurrence")
            detail["pages"] = sorted({item["page"] for item in matches})
            detail["source_url"] = (ROOT / manifest[source_id]["path"]).as_uri() + \
                                   f"#page={matches[0]['page']}"
            detail["occurrences"] = []
            for item in matches:
                key = (item["source_path"], item["page"], item["start"], item["target_case_id"])
                context = citation_contexts.get(key)
                if context is None:
                    raise RuntimeError(f"Citation context missing: {key}")
                detail["occurrences"].append({"page": item["page"], "context": context,
                                               "source_url": (ROOT / item["source_path"]).as_uri() +
                                                             f"#page={item['page']}"})
        edges.append({"source": source, "target": target, "relation": relation,
                      "detail": detail})
    return {"scope": index["scope"], "status": index["status"],
            "graph_hash": index["graph_hash"], "corpus_hash": index["corpus_hash"],
            "counts": {"nodes": len(nodes), "edges": len(edges),
                       "assessments": index["semantic_assessments"],
                       "reviewed_judgments": index["semantic_reviewed_judgments"],
                       "unreviewed_judgments": index["semantic_unreviewed_judgments"]},
            "nodes": nodes, "edges": edges}


def render() -> str:
    # This rechecks source hashes, intake spans, citation attribution, and SHACL.
    index = builder.build_graph()
    payload = graph_payload(index)
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    serialized = serialized.replace("<", "\\u003c").replace(">", "\\u003e")
    html = TEMPLATE.read_text(encoding="utf-8")
    if "__GRAPH_DATA__" not in html:
        raise RuntimeError("Viewer template has no data placeholder")
    return html.replace("__GRAPH_DATA__", serialized)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open", action="store_true", help="open the generated HTML in the default browser")
    parser.add_argument("--check", action="store_true", help="verify the existing HTML matches current inputs")
    args = parser.parse_args()
    html = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != html:
            raise SystemExit("Graph viewer is missing or stale; regenerate it")
        print(f"Graph viewer matches current validated graph: {OUTPUT}")
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html, encoding="utf-8")
    print(json.dumps({"viewer": str(OUTPUT), "sha256": sha(OUTPUT.read_bytes()),
                      "offline": True, "read_only": True}, indent=2))
    if args.open:
        webbrowser.open(OUTPUT.as_uri())


if __name__ == "__main__":
    main()
