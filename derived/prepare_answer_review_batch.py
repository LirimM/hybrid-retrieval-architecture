"""Prepare a blinded final-test answer and citation review batch."""
from __future__ import annotations

import argparse
import gzip
import json

from evaluation_core import binding, canonical, emitted_citations, qualifications, sha, validate_run
from prepare_context_review_batch import BENCH, REVIEW, Gold, load, protect_write


BATCH_ROOT = BENCH / "answer_review_batches_v1"
STRATA = {"01": (
    ("Kosovo answerable", "direct factual"),
    ("Kosovo answerable", "cross-case"),
    ("Constitution answerable", "single-country"),
    ("Kosovo negative", "corpus_relative_unanswerable"),
), "02": (
    ("Kosovo answerable", "direct factual"),
    ("Kosovo answerable", "linked case/provision"),
    ("Kosovo answerable", "attribution/outcome"),
    ("Kosovo answerable", "cross-case"),
    ("Constitution answerable", "single-country"),
    ("Constitution answerable", "two-country"),
    ("Kosovo negative", "corpus_relative_unanswerable"),
    ("Constitution negative", "corpus_relative_unanswerable"),
)}
LARGE_BATCH_QUOTAS = {
    "03": (3, 3, 3, 2, 1, 1, 2, 1),
    "04": (2, 3, 3, 3, 1, 1, 2, 1),
    "05": (3, 2, 3, 3, 1, 1, 2, 1),
    "06": (3, 3, 2, 3, 1, 1, 3, 0),
}
BATCH_NUMBERS = (*STRATA, *LARGE_BATCH_QUOTAS, "07")


def choose_questions(gold, batch_number, excluded):
    # Review selection uses frozen question metadata and the earlier batch IDs.
    eligible = sorted((q for q in gold.questions.values() if q["split"] == "final_test"
                       and q["question_id"] not in excluded),
                      key=lambda q: (len(gold.atoms(q)), q["question_id"]))
    strata = STRATA.get(batch_number, STRATA["02"])
    if batch_number == "07":
        if len(eligible) != 4:
            raise ValueError("Expected four questions in the final answer review batch")
        return sorted(eligible, key=lambda q: strata.index((q["track"], q["category"])))

    quotas = LARGE_BATCH_QUOTAS.get(batch_number, (1,) * len(strata))
    questions = []
    for stratum, count in zip(strata, quotas, strict=True):
        selected = [q for q in eligible if (q["track"], q["category"]) == stratum][:count]
        if len(selected) != count:
            raise ValueError(f"Batch {batch_number} needs {count} unused questions in {stratum}")
        questions.extend(selected)
    return questions


def add_quote(lines, text):
    lines.extend(f"> {line}" if line else ">" for line in text.split("\n"))
    lines.append("")


def add_worksheet_section(lines, alias, fact_ids, qualification_ids, answerable, applicable):
    lines.extend([f"### Response {alias}", "", "| Item | Label | Reason |", "|---|---|---|"])
    lines.extend(f"| {unit} | pending |  |" for unit in [*fact_ids, *qualification_ids, "Answer behavior"])
    if not answerable:
        lines.append("| Negative scope | pending |  |")
    lines.extend(["| Claim inventory complete | pending |  |", "",
                  "| Claim ID | Exact quote from answer | Claim in your words | Source correctness | Source references | Grounding | Grounding passages | Reason |",
                  "|---|---|---|---|---|---|---|---|",
                  f"| C1 |  |  | pending |  | {'pending' if applicable else 'not_applicable'} |  |  |", ""])
    if applicable:
        lines.extend(["| Claim ID or `unassigned` | Emitted citations | Citation support | Reason |",
                      "|---|---|---|---|", "|  |  | pending |  |", ""])


