"""Source-coordinate traces; recording them never changes retrieval order."""
from __future__ import annotations

import hashlib

SCHEMA = "evidence_trace_v1"


def capture(stages: dict[str, list[str]], by_id: dict[str, dict]) -> dict:
    passages = {}
    for ids in stages.values():
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate passage in a trace stage")
        for key in ids:
            item = by_id[key]
            passages[key] = {field: item[field] for field in
                             ("id", "doc_id", "start", "end", "text", "page")}
            passages[key]["text_sha256"] = hashlib.sha256(item["text"].encode()).hexdigest()
    return {"schema": SCHEMA, "stages": stages, "passages": passages}
