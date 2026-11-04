"""Reconstruct indexes in a NEW directory; frozen sources/indexes are read-only inputs."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import time
from pathlib import Path

from evaluation_core import ROOT, Gold, canonical, load, sha
from performance_measurements import MemoryMonitor
from run_experiment import file_hash

SOURCE = ROOT / "derived/artifacts/candidate"
BUILDS = SOURCE / "research_builds"


def new_directory(name):
    if not name or Path(name).name != name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in name):
        raise ValueError("Use a simple new build name")
    target = (BUILDS / name).resolve()
    if not target.is_relative_to(BUILDS.resolve()) or target.exists():
        raise ValueError("Construction profiling requires a new isolated build directory")
    target.mkdir(parents=True)
    return target


def profile(name):
    import bm25s
    import chromadb
    import networkx as nx
    import numpy as np
    from rdflib import Graph
    from pyshacl import validate
    from promote_reviewed_graph import canonical_rdf_hash, projection_hash

    gold = Gold(); info = load(SOURCE / "build.json")
    index = load(SOURCE / "reviewed_graph/graph_index.json")
    paths = [SOURCE / f for f in ("lookup.sqlite3", "exact_vectors.npz", "build.json", "source_manifest.json",
             "reviewed_graph/reviewed_graph.ttl", "reviewed_graph/reviewed_projection.graphml", "reviewed_graph/graph_index.json")]
    before_hashes = {str(p.relative_to(ROOT)): file_hash(p) for p in paths}
    folder = new_directory(name)
    results = {"schema": "isolated_construction_profile_v1", "corpus_hash": info["corpus_hash"], "graph_hash": index["graph_hash"],
               "input_hashes": before_hashes, "output_directory": str(folder.relative_to(ROOT)), "stages": {},
               "code_sha256": {name: file_hash(ROOT / "derived" / name) for name in
                   ("profile_index_construction.py", "performance_measurements.py", "promote_reviewed_graph.py")},
               "embedding_generation_seconds": None, "pdf_extraction_seconds": None,
               "manual_curation_minutes": None,
               "limitations": ["Measured reconstruction from approved chunks, cached embeddings and approved RDF; not the historical end-to-end corpus/semantic annotation build.",
                   "OS page cache retained. No source/index deletion or overwrite. Memory is a sampled process working set, not GPU memory.",
                   "Original extraction, embedding-generation and human effort times were not recorded; missing costs are null, never zero."]}
    with MemoryMonitor([os.getpid()]) as memory:
        start = time.perf_counter()
        db = sqlite3.connect(f"file:{(SOURCE / 'lookup.sqlite3').as_posix()}?mode=ro", uri=True)
        rows = db.execute("SELECT c.id,c.doc_id,c.page,c.start,c.end,c.text,d.jurisdiction,d.version FROM chunks c JOIN documents d ON c.doc_id=d.id ORDER BY c.id").fetchall()
        db.close()
        by_id = {r[0]: r for r in rows}
        vectors = np.load(SOURCE / "exact_vectors.npz")
        ids = [str(cid) for cid in vectors["ids"]]
        matrix = vectors["vectors"]
        if len(rows) != info["chunks"] or set(ids) != set(by_id) or matrix.shape != (len(ids), 768):
            raise ValueError("Frozen chunk/vector identities differ")
        results["stages"]["frozen_input_load_seconds"] = time.perf_counter() - start

        start = time.perf_counter()
        bm25 = bm25s.BM25()
        bm25.index(bm25s.tokenize([r[5] for r in rows], show_progress=False))
        bm25.save(str(folder / "bm25"))
        results["stages"]["bm25_tokenize_index_save_seconds"] = time.perf_counter() - start

        start = time.perf_counter()
        client = chromadb.PersistentClient(path=str(folder / "chroma"))
        config = {"hnsw": {"space": "cosine", "max_neighbors": 16, "ef_construction": 200, "ef_search": 100}}
        collection = client.create_collection("isolated_frozen_vectors", embedding_function=None,
            metadata={"corpus_hash": info["corpus_hash"], "model_digest": info["model_digest"]}, configuration=config)
        for offset in range(0, len(ids), 256):
            batch = ids[offset:offset+256]
            source_rows = [by_id[cid] for cid in batch]
            collection.add(ids=batch, embeddings=matrix[offset:offset+len(batch)].tolist(),
                documents=[r[5] for r in source_rows], metadatas=[{"doc_id": r[1], "page": r[2], "start": r[3], "end": r[4],
                    "jurisdiction": r[6], "version": r[7]} for r in source_rows])
        results["stages"]["chroma_create_insert_seconds"] = time.perf_counter() - start
        results["chroma_configuration"] = config
        stored = collection.get(include=["embeddings"])
        mapped = {cid: vector for cid, vector in zip(stored["ids"], stored["embeddings"])}
        if len(mapped) != len(ids) or any(not np.allclose(mapped[cid], matrix[i], atol=1e-7) for i, cid in enumerate(ids)):
            raise ValueError("Isolated Chroma differs from pinned vectors")
        results["validated_vectors"] = len(mapped)

        start = time.perf_counter()
        source_graph = Graph().parse(SOURCE / "reviewed_graph/reviewed_graph.ttl", format="turtle")
        projection = nx.read_graphml(SOURCE / "reviewed_graph/reviewed_projection.graphml")
        results["stages"]["approved_graph_parse_seconds"] = time.perf_counter() - start
        start = time.perf_counter()
        rebuilt = Graph()
        for triple in sorted(source_graph, key=lambda t: tuple(map(str, t))):
            rebuilt.add(triple)
        materialized = projection.__class__()
        materialized.add_nodes_from(projection.nodes(data=True))
        materialized.add_edges_from(projection.edges(data=True))
        rebuilt.serialize(folder / "reviewed_graph.ttl", format="turtle")
        nx.write_graphml(materialized, folder / "reviewed_projection.graphml")
        results["stages"]["graph_materialize_serialize_seconds"] = time.perf_counter() - start
        start = time.perf_counter()
        conforms, _, _ = validate(rebuilt, shacl_graph=Graph().parse(ROOT / "derived/reviewed_graph_shapes.ttl", format="turtle"), inference="none")
        if not conforms or canonical_rdf_hash(rebuilt) != index["rdf_triples_sha256"] or projection_hash(materialized) != index["projection_sha256"]:
            raise ValueError("Isolated graph differs from approved frozen graph")
        results["stages"]["graph_shacl_hash_validation_seconds"] = time.perf_counter() - start
        results.update(graph_nodes=materialized.number_of_nodes(), graph_edges=materialized.number_of_edges(), shacl_conforms=True)
    results["memory"] = memory.summary()
    if before_hashes != {str(p.relative_to(ROOT)): file_hash(p) for p in paths}:
        raise ValueError("Frozen input bytes changed during construction profile")
    results["profile_hash"] = sha(canonical(results))
    (folder / "profile.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    profile(parser.parse_args().name)