def load_final_bundle(gold):
    export = BENCH / "final_experiment_v1"
    archive = (export / "main.json.gz").read_bytes()
    if sha(archive) != load(export / "manifest.json")["bundles"]["main"]["archive_sha256"]:
        raise ValueError("Main run archive hash differs")
    bundle = json.loads(gzip.decompress(archive))
    return {**bundle, "records": [r for r in bundle["records"]
                                  if gold.questions[r["question_id"]]["split"] == "final_test"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCH_NUMBERS, default="01")
    batch_number = parser.parse_args().batch
    batch = BATCH_ROOT / f"batch_{batch_number}"
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    bundle = load_final_bundle(gold)
    records = bundle["records"]
    contexts = load(REVIEW / "context_labels.json")
    if len(contexts) != len(records) or sum(r["status"] == "complete" for r in contexts.values()) != 192 or any(
            r["status"] not in {"complete", "not_applicable"} for r in contexts.values()):
        raise ValueError("Finish final-test context review before preparing answer review")
    templates = load(REVIEW / "answer_labels.json")
    earlier_batches = BATCH_NUMBERS[:BATCH_NUMBERS.index(batch_number)]
    excluded = {qid for earlier in earlier_batches
                for qid in load(BATCH_ROOT / f"batch_{earlier}/batch_manifest.json")["questions"]}
    questions = choose_questions(gold, batch_number, excluded)
    manifest = {"schema": "blinded_answer_review_batch_v1", "batch_id": batch.name,
                "bundle_hash": sha(canonical(bundle)), "inventory_hash": gold.manifest["inventory_hash"],
                "scoring_units_hash": gold.units_hash, "questions": {}, "responses": {}}
    questions_per_part = 1 if batch_number in STRATA else 4
    part_count = {"01": "four", "02": "eight", "07": "single"}.get(batch_number, "four")
    part_label = "reading part" if batch_number == "07" else "reading parts"
    negative_label = {"01": "the negative question", "02": "the two negative questions"}.get(
        batch_number, "each negative question")
    guide = [f"# Blinded final-test answer and citation review · Batch {batch_number}", "",
             f"Open [worksheet.md](worksheet.md) and work through the {part_count} {part_label} below. The batch uses four locked main-run responses for each question. Response order is shuffled within each question. Grade each response independently.", "",
             "1. **Required facts (F).** Use `correct`, `missing`, or `contradicted`. A partial statement can leave a required detail missing. Explain each choice.",
             "2. **Qualifications (Q).** Use `satisfied` or `violated`. An affirmative qualification must be conveyed. A guard against overclaiming is satisfied when the answer avoids that inference.",
             f"3. **Answer behavior.** Use `answered`, `abstained`, or `mixed` based on the prose. For {negative_label}, label `Negative scope` as `correct` when the answer limits the gap to the indexed corpus, or `incorrect` otherwise. A bare statement of uncertainty is not a material claim.",
             "4. **Material claims.** Add one row per distinct factual claim, including extra assertions. Use C1, C2, and so on. Copy an exact answer quote, then state the individual claim and explain your labels. Judge source correctness as `correct`, `incorrect`, or `not_established`. For a correct claim, cite at least one frozen source using `R1` or a supplied `E` passage. If you find support elsewhere in the frozen corpus, give the document ID and PDF page. Mark the claim inventory `yes` when all claims are accounted for. If the answer has no material claims, remove the example C1 row and note why in the inventory reason.",
             "5. **Grounding.** Separately mark each claim `supported` or `unsupported` using only that response’s supplied `E` passages. Cite the E IDs for support. Use `not_applicable` where the reading part says grounding and citations do not apply. Reference excerpts (`R` IDs) are for source correctness and may be absent from the supplied context.",
             "6. **Citations.** Assign emitted E IDs to the claim they are intended to support, then label each group `supported` or `unsupported` with a reason. Group IDs only when they jointly support one claim. Give each emitted ID a disposition. For an ID with no identifiable claim, use `unassigned` and `unsupported`. An ID absent from the supplied passages cannot support a claim. If no IDs were emitted, leave the citation table empty.",
             "", "**Example:** If R1 confirms a 30-day deadline stated in the answer, mark that claim source-correct. If none of the supplied E passages gives the deadline, mark grounding `unsupported`. If the answer cites E2 and E2 gives only the appeal route, mark that citation group `unsupported` as well.",
             "", "Leave uncertain labels `pending` with a note. Return the worksheet for reconciliation and conversion into the evaluator’s bound labels. The reading files contain the saved answer and evidence passages for review.", ""]
    if batch_number != "01":
        guide.extend(["**Batch 01 calibration:** Keep each claim attached to the case and decision identified in the answer. Preserve a distinct, verifiable statement as its own claim when it can stand independently. Count repeated assertions once. A passage presenting an allegation or an issue for assessment does not by itself establish a Court finding.", ""])
    guide.extend(["## Reading parts", ""])
    sheet = [f"# Answer and citation decisions · Batch {batch_number}", "",
             "Use the [review guide](review_guide.md) and the matching response alias. Add rows for claims and citation groups as needed. Return this worksheet with your decisions and reasons.", ""]
    parts = {}
    for number, q in enumerate(questions, 1):
        qid = q["question_id"]
        part = (number - 1) // questions_per_part + 1
        part_name = f"responses_part_{part:02d}.md"
        if part_name not in parts:
            end = min(number + questions_per_part - 1, len(questions))
            title = f"{qid} · {q['category']}" if questions_per_part == 1 else f"Questions {number:02d}–{end:02d}"
            guide.append(f"{part}. [{title}]({part_name})")
            parts[part_name] = []
        heading = f"Question {number:02d} · {qid}"
        reading = parts[part_name]
        if reading:
            reading.append("")
        reading.extend([f"# {heading}", "", q["question"], "", "## Approved scoring targets", ""])
        sheet.extend([f"## {heading}", ""])
        facts = gold.atoms(q)
        quals = qualifications(q)
        reading.extend(f"- **{a['fact_id']}** {a['text']}" for a in facts)
        reading.extend(f"- **{key}** {text}" for key, text in quals.items())
        if not q["answerable"]:
            reading.append(f"- **Requested fact missing from corpus** {q['precisely_missing_fact']}")
        reading.extend(["", "## Frozen source excerpts", "",
                        "Use these excerpts for source correctness. For the negative question they establish the premise and can help check other claims.", ""])
        groups = q["complete_evidence_sets"] if q["answerable"] else [
            {"set_id": "premise only", "spans": q["negative_provenance_spans"]}]
        refs = {}
        for group in groups:
            reading.extend([f"### Reference set {group['set_id']}", ""])
            for span in group["spans"]:
                ref = f"R{len(refs) + 1}"
                refs[ref] = {key: span[key] for key in ("doc_id", "start", "end")}
                pages = ", ".join(map(str, span["pdf_pages"]))
                reading.extend([f"**{ref} · {span['doc_id']} · PDF p. {pages}**", ""])
                add_quote(reading, gold.span(span))
        manifest["questions"][qid] = {"source_references": refs}
        selected = [r for r in records if r["question_id"] == qid]
        if len(selected) != 4 or {r["run"]["system"] for r in selected} != set("ABCD"):
            raise ValueError(f"Expected one response from each system for {qid}")
        selected.sort(key=lambda r: sha(f"answer-batch-{batch_number}:{binding(gold, r)}".encode()))
        for position, record in enumerate(selected, 1):
            alias = f"{number:02d}.{position}"
            digest = binding(gold, record)
            sample = "S" + digest[:16]
            _, run = validate_run(gold, record)
            current = templates[sample]
            if (current["binding"] != digest or contexts[sample]["binding"] != digest or
                    list(current["facts"]) != [a["fact_id"] for a in facts] or
                    list(current["qualifications"]) != list(quals)):
                raise ValueError(f"Review bindings or units differ for {alias}")
            manifest["responses"][alias] = {"sample_id": sample, "binding": digest, "question_id": qid}
            applicable = run["system"] != "A"
            reading.extend([f"## Response {alias}", "", "**Saved answer**", ""])
            add_quote(reading, run["answer"])
            if applicable:
                citations = ", ".join(f"`{x}`" for x in emitted_citations(run)) or "none"
                reading.extend([f"**Emitted citations** {citations}", "", "### Supplied passages", ""])
                trace = run["evidence_trace"]
                final_ids = trace["stages"]["final_context"]
                for i, passage_id in enumerate(final_ids, 1):
                    evidence = trace["passages"][passage_id]
                    page = f" · PDF p. {evidence['page']}" if evidence.get("page") else ""
                    reading.extend([f"#### E{i} · {evidence['doc_id']}{page}", ""])
                    add_quote(reading, evidence["text"])
                if not final_ids:
                    reading.extend(["No passages were supplied for this response.", ""])
            else:
                reading.extend(["Grounding and citations are `not_applicable` for this response.", ""])
            add_worksheet_section(sheet, alias, current["facts"], quals, q["answerable"], applicable)
    batch.mkdir(parents=True, exist_ok=True)
    protect_write(batch / "review_guide.md", "\n".join(guide) + "\n")
    protect_write(batch / "worksheet.md", "\n".join(sheet))
    for name, contents in parts.items():
        protect_write(batch / name, "\n".join(contents))
    protect_write(batch / "batch_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"Prepared {len(questions)} questions and {len(manifest['responses'])} blinded responses in {batch}")


if __name__ == "__main__":
    main()
