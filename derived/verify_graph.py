"""Check graph provenance and the legally important outcome distinctions."""
import itertools
import json
import sqlite3
from pathlib import Path

from rdflib import Graph

from pipeline import ART, HERE

folder = ART / "graph"
index = json.loads((folder / "graph_index.json").read_text(encoding="utf-8"))
build = json.loads((ART / "build.json").read_text(encoding="utf-8"))
assert index["corpus_hash"] == build["corpus_hash"]
assert index["shacl_conforms"] and index["reviewed_assertions"] == 40
db = sqlite3.connect(ART / "lookup.sqlite3")
for assessment in index["assessments"]:
    support = assessment["support"]
    row = db.execute("SELECT doc_id,page,start,end,text FROM chunks WHERE id=?",
                     (support["chunk_id"],)).fetchone()
    assert row == (support["doc_id"], support["page"], support["start"],
                   support["end"], support["text"])
    assert assessment["attribution"] == "court_finding"
    assert assessment["review_status"] == "source_checked"
by_id = {x["id"]: x for x in index["assessments"]}
assert by_id["ki106_review_competence"]["outcome"] == "no_violation"
assert by_id["ki11_chosen_counsel"]["outcome"] == "no_violation"
assert not any(x["case_id"] == "case_ki105_24" and x["article"] == "46"
               for x in index["assessments"])
assert {x["issue"] for x in index["assessments"] if x["case_id"] == "case_ki04_24"} == {
    "reasonable_time", "legal_certainty"}
inventory = json.loads((HERE / "audit" / "inventory.json").read_text(encoding="utf-8"))["records"]
mentions = {"case_" + Path(x["path"]).stem.lower().replace("-", "_"):
            set(x["case_ids_mentioned"]) for x in inventory if x["kind"] == "judgment"}
fair_cases = sorted({x["case_id"] for x in index["assessments"] if x["right"] == "fair_trial"})
pairs = list(itertools.combinations(fair_cases, 2))
for a, b in pairs:
    def canonical(doc_id):
        number, year = doc_id.removeprefix("case_ki").split("_")
        return f"KI{int(number):02d}/{year}"
    assert canonical(a) not in mentions[b] and canonical(b) not in mentions[a]
g = Graph().parse(folder / "pilot_semantic.ttl", format="turtle")
print(json.dumps({"assessments": len(index["assessments"]),
    "reviewed_assertions": index["reviewed_assertions"], "rdf_triples": len(g),
    "non_citing_pairs_with_shared_verified_fair_trial_right": len(pairs)}, indent=2))
