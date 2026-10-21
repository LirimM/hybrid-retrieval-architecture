"""Check query cue labels without making answer-quality claims."""
from __future__ import annotations

import json
import re
from collections import Counter

from candidate_pipeline import HERE

CASE_ID = re.compile(r"\bKI\s*\d{1,3}\s*/\s*\d{2}\b", re.IGNORECASE)
SPLITS = ("pilot_question_drafts.json", "development_question_drafts.json")


def check() -> dict:
    counts: Counter[str] = Counter()
    total = 0
    for filename in SPLITS:
        rows = json.loads((HERE / "benchmark" / filename).read_text(encoding="utf-8"))["questions"]
        for row in rows:
            total += 1
            question = row["question"]
            style = row.get("query_style")
            if row["track"] == "kosovo":
                expected = "explicit_case_id" if CASE_ID.search(question) else "fact_described"
                if style != expected:
                    raise RuntimeError(f"Question cue label disagrees with prompt: {row['id']}")
                if style == "fact_described":
                    variant = row.get("explicit_case_query_variant")
                    if not isinstance(variant, str) or not CASE_ID.search(variant):
                        raise RuntimeError(f"Missing retained explicit-case variant: {row['id']}")
                    if not row["answerable"]:
                        raise RuntimeError(f"Unanswerable cue changed before adjudication: {row['id']}")
            elif style != "jurisdiction_named":
                raise RuntimeError(f"Comparative cue label missing: {row['id']}")
            counts[f"{row['track']}_{style}"] += 1
            if row["track"] == "kosovo" and row["answerable"]:
                counts[f"answerable_kosovo_{style}"] += 1
    if total != 40:
        raise RuntimeError("Question cue inventory is incomplete")
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
