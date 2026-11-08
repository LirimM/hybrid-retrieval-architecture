"""Prepare blinded pooled-relevance worksheets from the locked main final-test run."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from evaluation_core import BENCH, Gold, canonical, load, qualifications, sha
from prepare_answer_review_batch import REVIEW, load_final_bundle
from prepare_context_review_batch import protect_write

BATCH_ROOT = BENCH / "relevance_review_batches_v1"
BATCH_NUMBERS = ("01", "02", "03", "04")
ORDER_SEED = "pooled-relevance-v1"
CATEGORIES = ("direct factual", "linked case/provision", "attribution/outcome", "cross-case")
GUIDE = """# Pooled-relevance review instructions

Grade each saved passage against its question, independently of the other passages.
This implements the existing 0/1/2 pooled nDCG@10 rubric in
[evaluation supplement v1](../evaluation_supplement_v1.md). It adds no new metric,
changes no frozen gold, and does not replace the completed answer/context reviews.

| Grade | Meaning | Decision rule |
|---|---|---|
| 2 | Direct support | The passage directly establishes at least one concrete fact requested by the question, for the correct case/country, actor, procedural stage and outcome. It can faithfully quote the applicable provision. |
| 1 | Partial support | The passage provides useful but incomplete evidence or relevant background/general principles; it does not directly establish a complete requested fact on its own. Explain the missing link. |
| 0 | Irrelevant | The passage does not help answer this question. A shared article number, legal term or case citation alone is insufficient. |

Grade 2 does not require an entire multi-fact answer or both sides of a comparison.
A passage can directly support one requested fact while other passages are needed
for the rest. This differs from complete-context sufficiency and AllEvidence@3000.
Judge the passage itself: do not combine two passages to promote either one's grade.
Irrelevant text alongside genuine direct support does not by itself cancel grade 2.

Use the question's approved facts, qualifications and R references to understand
the target. Grade the exact P passage shown, not the R reference or the full PDF.
The R excerpts are not an exhaustive list of relevant evidence: an alternative
passage may also deserve 2. Mere overlap with an R excerpt does not automatically
earn 2. An applicant allegation or an issue for assessment is not a Court finding;
an actually quoted statutory rule can support a question about that rule. Distinguish
a general legal principle from its application to the target case. A correct legal
rule in another case can be useful background without establishing the target outcome.

Only the 64 answerable final-test questions have native ranking pools. The 16
negative questions and no-retrieval system have no nDCG review here. Pilot,
development, repeats and controls remain separate. Pools are the deduplicated
union of the three retrieval systems' reranked top ten for each question, not
their final packed contexts and not exhaustive corpus relevance. Rank, system,
retrieval score and generated answers are hidden; displayed passage order is
deterministically shuffled. Identical text under different saved passage IDs
remains separate if the native pool retains it. Grade the same passage again
when paired with a different question; relevance is question-specific.

Fill only Grade and Reason in the batch worksheet. Enter exactly 0, 1 or 2 with
a short substantive reason for each row. Use pending plus a note if uncertain;
do not guess. For 2, name the fact supported; for 1, identify what is useful and
what is missing; for 0, identify the wrong topic/case/country or absent connection.
Do not enter reviewer names or dates. Preserve every passage alias and question
heading. The original template and reading files remain intact; return a completed
copy for reconciliation and approval before import.

