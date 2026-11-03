"""Prevent cross-country article-number collisions without using gold filters."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import search_api as api


class ArticleScopeTests(unittest.TestCase):
    def test_scope_requires_one_explicit_country_or_request_filter(self):
        countries = {"Finland", "Germany", "Albania"}
        self.assertEqual(api.named_article_jurisdiction("FINLAND Section 21", countries), "Finland")
        self.assertIsNone(api.named_article_jurisdiction("Section 21", countries))
        self.assertIsNone(api.named_article_jurisdiction("Finland and Germany Section 21", countries))
        self.assertIsNone(api.named_article_jurisdiction("Finland Section 21", countries, "Germany"))
        self.assertEqual(api.named_article_jurisdiction("Section 21", countries, "Germany"), "Germany")
        self.assertIsNone(api.named_article_jurisdiction("Finlandish Section 21", countries))

    def test_all_country_collision_orders_preserve_only_the_requested_country(self):
        # Deliberately place eight other-country article chunks ahead of Finland.
        items = [{"id": f"other{i}", "doc_id": "constitution_albania", "page": i, "start": i * 20,
                  "end": i * 20 + 8, "text": "Fixture.", "path": "source.pdf", "source_location": "p.1",
                  "kind": "constitution", "label": "section_21", "jurisdiction": "Albania"}
                 for i in range(8)]
        items += [{**items[0], "id": "finland", "doc_id": "constitution_finland", "jurisdiction": "Finland"}]
        ids = [x["id"] for x in items]
        search = {"results": items, "stage_ids": {stage: ids for stage in
                  ("retrieval_pool", "fusion_candidates", "reranked_candidates")}, "reranker_status": "fixture"}
        state = {"info": {"corpus_hash": "fixture", "collection": "fixture", "extraction": "fixture"},
                 "items": items, "by_id": {x["id"]: x for x in items}, "graph": None,
                 "runtime_fingerprint": {"fixture": "fixture"}, "lock": {"generator": {"name": "fixture", "digest": "fixture"}}}
        def generate(path, payload=None):
            if path == "/api/tags": return {"models": [{"name": "fixture", "digest": "fixture"}]}
            return {"response": json.dumps({"answer": "Fixture", "abstained": False, "citations": []})}
        with tempfile.TemporaryDirectory() as temp, patch.object(api, "ART", Path(temp)), patch.object(api, "state", state), patch.object(api, "search", return_value=search), patch.object(api, "api", side_effect=generate):
            for question, jurisdiction in (("What does Finland Section 21 provide?", "Finland"),
                                            ("What does Albania Section 21 provide?", "Albania")):
                run = api.answer(api.AnswerRequest(question=question, system="C"))
                self.assertEqual(run["named_article_jurisdiction"], jurisdiction)
                self.assertEqual({state["by_id"][e["id"]]["jurisdiction"] for e in run["evidence"]}, {jurisdiction})
            for question in ("What does Section 21 provide?", "What do Finland and Albania Section 21 provide?"):
                run = api.answer(api.AnswerRequest(question=question, system="C"))
                self.assertEqual(run["evidence_policy"], "ranked")
                self.assertIsNone(run["named_article_jurisdiction"])


if __name__ == "__main__":
    unittest.main()
