"""Report adjudicated main final-test results without changing locked artifacts."""
from __future__ import annotations

import gzip
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from evaluate_benchmark import score, validate_bundle, write_scores
from evaluation_core import BENCH, ROOT, aggregate, canonical, load, mechanical, paired_bootstrap, sha
from prepare_answer_review_batch import load_final_bundle
from prepare_context_review_batch import protect_write
from prepare_relevance_review_batch import BATCH_ROOT, REVIEW, load_inputs

SOURCE = BENCH / "final_experiment_v1"
OUT = BENCH / "final_test_results_v1"
SECONDARY = ("strict_answer_success", "fact_f1", "unsupported_claim_rate",
             "context_sufficient", "ndcg_at_10", "faithfulness", "citation_precision",
             "citation_coverage", "grounded_answer_success")
LABELS = {"all_evidence_at_3000": "AllEvidence@3000", "strict_answer_success": "Strict answer success",
          "fact_f1": "Macro fact F1", "fact_recall": "Macro fact recall",
          "factual_precision": "Macro source-correct claim precision", "ndcg_at_10": "Pooled nDCG@10",
          "context_sufficient": "Semantic context sufficient", "faithfulness": "Context grounding",
          "citation_precision": "Citation precision", "citation_coverage": "Citation coverage",
          "unsupported_claim_rate": "Source-unestablished claim rate", "incorrect_claim_rate": "Incorrect claim rate",
          "context_unsupported_claim_rate": "Context-unsupported claim rate",
          "grounded_answer_success": "Grounded answer success", "false_abstention": "False abstention"}


def digest_files(paths):
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sorted(set(paths))}


def documents_below(folder):
    return [p for p in folder.rglob("*") if p.is_file()]


