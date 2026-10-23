"""Check that development graph expansion follows scoped assessments only."""
from __future__ import annotations

import json
import sqlite3

from candidate_pipeline import ART
from graph_retrieval import CandidateDevelopmentGraph


info = json.loads((ART / "build.json").read_text(encoding="utf-8"))
graph = CandidateDevelopmentGraph(info["corpus_hash"])
with sqlite3.connect(ART / "lookup.sqlite3") as db:
    chunk_ids = {row[0] for row in db.execute("SELECT id FROM chunks")}
by_id = {chunk_id: {"id": chunk_id} for chunk_id in chunk_ids}


def expand(question: str, seeds: list[str]) -> dict:
    result = graph.expand(question, seeds, chunk_ids, by_id)
    assert result["retrieval_policy"] == "candidate-assessment-issue-v2"
    assert all(item["id"] in chunk_ids for item in result["candidates"])
    return result


sms = expand("Did retroactive SMS access violate privacy, and did its use affect fair trial?",
             ["case_ki113_21"])
assert {x["case_id"] for x in sms["candidates"]} == {"case_ki113_21"}
assert {assessment for x in sms["candidates"] for assessment in x["assessments"]} == {
    "ki11321_sms_privacy", "ki11321_sms_fair_trial"}

opposite = expand("In KI159/25, what were the Article 31 lawful court and reasoned decision outcomes?",
                  ["case_ki159_25"])
assert {x["case_id"] for x in opposite["candidates"]} == {"case_ki159_25"}
assert {assessment for x in opposite["candidates"] for assessment in x["assessments"]} == {
    "ki15925_lawful_court", "ki15925_reasoned_decision"}

bounded = expand("What did the Court find under Article 31?", ["case_ki159_25"])
assert {x["case_id"] for x in bounded["candidates"]} == {"case_ki159_25"}
assert not any(path["match_type"] == "same_scoped_issue" for path in bounded["paths"])

comparison = expand("Compare the reasonable-time findings in KI04/24 and KI73/24.",
                    ["case_ki04_24", "case_ki73_24"])
assert {x["case_id"] for x in comparison["candidates"]} == {"case_ki04_24", "case_ki73_24"}

discovery = expand("Which other cases discuss reasonable time like KI04/24?", ["case_ki04_24"])
assert {x["case_id"] for x in discovery["candidates"]} == {
    "case_ki04_24", "case_ki64_23", "case_ki73_24"}
assert any(path["match_type"] == "same_scoped_issue" for path in discovery["paths"])
assert not any(x["case_id"] == "case_ki18_24" for x in discovery["candidates"])

license_reason = expand("Compare the uncompensated early licence revocation under Article 46",
                        ["case_ki185_21"])
assert {"89cc578426c11e74d3abb893", "761335591486c46313f28408",
        "50251e76828df2732c91a722"} <= {
            item["id"] for item in license_reason["candidates"]}

print(json.dumps({"graph_hash": graph.index["graph_hash"],
                  "retrieval_policy": graph.retrieval_policy,
                  "checks": ["opposite_findings_scoped", "same_case_two_issues",
                             "generic_article_no_expansion", "named_comparison_bounded",
                             "same_issue_discovery"]}, indent=2))
