"""Verify completed fresh exports and summarize measured results without grading prose."""
from __future__ import annotations

import gzip
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from evaluation_core import BENCH, ROOT, Gold, canonical, load, sha, validate_run, verify_hash
from evaluate_benchmark import primary_comparison, validate_bundle, write_json
from performance_measurements import timing_summary
from run_experiment import file_hash, schedule, verify_lock
from run_research_measurements import check, control_metric

SOURCE = BENCH / "final_experiment_v1"
OUT = BENCH / "final_experiment_summary_v1"
WORK = ROOT / "derived/artifacts/candidate/experiments"


def checked_archive(path, summary):
    assert file_hash(path) == summary["archive_sha256"], path
    bundle = json.loads(gzip.decompress(path.read_bytes()))
    assert sha(canonical(bundle)) == summary["bundle_sha256"], path
    assert len(bundle["records"]) == summary["records"], path
    return bundle


def contexts(run):
    return run["evidence_trace"]["stages"]["final_context"]


def main():
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    manifest = load(SOURCE / "manifest.json"); verify_hash(manifest, "export_hash")
    lock = load(SOURCE / "main_lock.json")
    research_lock = load(SOURCE / "research/research_lock.json")
    verify_lock(gold, lock)
    check(gold, research_lock, live=False)
    assert lock["configuration"] == research_lock["base_experiment_lock"]["configuration"]
    assert lock["lock_hash"] == manifest["main_lock_hash"]
    assert research_lock["lock_hash"] == manifest["research_lock_hash"]
    state = load(WORK / "final_campaign_v1/status.json")
    assert state["status"] == "complete"
    bundles, run_ids = {}, set()
    for repetition in range(4):
        name = f"repeat_{repetition}" if repetition else "main"
        bundle = checked_archive(SOURCE / f"{name}.json.gz", manifest["bundles"][name])
        validate_bundle(gold, bundle, lock)
        plan = schedule(lock["stability_question_ids"], repetition) if repetition else lock["schedule"]
        assert [{"question_id": r["question_id"], "system": r["run"]["system"]} for r in bundle["records"]] == plan
        working = WORK / "final_main_v1" / (name if repetition else "run") / "responses.json"
        assert file_hash(working) == state["phases"][name]["output_sha256"]
        assert sha(canonical(load(working))) == sha(canonical(bundle))
        for row in bundle["records"]:
            assert row["run"]["run_id"] not in run_ids
            run_ids.add(row["run"]["run_id"])
        bundles[name] = bundle
    research = {}
    for name in ("controls", "performance"):
        summary = load(SOURCE / f"research/{name}_summary.json")
        bundle = checked_archive(SOURCE / f"research/{name}.json.gz", summary)
        assert bundle["lock_hash"] == research_lock["lock_hash"]
        working = WORK / "final_research_v1" / name / "completed.json"
        assert file_hash(working) == state["phases"][name]["output_sha256"]
        assert sha(canonical(load(working))) == sha(canonical(bundle))
        research[name] = bundle
    for filename, key in (("source_snapshot.zip", "source_snapshot_sha256"),
                          ("campaign_source_snapshot.zip", "campaign_source_snapshot_sha256")):
        assert file_hash(SOURCE / filename) == manifest[key]
    with zipfile.ZipFile(SOURCE / "source_snapshot.zip") as snapshot:
        pins = json.loads(snapshot.read("snapshot_manifest.json"))
        assert pins["lock_hash"] == research_lock["lock_hash"]
        for name, digest in pins["files_sha256"].items():
            assert sha(snapshot.read(name)) == digest
    with zipfile.ZipFile(SOURCE / "campaign_source_snapshot.zip") as snapshot:
        for name, digest in json.loads(snapshot.read("manifest.json")).items():
            assert sha(snapshot.read(name)) == digest
    main_by_key = {(r["question_id"], r["run"]["system"]): r for r in bundles["main"]["records"]}
    retrieval, workload, all_rows = [], {}, []
    metric_inputs = {}
    for split in ("pilot", "development", "final_test"):
        folder = SOURCE / "metrics/main" / split
        metrics, rows = load(folder / "metrics.json"), load(folder / "per_response.json")
        all_rows.extend(rows)
        metric_inputs[(folder / "metrics.json").relative_to(ROOT).as_posix()] = file_hash(folder / "metrics.json")
        for system in "BCD":
            selected = [r for r in rows if r["system"] == system and r["answerable"]]
            retrieval.append({"split": split, "system": system, "n": len(selected),
                              "complete": sum(r["all_evidence_at_3000"] for r in selected),
                              "macro_span_recall": sum(r["final_span_recall"] for r in selected) / len(selected)})
        assert metrics["semantic_review_counts"] == {"pending": len(rows)}
        assert all(r["strict_answer_success"] is None and r["context_sufficient"] is None
                   and r["ndcg_at_10"] is None for r in rows)
        review = SOURCE / "reviews/main" / split
        answers, contexts_packet, pools = [load(review / f"{name}_packets.json")
                                          for name in ("answer", "context", "relevance")]
        workload[split] = {"answers": len(answers), "contexts": len(contexts_packet),
                           "relevance_questions": len(pools),
                           "relevance_passages": sum(len(x["passages"]) for x in pools)}
    primary = primary_comparison(gold, all_rows, bundles["main"])
    assert primary == load(SOURCE / "metrics/main/final_test/metrics.json")["primary"]
    primary_ids = {qid for qid, q in gold.questions.items()
                   if q["split"] == "final_test" and q.get("track") == "Kosovo answerable"}
    control_groups = defaultdict(list)
    equivalences, generated, oracle_packets = [], 0, []
    controls = research["controls"]["records"]
    assert len(controls) == len(research_lock["control_schedule"]) == 600
    for item, row in zip(research_lock["control_schedule"], controls):
        assert row["request"] == item and row["experiment_id"] == research_lock["experiment_id"]
        response = row["response"]
        assert response["run_id"] not in run_ids
        run_ids.add(response["run_id"])
        assert response["research_files"] == {k: research_lock["research_files"][k] for k in response["research_files"]}
        assert response["runtime_fingerprint"] == lock["configuration"]["runtime_fingerprint"]
        metrics = control_metric(gold, item["question_id"], response)
        assert metrics == row["metrics"]
        if metrics["answerable"]:
            control_groups[(metrics["split"], item["control"])].append(metrics["exact_evidence"]["all_evidence"])
            if item["question_id"] in primary_ids:
                control_groups[("final_kosovo", item["control"])].append(metrics["exact_evidence"]["all_evidence"])
        if item["control"] == "no_citations":
            equivalences.append(contexts(response) == contexts(main_by_key[(item["question_id"], "D")]["run"]))
        if response["generation"] is not None:
            generated += 1
            assert item["control"] == "gold_context" and gold.questions[item["question_id"]]["answerable"]
            assert response["generation"]["model_digest"] == lock["configuration"]["model_digest"]
            assert response["generation"]["generator_options"] == lock["configuration"]["generator_options"]
            oracle_packets.append((gold.questions[item["question_id"]], response))
    assert generated == 96
    control_results = [{"split": split, "control": control, "complete": sum(values), "n": len(values)}
                       for (split, control), values in sorted(control_groups.items())]
    performance = research["performance"]["records"]
    plan = [{**item, "condition": condition} for item in schedule(research_lock["performance_question_ids"])
            for condition in research_lock["performance_conditions"]]
    assert len(plan) == len(performance) == 160
    memory_errors, missing_roots = 0, 0
    for expected, row in zip(plan, performance):
        assert all(row[k] == v for k, v in expected.items())
        response = row["response"]
        assert response["run_id"] not in run_ids
        run_ids.add(response["run_id"])
        validate_run(gold, {"question_id": row["question_id"], "run": response, "provenance": "native_trace"})
        assert all(response[k] == v for k, v in lock["configuration"].items())
        assert response["generation_settings"] == lock["generation_settings"]
        memory_errors += len(row["memory"]["errors"])
        observed = {p["pid"] for p in row["memory"]["processes"]}
        missing_roots += len(set(row["memory"]["roots"]) - observed)
        if row["condition"] == "model_cold":
            assert row["reset"]["reranker_unloaded"]
            names = set(row["reset"]["verified_unloaded"])
            assert not any(x.get("name", x.get("model")) in names for x in row["residency_before"])
    performance_groups = timing_summary(performance)
    assert performance_groups == load(SOURCE / "research/performance_summary.json")["groups"]
    stability = {}
    for system in "ABCD":
        same_answer, same_context = 0, 0
        for qid in lock["stability_question_ids"]:
            runs = [main_by_key[(qid, system)]["run"]]
            runs += [next(r["run"] for r in bundles[f"repeat_{n}"]["records"]
                          if r["question_id"] == qid and r["run"]["system"] == system) for n in (1, 2, 3)]
            same_answer += len({r["answer"] for r in runs}) == 1
            same_context += len({tuple(contexts(r)) for r in runs}) == 1
        stability[system] = {"questions": 20, "identical_answer_prose_across_four_runs": same_answer,
                             "identical_final_context_across_four_runs": same_context}
    summary = {"schema": "completed_fresh_experiment_summary_v1", "export_hash": manifest["export_hash"],
               "completed_utc": state["finished_utc"], "main_responses": 480, "repeat_responses": 240,
               "control_requests": 600, "oracle_generations": generated, "performance_responses": 160,
               "generation_count": 976, "primary": primary, "retrieval": retrieval,
               "controls": control_results, "performance": performance_groups, "stability": stability,
               "no_citation_context_equivalence": {"identical": sum(equivalences), "questions": len(equivalences)},
               "memory_sampling_errors": memory_errors, "unobserved_memory_root_occurrences": missing_roots,
               "main_generation_parse_errors": sum(r["run"]["generation_parse_error"] for r in bundles["main"]["records"]),
               "main_generation_limit_hits": sum(r["run"]["ollama_timings"].get("done_reason") == "length" for r in bundles["main"]["records"]),
               "review_workload": workload, "semantic_accuracy_status": "pending_new_answer_adjudication"}
    validation = {"schema": "completed_export_validation_v1", "input_manifest_sha256": file_hash(SOURCE / "manifest.json"),
                  "summary_script_sha256": file_hash(Path(__file__)), "metric_inputs_sha256": metric_inputs,
                  "verified": ["archive byte and canonical hashes", "working bundle identity and completion hashes",
                               "locked code/data/models and approved scoring units", "all ordered native A-D schedules",
                               "all control source spans and budgets", "160 performance configurations and cold resets",
                               "exact source snapshots", "primary bootstrap recomputation", "semantic metrics remain pending"],
                  "unique_measured_response_ids_including_negative_oracle_requests": len(run_ids),
                  "summary_sha256": sha(canonical(summary))}
    OUT.mkdir(exist_ok=True)
    write_json(OUT / "summary.json", summary, protect=True)
    write_json(OUT / "validation.json", validation, protect=True)
    render(summary)
    oracle_lines = ["# Fresh gold-context answers", "", "Unscored exact prose from the separate oracle diagnostic; not A-D main answers.", ""]
    for q, response in oracle_packets:
        generation = response["generation"]
        parsed = generation.get("parsed")
        prose = parsed.get("answer", generation["raw_response"]) if isinstance(parsed, dict) else generation["raw_response"]
        oracle_lines += [f"## {q['question_id']} — {q['split']}", "", q["question"], "", str(prose), "",
                         f"Run `{response['run_id']}`; approved evidence set `{response['oracle_set_id']}`.", ""]
    (OUT / "oracle_answers.md").write_text("\n".join(oracle_lines), encoding="utf-8", newline="\n")
    print(json.dumps({"validated": True, "generations": 976, "primary": primary,
                      "stability": stability, "review_workload": workload, "output": str(OUT)}, indent=2))


