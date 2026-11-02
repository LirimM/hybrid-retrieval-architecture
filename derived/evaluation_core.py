"""Deterministic benchmark metrics. Semantic labels are supplied, never inferred."""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "derived/benchmark"
TOKEN = re.compile(r"\w+|[^\w\s]", re.UNICODE)
VERSION = "benchmark_evaluator_v1"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_hash(value, key):
    if sha(canonical({k: v for k, v in value.items() if k != key})) != value[key]:
        raise ValueError(f"Invalid {key}")


class Gold:
    def __init__(self, bench=BENCH, root=ROOT, units_path=None):
        self.root = root
        self.manifest = load(bench / "benchmark_gold_120_manifest.json")
        verify_hash(self.manifest, "inventory_hash")
        self.questions, self.docs, self.texts = {}, {}, {}
        for artifact in self.manifest["gold_artifacts"]:
            gold = load(bench / artifact["file"])
            verify_hash(gold, "gold_hash")
            if gold["gold_hash"] != artifact["gold_hash"] or gold["corpus_hash"] != self.manifest["corpus_hash"]:
                raise ValueError("Gold snapshot differs from combined inventory")
            for q in gold["questions"]:
                if q["question_id"] in self.questions:
                    raise ValueError("Duplicate gold question")
                self.questions[q["question_id"]] = q
            for doc in gold["source_documents"]:
                if doc["id"] in self.docs and self.docs[doc["id"]] != doc:
                    raise ValueError("Gold source identities differ")
                self.docs[doc["id"]] = doc
        for split, ids in self.manifest["question_ids_by_split"].items():
            if set(ids) != {k for k, q in self.questions.items() if q["split"] == split}:
                raise ValueError("Gold split membership differs")
        self.units = {}
        self.units_hash = None
        if units_path:
            units = load(units_path)
            verify_hash(units, "units_hash")
            if units["inventory_hash"] != self.manifest["inventory_hash"] or units["status"] != "author_approved":
                raise ValueError("Scoring units are not approved for this inventory")
            self.units_hash = units["units_hash"]
            for qid, row in units["questions"].items():
                if qid not in self.questions or self.questions[qid]["split"] != "final_test":
                    raise ValueError("Scoring sidecar may only supply final-test fact units")
                if row["question_hash"] != sha(canonical(self.questions[qid])) or not row["atomic_facts"]:
                    raise ValueError("Scoring units differ from reference")
                self.units[qid] = row["atomic_facts"]

    def text(self, doc_id):
        if doc_id not in self.texts:
            doc = self.docs[doc_id]
            path = self.root / doc["canonical_text_path"]
            if sha(path.read_bytes()) != doc["canonical_text_sha256"]:
                raise ValueError(f"Adjusted source changed: {doc_id}")
            text = path.read_text(encoding="utf-8")
            if sha(text.encode()) != doc["normalized_text_sha256"]:
                raise ValueError(f"Normalized source changed: {doc_id}")
            self.texts[doc_id] = text
        return self.texts[doc_id]

    def span(self, row, require_text=False):
        text = self.text(row["doc_id"])
        start, end = row["start"], row["end"]
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
            raise ValueError("Invalid source interval")
        quote = text[start:end]
        if require_text and row.get("text") != quote:
            raise ValueError("Supplied passage is not the recorded source interval")
        for key in ("text_sha256", "quote_sha256"):
            if key in row and row[key] != sha(quote.encode()):
                raise ValueError("Passage hash differs")
        return quote

    def atoms(self, q):
        atoms = q.get("atomic_facts", self.units.get(q["question_id"]))
        if not q["answerable"]:
            return []
        if atoms is None:
            return None
        if not atoms or any(a.get("mandatory") is not True or not a.get("text") for a in atoms):
            raise ValueError("Expected nonempty mandatory scoring units")
        if len({a["fact_id"] for a in atoms}) != len(atoms):
            raise ValueError("Duplicate fact unit")
        return atoms


def qualifications(q):
    items = q["required_qualifications"]
    if isinstance(items, str):
        items = [items] if items else []
    return {f"Q{i}": text for i, text in enumerate(items, 1)}


def merged_intervals(spans):
    by_doc = defaultdict(list)
    for span in spans:
        by_doc[span["doc_id"]].append((span["start"], span["end"]))
    merged = {}
    for doc, intervals in by_doc.items():
        groups = []
        for start, end in sorted(intervals):
            if groups and start <= groups[-1][1]:
                groups[-1] = (groups[-1][0], max(end, groups[-1][1]))
            else:
                groups.append((start, end))
        merged[doc] = groups
    return merged