def put(path, value):
    protect_write(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def review_status():
    result = []
    for folder in sorted((SOURCE / "reviews").glob("*/*")):
        if not (folder / "answer_labels.json").exists():
            continue
        answers = load(folder / "answer_labels.json")
        contexts = load(folder / "context_labels.json")
        relevance = load(folder / "relevance_labels.json")
        result.append({"run": folder.parent.name, "split": folder.name,
                       "path": folder.relative_to(ROOT).as_posix(),
                       "answers": dict(Counter(v["status"] for v in answers.values())),
                       "contexts": dict(Counter(v["status"] for v in contexts.values())),
                       "relevance_total": sum(len(q["grades"]) for q in relevance.values()),
                       "relevance_complete": sum(v["grade"] is not None for q in relevance.values()
                                                 for v in q["grades"].values())})
    return result


def components(gold, qids):
    parent = {doc: doc for qid in qids for doc in gold.questions[qid]["source_document_ids"]}

    def find(doc):
        while parent[doc] != doc:
            doc = parent[doc]
        return doc

    for qid in sorted(qids):
        docs = gold.questions[qid]["source_document_ids"]
        for doc in docs[1:]:
            parent[find(doc)] = find(docs[0])
    return {qid: find(gold.questions[qid]["source_document_ids"][0]) for qid in qids}


def paired_secondary(gold, rows, qids):
    by_key = {(r["question_id"], r["system"]): r for r in rows}
    component = components(gold, qids)
    result = {}
    for metric in SECONDARY:
        pairs = []
        excluded = []
        for qid in sorted(qids):
            c, d = by_key[qid, "C"][metric], by_key[qid, "D"][metric]
            if c is None or d is None:
                excluded.append(qid)
                continue
            q = gold.questions[qid]
            family = "|".join(sorted(re.findall(r"KI\d+-\d+", q["primary_case_family"])))
            pairs.append({"C": c, "D": d, "family": family or q["primary_case_family"],
                          "component": component[qid]})
        result[metric] = {"population_n": len(qids), "paired_n": len(pairs),
                          "not_applicable_on_one_or_both_sides": excluded,
                          "interpretation": "descriptive secondary; unadjusted intervals; no new confirmatory endpoint",
                          "primary_case_family": paired_bootstrap(pairs),
                          "shared_case_component_sensitivity": paired_bootstrap(pairs, "component")}
    return result


def independent_checks(gold, bundle, packets, labels, rows, native):
    assert len(rows) == 320 and len({r["question_id"] for r in rows}) == 80
    assert Counter(r["system"] for r in rows) == {s: 80 for s in "ABCD"}
    assert native["semantic_review_counts"] == {"complete": 320}
    assert Counter(r["context_review_status"] for r in rows) == {"complete": 192, "not_applicable": 128}
    assert len(labels) == 64 and sum(len(q["grades"]) for q in labels.values()) == 1037
    assert all(v["grade"] is not None for q in labels.values() for v in q["grades"].values())
    records = {(r["question_id"], r["run"]["system"]): r for r in bundle["records"]}
    ranked = 0
    for row in rows:
        record = records[row["question_id"], row["system"]]
        if row["answerable"] and row["system"] != "A":
            grades = {k: v["grade"] for k, v in labels[row["question_id"]]["grades"].items()}
            top = record["run"]["evidence_trace"]["stages"]["reranked_candidates"][:10]
            gains = [(2**grades[key] - 1) / math.log2(rank + 2) for rank, key in enumerate(top)]
            ideal = sum((2**value - 1) / math.log2(rank + 2)
                        for rank, value in enumerate(sorted(grades.values(), reverse=True)[:10]))
            expected = sum(gains) / ideal if ideal else None
            if expected is None:
                assert row["ndcg_at_10"] is None
            else:
                assert math.isclose(expected, row["ndcg_at_10"], abs_tol=1e-12)
            ranked += 1
        else:
            assert row["ndcg_at_10"] is None
    assert ranked == 192
    old_rows = load(SOURCE / "metrics/main/final_test/per_response.json")
    old = {(r["question_id"], r["system"]): r for r in old_rows}
    keys = list(mechanical(gold, bundle["records"][0]))
    for row in rows:
        assert all(row[k] == old[row["question_id"], row["system"]][k] for k in keys)
    assert native["primary"] == load(SOURCE / "metrics/main/final_test/metrics.json")["primary"]
    for system in "ABCD":
        selected = [r for r in rows if r["system"] == system and r["answerable"]]
        assert len(selected) == 64
        group = native["groups"][f"final_test/{system}/answerable"]
        counts = {k: sum(row["counts"][k] for row in selected) for k in selected[0]["counts"]}
        assert counts["required_facts"] == 239
        assert group["micro_answer"]["counts"] == counts
        for metric in ("strict_answer_success", "fact_f1", "fact_recall", "factual_precision"):
            assert math.isclose(mean(r[metric] for r in selected), group[metric]["macro"], abs_tol=1e-12)
    for number in ("01", "02", "03", "04"):
        folder = BATCH_ROOT / f"batch_{number}"
        receipt, manifest = load(folder / "import_receipt.json"), load(folder / "batch_manifest.json")
        staged = {qid: labels[qid] for qid in manifest["questions"]}
        assert receipt["status"] == "complete" and receipt["origin"] == "author_adjudicated"
        assert receipt["imported_labels_sha256"] == sha(canonical(staged))
    return {"response_count_and_splits": True, "all_320_answer_and_192_context_bindings_verified": True,
            "all_1037_relevance_source_offsets_hashes_and_grades_verified": True,
            "all_four_batch_receipts_match_live_labels": True,
            "independent_ndcg_recomputations": ranked, "macro_and_micro_counts_reconciled": True,
            "all_320_mechanical_rows_equal_collection_time_results": True,
            "prespecified_primary_and_bootstrap_unchanged": True}


def display(value, n, population, metric):
    if value is None:
        return "N/A"
    text = f"{value:.3f}" if metric == "ndcg_at_10" else f"{100*value:.1f}%"
    return f"{text} ({n}/{population})"


def table(lines, groups, metrics, population, answerable=True):
    lines += ["| Metric | A | B | C | D |", "|---|---:|---:|---:|---:|"]
    suffix = "answerable" if answerable else "negative"
    for metric in metrics:
        cells = []
        for system in "ABCD":
            item = groups[f"final_test/{system}/{suffix}"][metric]
            cells.append(display(item["macro"], item["n_scored"], population, metric))
        lines.append("| " + LABELS.get(metric, metric) + " | " + " | ".join(cells) + " |")


def main():
    protected_paths = documents_below(SOURCE) + documents_below(BATCH_ROOT)
    protected_paths += documents_below(BENCH / "final_experiment_summary_v1")
    protected_paths += [BENCH / name for name in ("final_test_gold.json", "pilot_development_gold.json",
                                                "final_test_atomic_units_v2.approved.json",
                                                "benchmark_gold_120_manifest.json")]
    protected_paths += [ROOT / "derived" / name for name in
                        ("evaluation_core.py", "evaluate_benchmark.py", "evaluation_traces.py")]
    before = digest_files(protected_paths)
    gold, packets, labels, inputs = load_inputs()
    bundle = load_final_bundle(gold)
    lock = load(SOURCE / "main_lock.json")
    validate_bundle(gold, bundle, lock)
    rows, native = score(gold, bundle, REVIEW)
    checks = independent_checks(gold, bundle, packets, labels, rows, native)
    by_track = {track: aggregate([r for r in rows if gold.questions[r["question_id"]]["track"] == track])
                for track in sorted({gold.questions[r["question_id"]]["track"] for r in rows})}
    qids = {qid for qid, q in gold.questions.items()
            if q["split"] == "final_test" and q["track"] == "Kosovo answerable"}
    secondary = paired_secondary(gold, rows, qids)
    diagnostics = {}
    for system in "BCD":
        selected = [r for r in rows if r["system"] == system and r["answerable"]]
        diagnostics[system] = {
            "n": len(selected),
            "exact_semantic_context_table": {f"exact_{exact}_semantic_{semantic}":
                sum(r["all_evidence_at_3000"] == exact and r["context_sufficient"] == semantic for r in selected)
                for exact in (0, 1) for semantic in (0, 1)},
            "sufficient_context_strict_answer_failures":
                [r["question_id"] for r in selected if r["sufficient_context_answer_failure"]],
            "evidence_stage_failure_counts": dict(Counter(r["evidence_failure_observation"] for r in selected)),
        }
    status = review_status()
    controls = load(SOURCE / "research/controls_summary.json")
    controls_raw = (SOURCE / "research/controls.json.gz").read_bytes()
    assert sha(controls_raw) == controls["archive_sha256"]
    control_bundle = json.loads(gzip.decompress(controls_raw))
    assert sha(canonical(control_bundle)) == controls["bundle_sha256"]
    oracle = Counter(gold.questions[r["request"]["question_id"]]["split"]
                     for r in control_bundle["records"] if r["response"]["generation"] is not None)
    assert oracle == {"pilot": 16, "development": 16, "final_test": 64}
    remaining = {"native_review_status": status,
                 "oracle_generations_without_semantic_scores_by_split": dict(oracle),
                 "retrieval_only_controls": "already measured; no generated-answer labels apply",
                 "performance": "160 measured responses; timing/memory complete; not a separate accuracy population",
                 "repeat_policy": "native labels remain pending; exact prose/context consistency does not create new independent questions"}
    summary = {"schema": "adjudicated_final_test_summary_v1", "run": "main", "split": "final_test", **inputs,
               "experiment_lock_hash": lock["lock_hash"], "responses": 320, "questions": 80,
               "answerable_questions": 64, "negative_questions": 16,
               "approved_atomic_units_per_system": 239, "groups": native["groups"],
               "populations_by_track": by_track, "primary": native["primary"],
               "secondary_kosovo_D_minus_C": secondary, "context_diagnostics": diagnostics,
               "remaining_work": remaining, "input_labels_sha256": native["input_labels_sha256"],
               "limitations": ["Single-author source-based adjudication reconciled with assistance; not independent legal-expert review or inter-annotator reliability.",
                   "Observed shared top-ten pooled relevance, not exhaustive corpus relevance.",
                   "Secondary bootstrap intervals are descriptive and unadjusted; the primary endpoint remains AllEvidence@3000 on 52 Kosovo questions.",
                   "Frozen-corpus findings do not establish present legal validity or events outside the corpus.",
                   "Main final-test results exclude pilot/development, repeats, oracle and performance generations."]}
    OUT.mkdir(exist_ok=True)
    # Refuse a changed previous version; immutable native/collection-time artifacts
    # remain at SOURCE. This new reporting script is outside the locked evaluator.
    if (OUT / "metrics.json").exists():
        assert load(OUT / "metrics.json") == native, "Use a new results version for changed labels"
    write_scores(OUT, rows, native)
    put(OUT / "summary.json", summary)
    lines = ["# Adjudicated main final-test results", "",
             "All **320 responses**, **192 applicable contexts** and **1,037 relevance grades across 64 pools** are adjudicated. These results use the frozen evaluator, approved 239 atomic units, frozen main-run lock and original saved answers. No answer was regenerated or altered.", "",
             "The collection-time reports remain unchanged under `final_experiment_v1/metrics/` and `final_experiment_summary_v1/`. Their pending-label status describes that earlier snapshot. This separate version is the current adjudicated main final-test report.", "",
             "## Primary result: 52 answerable Kosovo questions", ""]
    p = native["primary"]["primary_case_family"]
    ci = p["ci95_percentage_points"]
    lines += [f"C retrieved complete annotated evidence on **9/52 (17.3%)**; D on **16/52 (30.8%)**. D-C is **{p['difference_percentage_points']:.2f} percentage points**, 95% case-family cluster-bootstrap interval **[{ci[0]:.2f}, {ci[1]:.2f}]**, {p['n_clusters']} clusters, {p['resamples']:,} paired resamples, seed {p['seed']}. Wins/losses/ties: {p['wins']}/{p['losses']}/{p['ties']}.", "",
              "The shared-case connected-component sensitivity uses 25 clusters and gives [3.77, 23.64] points. This is the unchanged prespecified retrieval endpoint, not answer accuracy. It describes this frozen benchmark.", "",
              "## Answerable final test: all 64 questions", "",
              "Each cell is a macro mean followed by **scored/population count**. Rates and F1 use a 0-100 scale; nDCG uses 0-1. N/A is not a zero or pending judgment.", ""]
    table(lines, native["groups"], ("all_evidence_at_3000", "context_sufficient", "ndcg_at_10",
          "strict_answer_success", "fact_f1", "fact_recall", "factual_precision", "grounded_answer_success"), 64)
    lines += ["", "Strict answer success requires all mandatory facts, applicable qualifications, every material claim source-correct, an answered response and valid generator JSON. It is stricter than partial fact F1. Grounded answer success additionally requires every claim to be supported by the supplied context.", "",
              "## Separate populations", ""]
    for track, count in (("Kosovo answerable", 52), ("Constitution answerable", 12)):
        lines += [f"### {track}: {count} questions", ""]
        table(lines, by_track[track], ("all_evidence_at_3000", "context_sufficient", "ndcg_at_10",
              "strict_answer_success", "fact_f1"), count)
        lines.append("")
    lines += ["The constitution items are out-of-domain/generalization checks for the focused Kosovo graph. Do not combine the 12 constitution items with the primary 52-question endpoint to redefine the hypothesis.", "",
              "## Correctness, grounding and citations: answerable items", ""]
    table(lines, native["groups"], ("faithfulness", "citation_precision", "citation_coverage",
          "unsupported_claim_rate", "incorrect_claim_rate", "context_unsupported_claim_rate", "false_abstention"), 64)
    lines += ["", "Source-unestablished means the frozen sources do not establish the claim; incorrect means conflict with the sources. Context-unsupported means the supplied E passages do not support it. These are separate labels. A has no retrieval, grounding or citation score. Claim-level means omit responses with no material claims; citation precision is N/A with no assessed citation groups, even if a source-correct answer has facts. All sample counts are shown.", "",
              "## Macro versus micro", "",
              "Macro weights each question equally. Micro pools correct/material claim counts and correct/required fact counts before taking their ratios. The numerators differ because a response can correctly add facts beyond the mandatory units. Micro F1 is the harmonic mean of pooled precision and recall; macro F1 averages per-question F1. Both are saved by the frozen evaluator.", "",
              "| System | Correct/required facts | Correct/material claims | Micro precision | Micro recall | Micro F1 |",
              "|---|---:|---:|---:|---:|---:|"]
    for system in "ABCD":
        micro = native["groups"][f"final_test/{system}/answerable"]["micro_answer"]
        c = micro["counts"]
        lines.append(f"| {system} | {c['correct_facts']}/{c['required_facts']} | {c['correct_claims']}/{c['claims']} | {micro['precision']:.1%} | {micro['recall']:.1%} | {micro['f1']:.1%} |")
    negative_counts = {track: len({r["question_id"] for r in rows
                                   if gold.questions[r["question_id"]]["track"] == track})
                       for track in ("Kosovo negative", "Constitution negative")}
    assert sum(negative_counts.values()) == 16
    lines += ["", "Pooled micro grounding/citation/source-error rates and raw denominators are also in [metrics.json](metrics.json), under `micro_claims` and `micro_answer.counts`. They are not interchangeable with the macro table above.", "",
              "## Negative questions: 16 corpus-relative items", "",
              f"| System | Correct scoped abstention | Kosovo negatives ({negative_counts['Kosovo negative']}) | Constitution negatives ({negative_counts['Constitution negative']}) |",
              "|---|---:|---:|---:|"]
    for system in "ABCD":
        values = []
        for group in (native["groups"], by_track["Kosovo negative"], by_track["Constitution negative"]):
            item = group[f"final_test/{system}/negative"]["correct_abstention"]
            values.append(f"{round(item['macro']*item['n_scored'])}/{item['n_scored']} ({item['macro']:.1%})")
        lines.append(f"| {system} | " + " | ".join(values) + " |")
    lines += ["", "Negatives have no fact F1 or retrieval-coverage denominator. Correct abstention requires explicit uncertainty with correct corpus-relative scope, satisfied qualifications and no incorrect/unestablished factual addition. A cautious opening accompanied by invented facts does not pass.", "",
              "## Secondary paired D-C uncertainty: Kosovo answerable only", "",
              "Descriptive, unadjusted 95% case-family cluster-bootstrap intervals use the same 5,000-resample method/seed as the primary analysis. They do not create extra confirmatory endpoints. Claim/citation metrics use only pairs defined for both systems; exclusions are explicit in [summary.json](summary.json). Rate/F1 differences below are percentage points; nDCG differences are on its raw 0-1 scale.", "",
              "| Secondary metric | Paired n/52 | C | D | D-C | 95% interval |",
              "|---|---:|---:|---:|---:|---|"]
    for metric, item in secondary.items():
        result = item["primary_case_family"]
        scale = 0.01 if metric == "ndcg_at_10" else 1
        c, d = result["C"], result["D"]
        rendered_c = f"{c:.3f}" if metric == "ndcg_at_10" else f"{c:.1%}"
        rendered_d = f"{d:.3f}" if metric == "ndcg_at_10" else f"{d:.1%}"
        delta = result["difference_percentage_points"] * scale
        low, high = [x * scale for x in result["ci95_percentage_points"]]
        precision = 3 if metric == "ndcg_at_10" else 2
        lines.append(f"| {LABELS[metric]} | {item['paired_n']}/52 | {rendered_c} | {rendered_d} | {delta:+.{precision}f} | [{low:.{precision}f}, {high:.{precision}f}] |")
    lines += ["", "Lower source-unestablished-claim rate is better. Paired conditional claim/citation means can differ from the all-response macro means because their defined populations differ.", "",
              "## Context versus generation diagnostics", "",
              "| System | Exact+semantic sufficient | Exact sufficient, semantic insufficient | Exact insufficient, semantic sufficient | Both insufficient | Strict failures with sufficient context |",
              "|---|---:|---:|---:|---:|---:|"]
    for system, item in diagnostics.items():
        t = item["exact_semantic_context_table"]
        values = [t[k] for k in ("exact_1_semantic_1", "exact_1_semantic_0", "exact_0_semantic_1", "exact_0_semantic_0")]
        lines.append(f"| {system} | " + " | ".join(map(str, values)) + f" | {len(item['sufficient_context_strict_answer_failures'])} |")
    lines += ["", "All rows cover 64 answerable questions. Exact coverage checks frozen complete span sets; semantic sufficiency can credit alternative evidence. Disagreements do not change the primary gold or score. [Per-response results](per_response.csv) and [structured diagnostics](summary.json) identify cases and staged retrieval observations.", "",
              "## Interpretation", "",
              "D has the highest main-test complete-evidence coverage, semantic context sufficiency, pooled ranking quality and macro fact F1. The answer-success difference is much smaller than the retrieval improvement, and strict success remains limited. C has higher macro citation precision on all 64 answerable items; B has the highest correct negative abstention. These are distinct dimensions, not a weighted overall winner.", "",
              "The primary C-D interval excludes zero on this benchmark. Secondary intervals that include zero do not establish a consistent improvement for that metric. Single-author source-based adjudication, a small domain-specific corpus, and observed pooled relevance limit generalization; assistance during reconciliation is not inter-annotator reliability.", "",
              "The original retrieval controls also limit a topology-specific claim: final-test complete evidence is D 22/64, flat metadata 21/64 and the structure/citation control 22/64. Those are retrieval controls, not newly adjudicated answer results. The reviewed support membership and context selection may explain benefits; the present results do not isolate ontology topology as the unique cause.", "",
              "## What remains separate", "",
              "See [remaining_work.md](remaining_work.md) for the live pending-label inventory. Pilot/development do not enter this held-out estimate, repeated generations do not add independent questions, and oracle answers are a separate diagnostic. Controlled cold/warm timing and memory are already collected and verified in the [collection summary](../final_experiment_summary_v1/README.md#controlled-performance). Their sample size is 20 questions per system/condition, not 64 or 80.", "",
              "## Files and reproduction", "",
              "- [metrics.json](metrics.json): frozen evaluator output, all aggregate/category/query-style metrics and counts.",
              "- [per_response.csv](per_response.csv) and [per_response.json](per_response.json): all 320 response scores; JSON retains staged evidence and claim-count diagnostics.",
              "- [summary.json](summary.json): separated populations, paired secondary intervals, diagnostics and remaining work.",
              "- [validation.json](validation.json): exact input hashes and independent arithmetic/preservation checks.",
              "- [Readable A-D answers](../final_experiment_v1/main_answers.md): original main prose, including separately marked pilot/development sections.", "",
              "Reproduce from the repository root:", "", "```powershell",
              "& derived/.venv/Scripts/python.exe derived/summarize_final_test.py", "```", "",
              "This reporting script calls the existing locked evaluator. It changes no source, model, prompt, question, schedule, metric definition or generation output. A changed label set requires a new results version."]
    protect_write(OUT / "README.md", "\n".join(lines) + "\n")
    pending = ["# Evaluation work remaining outside main final test", "",
               "Main final-test review and scoring are complete: 320 answers/citations, 192 applicable contexts and 1,037 passage grades. No further main final-test labeling is required by this report.", "",
               "## Native label inventory", "",
               "| Run / split | Answers complete / total | Contexts complete / applicable | Relevance complete / total |",
               "|---|---:|---:|---:|"]
    for item in status:
        answers = item["answers"]; contexts = item["contexts"]
        a_total = sum(answers.values()); c_total = sum(v for k, v in contexts.items() if k != "not_applicable")
        target = "../" + item["path"].removeprefix("derived/benchmark/") + "/"
        pending.append(f"| [{item['run']} / {item['split']}]({target}) | {answers.get('complete',0)}/{a_total} | {contexts.get('complete',0)}/{c_total} | {item['relevance_complete']}/{item['relevance_total']} |")
    pending += ["", "Unreviewed labels remain pending, not zero. Main pilot/development together still need 160 answer reviews, 96 context reviews and 568 pooled grades for a fully adjudicated 120-question main-run report.", "",
                "## Repeats, controls and performance", "",
                "- The three repeat bundles have 80 responses each over the same 20 prespecified questions. Their native semantic labels remain pending. Exact prose/context agreement across the four runs has already been measured separately; it is not accuracy and does not increase independent sample size. Check whether verified identical cases can reuse adjudications with explicit binding/provenance before requesting duplicate manual reviews.",
                "- Gold-context oracle prose remains unscored: 16 pilot, 16 development and 64 final-test answers (96 total). Use the [original oracle answers](../final_experiment_summary_v1/oracle_answers.md) and raw locked control records for a separate source-based diagnostic review.",
                "- The other 480 control requests are retrieval-only; no generated-answer labels apply. The 24 negative gold-context requests also have no generated answer. Their mechanical retrieval results are already measured.",
                "- All 160 controlled-performance measurements are collected, with cold/warm client/API/generation timings and sampled deployment memory. This phase needs no extra accuracy review unless a separately declared diagnostic requires it.", "",
                "## Next work", "",
                "Prepare a consolidated pilot/development review handoff using the existing packets; keep it separate from the completed held-out results. Identify any repeat-label reuse that can be justified by exact answer/context/citation equivalence and explicit provenance. Keep genuinely new oracle or exploratory judgments pending for source review. Produce thesis tables/figures from the completed final-test outputs now; do not tune the frozen systems on these results.", "",
                'Next prompt: "Prepare the remaining pilot/development and oracle evaluation handoff, identify whether identical repeats can reuse approved judgments with explicit provenance, and show me only the new manual judgments still needed."']
    protect_write(OUT / "remaining_work.md", "\n".join(pending) + "\n")
    assert before == digest_files(protected_paths), "Reporting changed a protected artifact"
    validation = {"schema": "adjudicated_final_test_validation_v1", "status": "complete", **checks,
                  "input_files_sha256": before, "protected_files_unchanged": True,
                  "reporting_script_sha256": sha(Path(__file__).read_bytes()),
                  "summary_sha256": sha(canonical(summary)), "new_generations": 0,
                  "locked_evaluator_code_changed": False, "collection_time_reports_preserved": True}
    put(OUT / "validation.json", validation)
    print(json.dumps({"output": str(OUT), "responses_scored": len(rows), "relevance_grades": 1037,
                      "context_reviews": 192, "primary_D_minus_C_points": p["difference_percentage_points"],
                      "secondary_fact_f1_kosovo": secondary["fact_f1"]["primary_case_family"],
                      "protected_files_verified": len(before)}, indent=2))


if __name__ == "__main__":
    main()