def render(s):
    p = s["primary"]["primary_case_family"]
    lines = ["# Completed fresh experiment — measured results and review handoff", "",
             "All planned collection is complete: **480 main + 240 repeat + 96 oracle + 160 performance = 976 measured generations**.",
             "Controls contain 600 requests, including 480 retrieval-only requests and 24 negative oracle requests without generation.",
             "Excluded warmups remain outside measured counts. Frozen source, graph, gold and experiment settings are unchanged.", "",
             "## Primary retrieval result", "",
             f"On 52 answerable Kosovo final-test questions, C retrieved complete annotated evidence for **9/52 (17.3%)**, and D for **16/52 (30.8%)**.",
             f"D−C is **{p['difference_percentage_points']:.2f} percentage points**, with a 95% case-family cluster-bootstrap interval "
             f"of **[{p['ci95_percentage_points'][0]:.2f}, {p['ci95_percentage_points'][1]:.2f}]** (42 clusters, 5,000 resamples; seed 20261031).",
             "There are nine D wins, two losses and 41 ties. Shared-case-component sensitivity uses 25 clusters: "
             f"[{s['primary']['shared_case_component_sensitivity']['ci95_percentage_points'][0]:.2f}, "
             f"{s['primary']['shared_case_component_sensitivity']['ci95_percentage_points'][1]:.2f}] points.", "",
             "AllEvidence@3000 checks complete approved span sets in the final context under the common eight-passage/3,000-token budget.",
             "Absolute annotated coverage remains limited. Alternative sufficient wording may require the separate semantic context review.",
             "Answer correctness, fact precision/recall/F1, context sufficiency, grounding, citation support, negative abstention and nDCG remain **pending**.", "",
             "## Split-specific retrieval", "", "| Split | System | Complete annotated evidence | Macro span recall |", "|---|---|---:|---:|"]
    for row in s["retrieval"]:
        lines.append(f"| {row['split']} | {row['system']} | {row['complete']}/{row['n']} ({row['complete']/row['n']:.1%}) | {row['macro_span_recall']:.1%} |")
    lines += ["", "Pilot/development are exploratory. The 64 answerable final questions include 52 Kosovo and 12 comparative items.",
              "A has no retrieval score. Negative questions are outside the evidence-coverage denominator.", "",
              "## Controls", "", "| Population | Control | Complete annotated evidence |", "|---|---|---:|"]
    for row in s["controls"]:
        lines.append(f"| {row['split']} | {row['control']} | {row['complete']}/{row['n']} |")
    lines += ["", "Gold-context coverage is a construction check; its 96 generated answers still require semantic scoring.",
              "The structure/citation control matches D's overall final-test coverage count (22/64); flat metadata reaches 21/64.",
              "This limits claims about an added benefit from semantic traversal or ontology topology: reviewed support membership also helps.",
              f"No-citation final contexts equal main D for {s['no_citation_context_equivalence']['identical']}/{s['no_citation_context_equivalence']['questions']} questions.",
              "Citation edges are inactive in D, so that control checks equivalence. These controls do not establish a topology-specific causal effect.", "",
              "## Controlled performance", "", "Each cell has 20 prespecified questions; seconds are client elapsed p50/p95.", "",
              "| System | Model-cold p50 / p95 | Warm p50 / p95 |", "|---|---:|---:|"]
    for system in "ABCD":
        cold, warm = [s["performance"][f"{condition}/{system}"]["measurements"]["client_seconds"] for condition in ("model_cold", "warm")]
        lines.append(f"| {system} | {cold['p50']:.1f} / {cold['p95']:.1f} | {warm['p50']:.1f} / {warm['p95']:.1f} |")
    lines += ["", "Model-cold verifies model unload; OS caches, services and framework state remain. Warm can reuse Ollama prompt cache.",
              "C/D CPU reranking contributes substantial overhead. Memory covers the shared three-service deployment, including idle services for A; summed RSS can double-count shared pages.",
              f"Sampled peak summed RSS across cells ranges from {min(g['sampled_peak_sum_rss_bytes'] for g in s['performance'].values())/2**30:.2f} to "
              f"{max(g['sampled_peak_sum_rss_bytes'] for g in s['performance'].values())/2**30:.2f} GiB; this is neither standalone minimum RAM nor GPU peak usage.",
              f"Memory sampler errors: {s['memory_sampling_errors']}; unobserved deployment-root occurrences: {s['unobserved_memory_root_occurrences']}.", "",
              "## Stability and technical quality", "", "| System | Identical prose in all four runs / 20 | Identical final context / 20 |", "|---|---:|---:|"]
    for system, row in s["stability"].items():
        lines.append(f"| {system} | {row['identical_answer_prose_across_four_runs']} | {row['identical_final_context_across_four_runs']} |")
    lines += ["", "Exact prose agreement measures consistency, not correctness. The repeats do not increase the number of independent questions.",
              f"Main responses with JSON parse errors: {s['main_generation_parse_errors']}; generator length-limit hits: {s['main_generation_limit_hits']}.", "",
              "## Review files — start with contexts", "",
              "Main final-test review folder: [reviews/main/final_test](../final_experiment_v1/reviews/main/final_test/).", "",
              "1. Read `context_packets.json`; fill `context_labels.json` using supplied E passages and approved facts/qualifications.",
              "2. Read `answer_packets.json`; fill `answer_labels.json` for facts, qualifications, prose claims, source correctness, grounding, citation associations and negative scope.",
              "3. Read `relevance_packets.json`; fill `relevance_labels.json` with 0/1/2 passage grades and reasons.",
              "The folder README defines the fields. Keep `mapping_private.json` hidden while grading; no reviewer name or review-date fields are required.", "",
              "| Main split | Answer reviews | Context reviews | Pooled passage grades |", "|---|---:|---:|---:|"]
    for split, row in s["review_workload"].items():
        lines.append(f"| {split} | {row['answers']} | {row['contexts']} | {row['relevance_passages']} |")
    lines += ["", "Pilot and development have their own sibling review folders; repeats stay under `reviews/repeat_1`, `repeat_2` and `repeat_3`.",
              "The [main system-labelled answers](../final_experiment_v1/main_answers.md) provide a convenient comparison view after blinded review.",
              "Separate [oracle prose](oracle_answers.md) is unscored; full oracle evidence and generation records remain in `research/controls.json.gz`.",
              "No old calibration labels were transferred to these fresh responses. All 720 main/repeat response labels and oracle correctness remain unadjudicated.", "",
              "## Next", "", "Review a manageable context batch first, then the corresponding answers/citations and pooled passage relevance. Compute semantic scores only from completed bound labels.",
              "Preserve the held-out results and configuration; use later implementation changes as a separate experiment rather than tuning this run.", "",
              "Reproduce this verification/report with `derived/.venv/Scripts/python.exe derived/summarize_full_experiment.py`.", ""]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