def evidence_score(q, spans):
    if not q["answerable"]:
        return None
    coverage = merged_intervals(spans)
    sets = []
    for group in q["complete_evidence_sets"]:
        hits = [any(a <= s["start"] and b >= s["end"] for a, b in coverage.get(s["doc_id"], []))
                for s in group["spans"]]
        if not hits:
            raise ValueError("Empty complete evidence set")
        sets.append({"set_id": group["set_id"], "covered": sum(hits), "required": len(hits),
                     "recall": sum(hits) / len(hits), "complete": all(hits)})
    if not sets:
        raise ValueError("Answerable question has no evidence sets")
    return {"all_evidence": int(any(s["complete"] for s in sets)),
            "span_recall": max(s["recall"] for s in sets), "sets": sets}


def validate_run(gold, record):
    q = gold.questions[record["question_id"]]
    run = record["run"]
    if run["system"] not in "ABCD" or len(run["system"]) != 1 or run["question"] != q["question"]:
        raise ValueError("Run question or system differs from gold")
    if run["corpus_hash"] != gold.manifest["corpus_hash"]:
        raise ValueError("Run uses another corpus")
    trace = run["evidence_trace"]
    if trace["schema"] != "evidence_trace_v1":
        raise ValueError("Unknown evidence trace")
    stages, passages = trace["stages"], trace["passages"]
    for key, p in passages.items():
        if key != p["id"]:
            raise ValueError("Passage ID mismatch")
        gold.span(p, require_text=True)
    for ids in stages.values():
        if len(ids) != len(set(ids)) or any(key not in passages for key in ids):
            raise ValueError("Invalid trace stage IDs")
    final = [passages[key] for key in stages["final_context"]]
    if stages["final_context"] != [e["id"] for e in run["evidence"]]:
        raise ValueError("Final trace differs from supplied evidence")
    used = sum(len(TOKEN.findall(p["text"])) for p in final)
    if len(final) > 8 or used > 3000 or used != run["evidence_token_estimate"]:
        raise ValueError("Evidence budget/count mismatch")
    if run["system"] == "A" and any(stages.values()):
        raise ValueError("System A must not receive retrieved context")
    if record.get("provenance") != "historical_reconstruction" and run["system"] != "A":
        if not {"retrieval_pool", "fusion_candidates", "reranked_candidates", "packing_candidates"} <= stages.keys():
            raise ValueError("Native trace lacks evidence stages")
        pool = set(stages["retrieval_pool"])
        if any(not set(stages[name]) <= pool for name in
               ("fusion_candidates", "reranked_candidates", "packing_candidates", "final_context")):
            raise ValueError("Evidence stage contains untraced retrieval")
    return q, run


def mechanical(gold, record):
    q, run = validate_run(gold, record)
    trace = run["evidence_trace"]
    stages, passages = trace["stages"], trace["passages"]
    applicable = run["system"] != "A" and q["answerable"]
    scores = {name: evidence_score(q, [passages[k] for k in ids])
              for name, ids in stages.items()} if applicable else {}
    ranked = stages.get("reranked_candidates")
    recalls = {f"recall_at_{k}": evidence_score(q, [passages[i] for i in ranked[:k]])["span_recall"]
               if applicable and ranked is not None else None for k in (5, 10, 20)}
    final = scores.get("final_context")
    failure = "not_applicable"
    if applicable:
        if final["all_evidence"]:
            failure = "complete_annotated_context"
        elif "retrieval_pool" not in scores:
            failure = "unknown_historical_stages"
        elif not scores["retrieval_pool"]["all_evidence"]:
            failure = "annotated_evidence_absent_from_retrieval_pool"
        elif not scores["fusion_candidates"]["all_evidence"]:
            failure = "annotated_evidence_lost_before_reranking"
        else:
            failure = "annotated_evidence_lost_in_selection_or_packing"
    return {"question_id": q["question_id"], "split": q["split"], "system": run["system"],
            "category": q["category"], "query_style": q["query_style"], "answerable": q["answerable"],
            "provenance": record.get("provenance", "native_trace"),
            "all_evidence_at_3000": final["all_evidence"] if final else None,
            "final_span_recall": final["span_recall"] if final else None,
            **recalls, "stages": scores, "evidence_failure_observation": failure,
            "api_total_latency_seconds": run.get("total_latency_seconds"),
            "client_latency_seconds": record.get("client_latency_seconds"),
            "generation_latency_seconds": run.get("latency_seconds"),
            "evidence_token_estimate": run["evidence_token_estimate"]}


