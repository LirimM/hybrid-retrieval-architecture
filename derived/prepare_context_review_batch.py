"""Prepare blinded final-test context review batches from saved packets."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from evaluation_core import BENCH, Gold, load, qualifications, sha


REVIEW = BENCH / "final_experiment_v1/reviews/main/final_test"
BATCH_ROOT = BENCH / "context_review_batches_v1"
BATCH_NUMBERS = ("01", "02", "03", "04", "05")
STRATA = (
    ("direct factual", "fact_described"),
    ("linked case/provision", "fact_described"),
    ("attribution/outcome", "explicit_case_id"),
    ("cross-case", "explicit_case_id"),
)


def choose_questions(gold, batch_number):
    # Choose from frozen question metadata only: fewest fact units, then question ID.
    previous_batches = BATCH_NUMBERS[:BATCH_NUMBERS.index(batch_number)]
    excluded = {q["question_id"] for number in previous_batches
                for q in load(BATCH_ROOT / f"batch_{number}/batch_manifest.json")["questions"]}
    track = "Constitution answerable" if batch_number == "05" else "Kosovo answerable"
    eligible = [q for q in gold.questions.values()
                if q["split"] == "final_test" and q["answerable"] and q["track"] == track
                and q["question_id"] not in excluded]

    if batch_number == "05":
        questions = sorted(eligible, key=lambda q: (q["category"], len(gold.atoms(q)), q["question_id"]))
        if [q["category"] for q in questions] != ["single-country"] * 6 + ["two-country"] * 6:
            raise ValueError("Batch 05 needs six unused questions in each constitution category")
        return questions

    def ranked(category, style):
        return sorted((q for q in eligible if q["category"] == category and q["query_style"] == style),
                      key=lambda q: (len(gold.atoms(q)), q["question_id"]))

    if batch_number == "01":
        return [ranked(category, style)[0] for category, style in STRATA]
    questions = []
    for category, _ in STRATA:
        category_questions = []
        for style in ("fact_described", "explicit_case_id"):
            selected = ranked(category, style)
            if batch_number != "04" and len(selected) < 2:
                raise ValueError(f"Batch {batch_number} needs two unused {category} questions with style {style}")
            category_questions.extend(selected if batch_number == "04" else selected[:2])
        if len(category_questions) != 4:
            raise ValueError(f"Batch {batch_number} needs four {category} questions")
        questions.extend(category_questions)
    return questions


def protect_write(path, value):
    data = value.encode("utf-8")
    if path.exists():
        if path.read_bytes().replace(b"\r\n", b"\n") != data:
            raise ValueError(f"Existing file differs; keep the saved review: {path}")
        return
    path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCH_NUMBERS, default="01")
    batch_number = parser.parse_args().batch
    batch = BATCH_ROOT / f"batch_{batch_number}"
    separate_parts = batch_number != "01"
    questions_per_part = 3 if batch_number == "05" else 4
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    packets = load(REVIEW / "context_packets.json")
    private = load(REVIEW / "mapping_private.json")
    templates = load(REVIEW / "context_labels.json")
    if private["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Review packet uses a different benchmark")
    rows = [f"# Blinded context review — batch {batch_number}", "",
            "Open [worksheet.md](worksheet.md) alongside this file. Each question has three independently scored contexts.",
            "Judge whether each numbered fact and qualification can be supported by the supplied E passages in that context.", "",
            "| Item | Available labels | How to decide |",
            "|---|---|---|",
            "| Fact (F) | `supported`, `unsupported` | Mark supported when the supplied passages establish the whole fact, including the right case, actor, outcome and any required detail. A partial match, contradiction or missing detail is unsupported. |",
            "| Qualification (Q) | `supported`, `unsupported`, `not_required` | A positive qualification that must be stated needs supporting evidence. Use not_required only when the qualification is inapplicable or is solely a guard against making an extra unsupported inference. Explain why. |",
            "",
            "- For each row, write a short reason. Use the E labels from **that context**: e.g. `E2, E4` if the two passages together establish the fact. Supporting passages are required for `supported`.",
            "- For `unsupported`, explain the missing or conflicting detail. The passage cell can be blank, or identify a partial or conflicting passage mentioned in the reason.",
            "- For `not_required`, leave passages blank and explain why the qualification does not need affirmative support. This label is only for Q rows.",
            "- If you cannot decide, leave `pending` and note the uncertainty. A context is sufficient only once all facts and applicable qualifications are supported; the evaluator computes that from the rows.",
            "- Read the exact supplied text below. The approved facts and reference locations define the target. Use no other material to decide whether a context supplies it.",
            "",
            "**Example (invented):** If F2 requires a 30-day deadline and E3 only says an appeal was available, write `unsupported` and “E3 establishes an appeal route but gives no deadline.” If E5 also supplies the 30-day deadline for that same appeal, `supported` can cite `E3, E5`.",
            "",
            ("The four questions cover the four Kosovo question categories, with two case-number prompts and two fact-described prompts. Selection uses the fewest approved fact units in each category/style combination, then the question ID."
             if not separate_parts else
             "This batch covers all 12 remaining final-test questions, six single-country and six two-country. Check that each cited passage establishes the fact for the constitution named in the target. For comparisons, check the two countries separately and require both sides of a comparison fact within the same context."
             if batch_number == "05" else
             "This batch contains all 16 Kosovo questions outside Batches 01–03, with four questions in each category. The 12 constitution questions are reserved for a separate batch."
             if batch_number == "04" else
             "The 16 questions cover the four Kosovo question categories. Each category has two fact-described prompts and two case-number prompts. Selection excludes "
             f"{'Batch 01' if batch_number == '02' else 'Batches 01 and 02'} and uses the fewest approved fact units in each category and style, then the question ID."),
            ""]
    sheet = [f"# Context decisions — batch {batch_number}", "",
             "Use the matching context in [context_review.md](context_review.md). Edit only **Label**, **Passages**, and **Reason**.",
             "Enter E labels separated by commas. Leave uncertain items pending. Return this filled sheet for validation and import.", ""]
    manifest = {"schema": "blinded_context_review_batch_v1", "batch_id": batch.name,
                "inventory_hash": private["inventory_hash"], "bundle_hash": private["bundle_hash"],
                "scoring_units_hash": gold.units_hash,
                "context_packets_sha256": sha((REVIEW / "context_packets.json").read_bytes()),
                "questions": [], "contexts": {}}

    questions = choose_questions(gold, batch_number)
    parts = {}
    for number, q in enumerate(questions, 1):
        if separate_parts and (number - 1) % questions_per_part == 0:
            part = (number - 1) // questions_per_part + 1
            end = min(number + questions_per_part - 1, len(questions))
            name = f"contexts_part_{part:02d}.md"
            title = q["category"]
            rows.append(f"{part}. [{title}: Questions {number:02d}–{end:02d}]({name})")
            parts[name] = [f"# Batch {batch_number} · Part {part} · {title}", "",
                           "Use the [review guide](context_review.md) and fill the matching rows in [worksheet.md](worksheet.md).",
                           ""]
        reading = parts[name] if separate_parts else rows
        qid = q["question_id"]
        selected = [p for p in packets if private["samples"][p["sample_id"]]["question_id"] == qid]
        if len(selected) != 3 or {private["samples"][p["sample_id"]]["system"] for p in selected} != set("BCD"):
            raise ValueError(f"{qid} does not have exactly three distinct retrieval systems")
        # Order comes from opaque sample IDs, independent of system or performance.
        selected.sort(key=lambda p: sha(f"context-batch-{batch_number}:{p['sample_id']}".encode()))
        facts = gold.atoms(q)
        quals = qualifications(q)
        reading.extend([f"## Question {number} · {qid}", "", q["question"], "", "**Approved targets**", ""])
        reading.extend(f"- **{f['fact_id']} · Fact:** {f['text']}" for f in facts)
        reading.extend(f"- **{key} · Qualification:** {value}" for key, value in quals.items())
        refs = sorted({(span["doc_id"], tuple(span["pdf_pages"]))
                       for group in selected[0]["source_reference_sets"] for span in group["spans"]})
        locations = "; ".join(f"`{doc}`, PDF p. {', '.join(map(str, pages))}" for doc, pages in refs)
        reading.extend(["", f"Reference locations (orientation only): {locations}.", ""])
        sheet.extend([f"## Question {number} · {qid}", ""])
        manifest["questions"].append({"question_id": qid, "category": q["category"], "query_style": q["query_style"]})
        for position, packet in enumerate(selected, 1):
            alias = f"{number:02d}.{position}"
            sample = packet["sample_id"]
            annotation = templates[sample]
            evidence = packet["supplied_evidence"]
            if (packet["question"] != q["question"] or not packet["answerable"] or
                    packet["atomic_facts"] != facts or packet["qualifications"] != quals or
                    annotation["binding"] != private["samples"][sample]["binding"] or
                    list(annotation["facts"]) != [f["fact_id"] for f in facts] or
                    list(annotation["qualifications"]) != list(quals)):
                raise ValueError(f"Review packet or annotation keys differ for {sample}")
            labels = [e["label"] for e in evidence]
            if labels != [f"E{i}" for i in range(1, len(evidence) + 1)]:
                raise ValueError(f"Supplied passage labels differ for {sample}")
            manifest["contexts"][alias] = {"sample_id": sample, "binding": annotation["binding"],
                                            "question_id": qid, "facts": list(annotation["facts"]),
                                            "qualifications": list(quals), "supplied_evidence_labels": labels}
            reading.extend([f"### Context {alias}", ""])
            if not evidence:
                reading.extend(["No passages supplied.", ""])
            for e in evidence:
                gold.span(e, require_text=True)
                page = f" · PDF p. {e['page']}" if e.get("page") else ""
                reading.extend([f"#### {e['label']} · {e['doc_id']}{page}", ""])
                reading.extend(f"> {line}" if line else ">" for line in e["text"].split("\n"))
                reading.append("")
            sheet.extend([f"### Context {alias}", "", "| Unit | Label | Passages | Reason |",
                          "|---|---|---|---|"])
            sheet.extend(f"| {key} | pending |  |  |" for key in [*annotation["facts"], *quals])
            sheet.append("")
    context_count = len(manifest["contexts"])
    if context_count != 3 * len(questions):
        raise ValueError("Expected three blinded contexts per question")
    if separate_parts:
        rows.append("")
    batch.mkdir(parents=True, exist_ok=True)
    protect_write(batch / "context_review.md", "\n".join(rows))
    for filename, contents in parts.items():
        protect_write(batch / filename, "\n".join(contents))
    protect_write(batch / "worksheet.md", "\n".join(sheet))
    protect_write(batch / "batch_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    count = sum(len(r["facts"]) + len(r["qualifications"]) for r in manifest["contexts"].values())
    print(f"Prepared {len(questions)} questions, {context_count} contexts and {count} label rows in {batch}")


if __name__ == "__main__":
    main()
