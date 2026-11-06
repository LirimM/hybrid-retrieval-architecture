"""Prepare the first blinded final-test context review batch from saved packets."""
from __future__ import annotations

import json
from pathlib import Path

from evaluation_core import BENCH, Gold, load, qualifications, sha


REVIEW = BENCH / "final_experiment_v1/reviews/main/final_test"
BATCH = BENCH / "context_review_batches_v1/batch_01"
STRATA = (
    ("direct factual", "fact_described"),
    ("linked case/provision", "fact_described"),
    ("attribution/outcome", "explicit_case_id"),
    ("cross-case", "explicit_case_id"),
)


def choose_questions(gold):
    eligible = [q for q in gold.questions.values()
                if q["split"] == "final_test" and q["answerable"] and q["track"] == "Kosovo answerable"]
    # Choose from frozen question metadata only: fewest fact units, then question ID.
    return [min((q for q in eligible if (q["category"], q["query_style"]) == stratum),
                key=lambda q: (len(gold.atoms(q)), q["question_id"])) for stratum in STRATA]


def protect_write(path, value):
    data = value.encode("utf-8")
    if path.exists():
        if path.read_bytes().replace(b"\r\n", b"\n") != data:
            raise ValueError(f"Existing file differs; keep the saved review: {path}")
        return
    path.write_bytes(data)


def main():
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    packets = load(REVIEW / "context_packets.json")
    private = load(REVIEW / "mapping_private.json")
    templates = load(REVIEW / "context_labels.json")
    if private["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Review packet uses a different benchmark")
    rows = ["# Blinded context review — batch 01", "",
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
            "The four questions cover the four Kosovo question categories, with two case-number prompts and two fact-described prompts. Selection uses the fewest approved fact units in each category/style combination, then the question ID.",
            ""]
    sheet = ["# Context decisions — batch 01", "",
             "Use the matching context in [context_review.md](context_review.md). Edit only **Label**, **Passages**, and **Reason**.",
             "Enter E labels separated by commas. Leave uncertain items pending. Return this filled sheet for validation and import.", ""]
    manifest = {"schema": "blinded_context_review_batch_v1", "batch_id": "batch_01",
                "inventory_hash": private["inventory_hash"], "bundle_hash": private["bundle_hash"],
                "scoring_units_hash": gold.units_hash,
                "context_packets_sha256": sha((REVIEW / "context_packets.json").read_bytes()),
                "questions": [], "contexts": {}}

    for number, q in enumerate(choose_questions(gold), 1):
        qid = q["question_id"]
        selected = [p for p in packets if private["samples"][p["sample_id"]]["question_id"] == qid]
        if len(selected) != 3 or {private["samples"][p["sample_id"]]["system"] for p in selected} != set("BCD"):
            raise ValueError(f"{qid} does not have exactly three distinct retrieval systems")
        # Order comes from opaque sample IDs, independent of system or performance.
        selected.sort(key=lambda p: sha(f"context-batch-01:{p['sample_id']}".encode()))
        facts = gold.atoms(q)
        quals = qualifications(q)
        rows.extend([f"## Question {number} · {qid}", "", q["question"], "", "**Approved targets**", ""])
        rows.extend(f"- **{f['fact_id']} · Fact:** {f['text']}" for f in facts)
        rows.extend(f"- **{key} · Qualification:** {value}" for key, value in quals.items())
        refs = sorted({(span["doc_id"], tuple(span["pdf_pages"]))
                       for group in selected[0]["source_reference_sets"] for span in group["spans"]})
        locations = "; ".join(f"`{doc}`, PDF p. {', '.join(map(str, pages))}" for doc, pages in refs)
        rows.extend(["", f"Reference locations (orientation only): {locations}.", ""])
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
            rows.extend([f"### Context {alias}", ""])
            if not evidence:
                rows.extend(["No passages supplied.", ""])
            for e in evidence:
                gold.span(e, require_text=True)
                page = f" · PDF p. {e['page']}" if e.get("page") else ""
                rows.extend([f"#### {e['label']} · {e['doc_id']}{page}", ""])
                rows.extend(f"> {line}" if line else ">" for line in e["text"].split("\n"))
                rows.append("")
            sheet.extend([f"### Context {alias}", "", "| Unit | Label | Passages | Reason |",
                          "|---|---|---|---|"])
            sheet.extend(f"| {key} | pending |  |  |" for key in [*annotation["facts"], *quals])
            sheet.append("")
    if len(manifest["contexts"]) != 12:
        raise ValueError("Expected twelve blinded context entries")
    BATCH.mkdir(parents=True, exist_ok=True)
    protect_write(BATCH / "context_review.md", "\n".join(rows))
    protect_write(BATCH / "worksheet.md", "\n".join(sheet))
    protect_write(BATCH / "batch_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    count = sum(len(r["facts"]) + len(r["qualifications"]) for r in manifest["contexts"].values())
    print(f"Prepared {len(manifest['questions'])} questions, 12 contexts and {count} label rows in {BATCH}")


if __name__ == "__main__":
    main()