def binding(gold, record):
    payload = {"inventory": gold.manifest["inventory_hash"], "record": record}
    if gold.units_hash is not None:
        payload["scoring_units_hash"] = gold.units_hash
    return sha(canonical(payload))


def require_labels(rows, expected, allowed):
    if set(rows) != set(expected):
        raise ValueError("Missing, extra, or changed annotation units")
    for row in rows.values():
        if row["label"] not in allowed or not row.get("reason", "").strip():
            raise ValueError("Unresolved semantic label or missing rationale")


def harmonic(p, r):
    return 2 * p * r / (p + r) if p + r else 0.0


def emitted_citations(run):
    raw = run.get("raw_citations", run.get("citations", []))
    labels = [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else []
    return list(dict.fromkeys(labels + re.findall(r"\bE\d+\b", run["answer"])))


def semantic(gold, record, review=None, context=None):
    q, run = validate_run(gold, record)
    atoms = gold.atoms(q)
    result = {"answer_review_status": "pending", "context_review_status": "pending" if q["answerable"] and run["system"] != "A" else "not_applicable",
              "context_sufficient": None, "strict_answer_success": None, "fact_recall": None,
              "factual_precision": None, "fact_f1": None, "correct_abstention": None,
              "false_abstention": None, "faithfulness": None, "unsupported_claim_rate": None,
              "context_unsupported_claim_rate": None, "answer_has_unsupported_claim": None,
              "citation_precision": None, "citation_coverage": None, "grounded_answer_success": None,
              "incorrect_claim_rate": None, "counts": None}
    for annotation in (review, context):
        if annotation and annotation.get("status") not in {"pending", "complete", "not_applicable", "awaiting_approved_fact_units"}:
            raise ValueError("Unknown annotation status")
    evidence = {f"E{i}": p for i, p in enumerate(run["evidence_trace"]["stages"]["final_context"], 1)}
    if context and context["status"] == "complete":
        if not q["answerable"] or run["system"] == "A" or atoms is None:
            raise ValueError("Context sufficiency requires answerable RAG and approved atoms")
        _review_binding(gold, record, context)
        require_labels(context["facts"], [a["fact_id"] for a in atoms], {"supported", "unsupported"})
        require_labels(context["qualifications"], qualifications(q), {"supported", "not_required", "unsupported"})
        for item in list(context["facts"].values()) + list(context["qualifications"].values()):
            refs = item.get("evidence_labels", [])
            if any(ref not in evidence for ref in refs) or (item["label"] == "supported" and not refs):
                raise ValueError("Context judgment lacks actual supplied supporting passages")
        result["context_sufficient"] = int(all(x["label"] != "unsupported" for x in
                                               list(context["facts"].values()) + list(context["qualifications"].values())))
        result["context_review_status"] = "complete"
    if not review or review["status"] != "complete":
        return result
    _review_binding(gold, record, review)
    if atoms is None:
        raise ValueError("Final-test atomic units require the separately approved sidecar")
    require_labels(review["facts"], [a["fact_id"] for a in atoms], {"correct", "missing", "contradicted"})
    require_labels(review["qualifications"], qualifications(q), {"satisfied", "violated"})
    if review.get("claim_inventory_complete") is not True:
        raise ValueError("All material claims in answer prose must be inventoried")
    claims = review["claims"]
    if len({c["claim_id"] for c in claims}) != len(claims):
        raise ValueError("Duplicate material claim")
    correct = unsupported = grounded = cited_claims = supported_citations = citation_count = 0
    accounted_citations = set()
    raw_citations = emitted_citations(run)
    for claim in claims:
        if (not claim.get("answer_quote") or claim["answer_quote"] not in run["answer"] or
                not claim.get("reason") or not claim.get("text")):
            raise ValueError("Claim must identify text in the actual answer and explain its labels")
        if claim["correctness"] not in {"correct", "incorrect", "not_established"}:
            raise ValueError("Unresolved source-correctness label")
        refs = claim.get("source_spans", [])
        if claim["correctness"] == "correct" and not refs:
            raise ValueError("Correct claim needs source references")
        for ref in refs:
            gold.span(ref)
        correct += claim["correctness"] == "correct"
        unsupported += claim["correctness"] == "not_established"
        allowed = {"not_applicable"} if run["system"] == "A" else {"supported", "unsupported"}
        if claim["grounding"] not in allowed:
            raise ValueError("Unresolved context-grounding label")
        context_refs = claim.get("evidence_labels", [])
        if any(ref not in evidence for ref in context_refs) or (claim["grounding"] == "supported" and not context_refs):
            raise ValueError("Grounding needs actual supplied evidence")
        grounded += claim["grounding"] == "supported"
        has_support = False
        seen_groups = set()
        for citation in claim.get("citation_groups", []):
            labels = citation["labels"]
            if (not labels or any(not isinstance(label, str) for label in labels) or len(set(labels)) != len(labels) or
                    any(label not in raw_citations for label in labels) or
                    citation["support"] not in {"supported", "unsupported"} or not citation.get("reason")):
                raise ValueError("Citation group must represent an emitted citation and a completed judgment")
            key = tuple(sorted(labels))
            if key in seen_groups:
                raise ValueError("Duplicate claim-citation group")
            seen_groups.add(key)
            accounted_citations.update(labels)
            supported = citation["support"] == "supported"
            if supported and any(label not in evidence for label in labels):
                raise ValueError("Invalid citation cannot support a claim")
            citation_count += 1
            supported_citations += supported
            has_support |= supported
        cited_claims += has_support
    if run["system"] != "A":
        for citation in review.get("unassigned_citations", []):
            label = citation["label"]
            if not isinstance(label, str) or label not in raw_citations or label in accounted_citations or not citation.get("reason"):
                raise ValueError("Invalid unassigned citation annotation")
            accounted_citations.add(label)
            citation_count += 1
        emitted_labels = {label for label in raw_citations if isinstance(label, str)}
        if accounted_citations != emitted_labels:
            raise ValueError("Every emitted citation must be assigned or marked unsupported/unassigned")
    if run["system"] == "A" and citation_count:
        raise ValueError("System A citation scores are not applicable")
    behavior = review["answer_behavior"]
    if behavior not in {"answered", "abstained", "mixed"}:
        raise ValueError("Read answer behavior explicitly; API boolean is not a judgment")
    fact_correct = sum(v["label"] == "correct" for v in review["facts"].values())
    if q["answerable"] and fact_correct and not correct:
        raise ValueError("Correct facts require at least one correct material answer claim")
    qualification_ok = all(v["label"] == "satisfied" for v in review["qualifications"].values())
    precision = correct / len(claims) if claims else 0.0
    recall = fact_correct / len(atoms) if atoms else None
    strict = int(fact_correct == len(atoms) and qualification_ok and bool(claims) and
                 correct == len(claims) and behavior == "answered" and not run.get("generation_parse_error", False))
    if not q["answerable"]:
        if review.get("negative_scope") not in {"correct", "incorrect"}:
            raise ValueError("Negative response needs corpus-scope adjudication")
        result["correct_abstention"] = int(behavior == "abstained" and review["negative_scope"] == "correct"
                                           and qualification_ok and correct == len(claims))
    result.update(answer_review_status="complete", strict_answer_success=strict if q["answerable"] else None,
                  fact_recall=recall, factual_precision=precision if q["answerable"] else None,
                  fact_f1=harmonic(precision, recall) if recall is not None else None,
                  false_abstention=int(behavior != "answered") if q["answerable"] else None,
                  faithfulness=grounded / len(claims) if claims and run["system"] != "A" else None,
                  unsupported_claim_rate=unsupported / len(claims) if claims else None,
                  context_unsupported_claim_rate=1 - grounded / len(claims) if claims and run["system"] != "A" else None,
                  grounded_answer_success=int(strict and grounded == len(claims)) if q["answerable"] and run["system"] != "A" else None,
                  incorrect_claim_rate=(len(claims) - correct - unsupported) / len(claims) if claims else None,
                  answer_has_unsupported_claim=int(unsupported > 0),
                  citation_precision=supported_citations / citation_count if citation_count and run["system"] != "A" else None,
                  citation_coverage=cited_claims / len(claims) if claims and run["system"] != "A" else None,
                  counts={"required_facts": len(atoms), "correct_facts": fact_correct, "claims": len(claims),
                          "correct_claims": correct, "unsupported_claims": unsupported, "grounded_claims": grounded,
                          "incorrect_claims": len(claims) - correct - unsupported,
                          "citation_groups": citation_count, "supported_citation_groups": supported_citations,
                          "claims_with_supported_citation": cited_claims})
    return result


def _review_binding(gold, record, review):
    if review.get("binding") != binding(gold, record):
        raise ValueError("Judgment belongs to a different answer, question, trace, or gold version")
    if review.get("origin") != "human":
        raise ValueError("Automated suggestions cannot be imported as human-adjudicated scores")


def ndcg_at_10(ranking, pool, judgments):
    """Shared pooled relevance labels; incomplete pools remain unscored."""
    if len(set(ranking)) != len(ranking) or len(set(pool)) != len(pool):
        raise ValueError("Duplicate ranking/pool ID")
    if not set(ranking[:10]) <= set(pool):
        raise ValueError("Pool does not include the scored top ten")
    if any(key not in judgments or judgments[key] is None for key in pool):
        return None
    if any(type(judgments[key]) is not int or judgments[key] not in (0, 1, 2) for key in pool):
        raise ValueError("Invalid pooled relevance grade")
    dcg = lambda values: sum((2 ** value - 1) / math.log2(i + 2) for i, value in enumerate(values))
    ideal = dcg(sorted([judgments[key] for key in pool], reverse=True)[:10])
    return dcg([judgments[key] for key in ranking[:10]]) / ideal if ideal else None


def percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * fraction
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def aggregate(rows):
    result = {}
    metrics = ("all_evidence_at_3000", "final_span_recall", "recall_at_5", "recall_at_10", "recall_at_20",
               "ndcg_at_10", "strict_answer_success", "fact_recall", "factual_precision", "fact_f1",
               "faithfulness", "context_sufficient", "unsupported_claim_rate", "context_unsupported_claim_rate",
               "answer_has_unsupported_claim", "citation_precision", "citation_coverage",
               "correct_abstention", "false_abstention", "grounded_answer_success", "incorrect_claim_rate")
    groups = defaultdict(list)
    for row in rows:
        groups[(row["split"], row["system"], "answerable" if row["answerable"] else "negative")].append(row)
    for key, group in sorted(groups.items()):
        summary = {"responses": len(group), "reviewed_answers": sum(r["answer_review_status"] == "complete" for r in group)}
        for metric in metrics:
            values = [r[metric] for r in group if r.get(metric) is not None]
            summary[metric] = {"macro": mean(values) if values else None, "n_scored": len(values)}
        scored = [r["counts"] for r in group if r.get("counts") is not None]
        totals = {k: sum(c[k] for c in scored) for k in scored[0]} if scored else {}
        p = totals.get("correct_claims", 0) / totals["claims"] if totals.get("claims") else 0
        r = totals.get("correct_facts", 0) / totals["required_facts"] if totals.get("required_facts") else 0
        summary["micro_answer"] = {"n_scored": len(scored), "counts": totals,
                                   "precision": p if scored and key[2] == "answerable" else None,
                                   "recall": r if scored and key[2] == "answerable" else None,
                                   "f1": harmonic(p, r) if scored and key[2] == "answerable" else None}
        ratio = lambda num, den: totals[num] / totals[den] if totals.get(den) else None
        summary["micro_claims"] = {
            "unsupported_claim_rate": ratio("unsupported_claims", "claims"),
            "incorrect_claim_rate": ratio("incorrect_claims", "claims"),
            "faithfulness": ratio("grounded_claims", "claims") if key[1] != "A" else None,
            "citation_precision": ratio("supported_citation_groups", "citation_groups") if key[1] != "A" else None,
            "citation_coverage": ratio("claims_with_supported_citation", "claims") if key[1] != "A" else None}
        for field in ("api_total_latency_seconds", "client_latency_seconds", "generation_latency_seconds"):
            values = [r[field] for r in group if r.get(field) is not None]
            summary[field] = {"n": len(values), "p50": percentile(values, .5), "p95": percentile(values, .95)}
        result["/".join(key)] = summary
    return result


def paired_bootstrap(pairs, cluster_key="family", resamples=5000, seed=20261031):
    if not pairs:
        return None
    groups = defaultdict(list)
    for p in pairs:
        groups[p[cluster_key]].append(p)
    keys = sorted(groups)
    rng = random.Random(seed)
    differences = []
    for _ in range(resamples):
        sample = [p for _ in keys for p in groups[rng.choice(keys)]]
        differences.append(mean(p["D"] - p["C"] for p in sample))
    return {"n_questions": len(pairs), "n_clusters": len(keys), "seed": seed, "resamples": resamples,
            "C": mean(p["C"] for p in pairs), "D": mean(p["D"] for p in pairs),
            "difference_percentage_points": 100 * mean(p["D"] - p["C"] for p in pairs),
            "ci95_percentage_points": [100 * percentile(differences, x) for x in (.025, .975)] if len(keys) > 1 else None,
            "wins": sum(p["D"] > p["C"] for p in pairs), "losses": sum(p["D"] < p["C"] for p in pairs),
            "ties": sum(p["D"] == p["C"] for p in pairs)}