An unjudged pool remains unscored; pending is not grade 0. An all-zero complete
pool has no ideal gain and nDCG is N/A. The evaluator uses gain 2^grade - 1 and
discount log2(rank + 1), with the same pool's ideal ranking for all three retrieval
systems. These grades affect ranking quality, not generated-answer correctness.
"""


def verify_pools(gold, bundle, packets, labels, private):
    """Check native pool membership/text against the locked reranked top tens."""
    if (private["bundle_hash"] != sha(canonical(bundle)) or
            private["inventory_hash"] != gold.manifest["inventory_hash"]):
        raise ValueError("Relevance packets belong to different frozen runs/gold")
    pools, counts = defaultdict(dict), Counter()
    for record in bundle["records"]:
        qid, run = record["question_id"], record["run"]
        q = gold.questions[qid]
        if q["split"] != "final_test":
            raise ValueError("Final-test relevance review cannot mix splits")
        if not q["answerable"] or run["system"] == "A":
            continue
        if run["system"] not in {"B", "C", "D"} or run["question"] != q["question"]:
            raise ValueError("Unexpected retrieval system or question")
        counts[qid, run["system"]] += 1
        trace = run["evidence_trace"]
        ranking = trace["stages"]["reranked_candidates"][:10]
        if len(set(ranking)) != len(ranking):
            raise ValueError("Duplicate reranked passage")
        for pid in ranking:
            passage = trace["passages"][pid]
            if passage["id"] != pid or (pid in pools[qid] and pools[qid][pid] != passage):
                raise ValueError("Conflicting passage identity")
            pools[qid][pid] = passage
    expected = {qid for qid, q in gold.questions.items()
                if q["split"] == "final_test" and q["answerable"]}
    if any(counts[qid, system] != 1 for qid in expected for system in "BCD"):
        raise ValueError("Expected one main-run ranking per retrieval system/question")
    packet_map = {}
    for packet in packets:
        qid = packet["question_id"]
        if qid in packet_map or qid not in expected:
            raise ValueError("Duplicate or unexpected relevance question")
        if packet["question"] != gold.questions[qid]["question"]:
            raise ValueError("Relevance question changed")
        passages = {p["id"]: p for p in packet["passages"]}
        if len(passages) != len(packet["passages"]) or passages != pools[qid]:
            raise ValueError("Pooled passages differ from the saved top-ten union")
        for passage in passages.values():
            gold.span(passage, require_text=True)
        row = labels[qid]
        if (private["pool_hashes"][qid] != sha(canonical(passages)) or
                row["pool_hash"] != private["pool_hashes"][qid] or row["origin"] != "human" or
                set(row["grades"]) != set(passages) or
                set(private["pooled_passages"][qid]) != set(passages)):
            raise ValueError("Pool identity or grade inventory changed")
        for value in row["grades"].values():
            grade = value["grade"]
            if grade is not None and (type(grade) is not int or grade not in (0, 1, 2) or
                                      not value["reason"].strip()):
                raise ValueError("Invalid existing relevance judgment")
        packet_map[qid] = packet
    if (set(packet_map) != expected or set(labels) != expected or
            set(private["pooled_passages"]) != expected or set(private["pool_hashes"]) != expected):
        raise ValueError("Relevance question population changed")
    return packet_map


def load_inputs():
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    bundle = load_final_bundle(gold)
    packets = load(REVIEW / "relevance_packets.json")
    labels = load(REVIEW / "relevance_labels.json")
    private = load(REVIEW / "mapping_private.json")
    packet_map = verify_pools(gold, bundle, packets, labels, private)
    if len(packet_map) != 64 or sum(len(p["passages"]) for p in packets) != 1037:
        raise ValueError("Expected the locked 64-question / 1,037-passage final-test pool")
    inputs = {"bundle_hash": private["bundle_hash"], "inventory_hash": gold.manifest["inventory_hash"],
              "scoring_units_hash": gold.units_hash,
              "relevance_packets_sha256": sha((REVIEW / "relevance_packets.json").read_bytes()),
              "guide_sha256": sha(GUIDE.encode())}
    return gold, packet_map, labels, inputs


def partitions(gold, qids):
    """Four balanced packs; metadata/hash order only, independent of outcomes."""
    groups = {number: [] for number in BATCH_NUMBERS}
    buckets = [("Kosovo answerable", category, offset) for offset, category in enumerate(CATEGORIES)]
    buckets += [("Constitution answerable", "single-country", 0),
                ("Constitution answerable", "two-country", 2)]
    for track, category, offset in buckets:
        selected = [qid for qid in qids if (gold.questions[qid]["track"],
                                            gold.questions[qid]["category"]) == (track, category)]
        selected.sort(key=lambda qid: sha(f"{ORDER_SEED}:question:{qid}".encode()))
        for index, qid in enumerate(selected):
            groups[BATCH_NUMBERS[(index + offset) % 4]].append(qid)
    assigned = [qid for group in groups.values() for qid in group]
    if len(assigned) != len(set(assigned)) or set(assigned) != set(qids):
        raise ValueError("Batch partition lost or duplicated a question")
    for group in groups.values():
        group.sort(key=lambda qid: (gold.questions[qid]["track"],
                                   gold.questions[qid]["category"], qid))
        if len(group) != 16 or Counter(gold.questions[qid]["track"] for qid in group) != {
                "Kosovo answerable": 13, "Constitution answerable": 3}:
            raise ValueError("Expected 16 questions, 13 Kosovo and three constitution items, per batch")
    return groups


def batch_manifest(gold, packets, inputs, number):
    result = {"schema": "blinded_pooled_relevance_batch_v1", "batch_id": f"batch_{number}",
              "split": "final_test", "run": "main", "order_seed": ORDER_SEED,
              **inputs, "questions": {}, "passages": {}}
    for index, qid in enumerate(partitions(gold, packets)[number], 1):
        packet = packets[qid]
        pool = {p["id"]: p for p in packet["passages"]}
        ordered = sorted(pool, key=lambda pid: sha(f"{ORDER_SEED}:{qid}:{pid}".encode()))
        result["questions"][qid] = {"number": index, "question_hash": sha(canonical(gold.questions[qid])),
                                    "pool_hash": sha(canonical(pool)), "passage_count": len(pool)}
        for position, pid in enumerate(ordered, 1):
            p = pool[pid]
            result["passages"][f"{index:02d}.P{position:02d}"] = {
                "question_id": qid, "passage_id": pid,
                **{k: p[k] for k in ("doc_id", "start", "end", "page", "text_sha256")}}
    return result


def quote(lines, value):
    lines.extend("> " + line if line else ">" for line in value.splitlines())
    lines.append("")


def render_batch(gold, packets, manifest):
    number = manifest["batch_id"].removeprefix("batch_")
    worksheet = [f"# Pooled-relevance decisions · Batch {number}", "",
                 "Use [handoff.md](handoff.md). Edit only Grade and Reason; retain aliases and headings.", ""]
    parts = {}
    for qid, item in manifest["questions"].items():
        index = item["number"]
        q = gold.questions[qid]
        part_name = f"passages_part_{(index - 1) // 4 + 1:02d}.md"
        lines = parts.setdefault(part_name, [])
        lines += [f"# Question {index:02d} · {qid}", "", q["question"], "",
                  "## Approved targets", ""]
        lines += [f"- **{a['fact_id']}** {a['text']}" for a in gold.atoms(q)]
        lines += [f"- **{key}** {value}" for key, value in qualifications(q).items()]
        lines += ["", "A 2 can support one requested fact; it need not supply this entire list.", "",
                  "## Frozen reference excerpts", "",
                  "These define the target. Grade the P passage itself, including valid alternatives outside these excerpts.", ""]
        seen = set()
        ref = 0
        for group in q["complete_evidence_sets"]:
            for span in group["spans"]:
                key = (span["doc_id"], span["start"], span["end"])
                if key in seen:
                    continue
                seen.add(key)
                ref += 1
                pages = ", ".join(map(str, span["pdf_pages"]))
                lines += [f"### R{ref} · {span['doc_id']} · PDF p. {pages}", ""]
                quote(lines, gold.span(span))
        worksheet += [f"## Question {index:02d} · {qid}", "",
                      f"Read [{part_name}]({part_name}#question-{index:02d}--{qid.lower()}).", "",
                      "| Passage | Grade | Reason |", "|---|---|---|"]
        by_id = {p["id"]: p for p in packets[qid]["passages"]}
        lines += ["## Passages to grade", ""]
        for alias, entry in manifest["passages"].items():
            if entry["question_id"] != qid:
                continue
            p = by_id[entry["passage_id"]]
            lines += [f"### Passage {alias}", "",
                      f"Source: **{p['doc_id']} · PDF p. {p['page']}**. Normalized characters [{p['start']}, {p['end']}).", ""]
            quote(lines, p["text"])
            worksheet.append(f"| {alias} | pending |  |")
        worksheet.append("")
    total = len(manifest["passages"])
    handoff = [f"# Pooled-relevance review · Batch {number}", "",
               f"This batch has **16 answerable questions and {total} passages** (13 Kosovo and three constitution questions).", "",
               "1. Read the shared [review guide](../review_guide.md).",
               "2. Fill [worksheet.md](worksheet.md): one grade and short reason per passage.",
               "3. Use the matching numbered question and P alias in these reading parts:", ""]
    for part in range(1, 5):
        handoff.append(f"- [Questions {(part - 1) * 4 + 1:02d}–{part * 4:02d}](passages_part_{part:02d}.md)")
    handoff += ["", "**Labels:** 2 = direct support for at least one requested fact; 1 = useful partial/background support; 0 = irrelevant. Leave genuine uncertainty pending with a note. Grade each passage on its own, not the combined set. No answer, claim or citation labels are needed here.", "",
                "Return a completed worksheet copy. It will be checked and reconciled before approval/import. The manifest is a technical binding record and needs no manual editing.", "",
                f'Return prompt: “Double-check my completed pooled-relevance Batch {number} worksheet and flag any changes for approval.”', ""]
    return {"worksheet.md": "\n".join(worksheet), "handoff.md": "\n".join(handoff),
            **{name: "\n".join(lines) + "\n" for name, lines in parts.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=(*BATCH_NUMBERS, "all"), default="all")
    args = parser.parse_args()
    gold, packets, _, inputs = load_inputs()
    BATCH_ROOT.mkdir(parents=True, exist_ok=True)
    protect_write(BATCH_ROOT / "review_guide.md", GUIDE)
    workload = []
    for number in BATCH_NUMBERS:
        manifest = batch_manifest(gold, packets, inputs, number)
        workload.append({"batch": number, "questions": len(manifest["questions"]),
                         "passages": len(manifest["passages"])})
        if args.batch not in {"all", number}:
            continue
        batch = BATCH_ROOT / manifest["batch_id"]
        batch.mkdir(parents=True, exist_ok=True)
        for name, content in render_batch(gold, packets, manifest).items():
            protect_write(batch / name, content)
        protect_write(batch / "batch_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        print(f"Prepared pooled-relevance Batch {number}: 16 questions, {len(manifest['passages'])} passages.")
    protect_write(BATCH_ROOT / "workload.json", json.dumps({"schema": "pooled_relevance_workload_v1",
                  **inputs, "questions": 64, "passages": 1037, "batches": workload}, indent=2) + "\n")


if __name__ == "__main__":
    main()
