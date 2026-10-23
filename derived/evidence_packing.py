"""Pack candidate graph assessment evidence before ranked background spans."""
from __future__ import annotations

from pipeline import TOKEN

POLICY = "candidate-assessment-bundles-v1"


def pack_ranked(candidates: list[dict], max_spans: int = 8,
                max_tokens: int = 3000) -> tuple[list[dict], int]:
    evidence, used = [], 0
    for item in candidates:
        tokens = len(TOKEN.findall(item["text"]))
        if len(evidence) >= max_spans:
            break
        if used + tokens > max_tokens:
            continue
        used += tokens
        evidence.append(item)
    return evidence, used


def pack_assessment_bundles(candidates: list[dict], bundles: list[dict],
                            by_id: dict[str, dict], comparative: bool,
                            max_spans: int = 8,
                            max_tokens: int = 3000) -> tuple[list[dict], int, list[str]]:
    """Reserve complete support groups for the reranker's leading judgment(s).

    Case selection uses reranked results, while support membership comes only from
    the development graph. No question ID, gold span, or expected answer is used.
    """
    if not bundles:
        evidence, used = pack_ranked(candidates, max_spans, max_tokens)
        return evidence, used, []
    cases_with_bundles = {row["case_id"] for row in bundles}
    selected_cases = []
    for item in candidates:
        case_id = item["doc_id"]
        if case_id in cases_with_bundles and case_id not in selected_cases:
            selected_cases.append(case_id)
            if len(selected_cases) == (2 if comparative else 1):
                break
    if not selected_cases or (comparative and len(selected_cases) < 2):
        evidence, used = pack_ranked(candidates, max_spans, max_tokens)
        return evidence, used, []

    selected, used, seen = [], 0, set()
    selected_assessments = []
    for case_id in selected_cases:
        local = [row for row in bundles if row["case_id"] == case_id]
        local.sort(key=lambda row: (-row["score"], row["assessment"]))
        for row in local[:1 if comparative else 3]:
            items = [by_id[chunk_id] for chunk_id in row["support_chunks"]
                     if chunk_id in by_id and chunk_id not in seen]
            tokens = sum(len(TOKEN.findall(item["text"])) for item in items)
            if len(selected) + len(items) > max_spans or used + tokens > max_tokens:
                continue
            selected.extend(items)
            seen.update(item["id"] for item in items)
            used += tokens
            selected_assessments.append(row["assessment"])

    if not selected_assessments:
        evidence, used = pack_ranked(candidates, max_spans, max_tokens)
        return evidence, used, []

    for item in candidates:
        if len(selected) >= max_spans:
            break
        if item["id"] in seen or item["doc_id"] not in selected_cases:
            continue
        tokens = len(TOKEN.findall(item["text"]))
        if used + tokens > max_tokens:
            continue
        selected.append(item)
        seen.add(item["id"])
        used += tokens
    return selected, used, selected_assessments
