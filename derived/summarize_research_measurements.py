"""Verify and render the fresh research calibration archive without inventing semantic labels."""
from __future__ import annotations

import argparse
import ast
import gzip
import json
import zipfile
from pathlib import Path

from evaluation_core import BENCH, ROOT, Gold, canonical, load, sha, verify_hash
from reconcile_benchmark_review import reviewed_bundle
from run_experiment import file_hash, schedule
from run_research_measurements import control_metric, save


def summarize(folder, performance_folder=None):
    performance_folder = performance_folder or folder
    gold = Gold()
    lock = load(folder / "research_lock.json"); verify_hash(lock, "lock_hash")
    performance_lock = load(performance_folder / "research_lock.json"); verify_hash(performance_lock, "lock_hash")
    if lock["base_experiment_lock"]["configuration"] != performance_lock["base_experiment_lock"]["configuration"]:
        raise ValueError("A–D answering/retrieval configuration changed between the component studies")
    if lock["base_experiment_lock"]["scope"] != "calibration":
        raise ValueError("This small-sample validation report is only for calibration; use the final evaluator for main results")
    controls = json.loads(gzip.decompress((folder / "controls.json.gz").read_bytes()))
    performance = json.loads(gzip.decompress((performance_folder / "performance.json.gz").read_bytes()))
    profile = load(folder / "construction_profile.json"); verify_hash(profile, "profile_hash")
    environment = load(BENCH / "research_environment_v1.json"); verify_hash(environment, "environment_hash")
    mapping = load(BENCH / "calibration_mappings_v1/answer_mappings.json"); verify_hash(mapping, "mapping_hash")
    for name, bundle in (("controls", controls), ("performance", performance)):
        component = folder if name == "controls" else performance_folder
        component_lock = lock if name == "controls" else performance_lock
        summary = load(component / (name + "_summary.json"))
        if summary["bundle_sha256"] != sha(canonical(bundle)) or summary["archive_sha256"] != file_hash(component / (name + ".json.gz")) or bundle["lock_hash"] != component_lock["lock_hash"]:
            raise ValueError("Archive/lock identity mismatch")
    if [r["request"] for r in controls["records"]] != lock["control_schedule"]:
        raise ValueError("Incomplete controls")
    expected = [{**item, "condition": condition} for item in schedule(performance_lock["performance_question_ids"]) for condition in performance_lock["performance_conditions"]]
    if [{k: row[k] for k in ("question_id", "system", "condition")} for row in performance["records"]] != expected:
        raise ValueError("Incomplete performance cells")
    pinned_names = {performance_lock["base_experiment_lock"]["model_lock"]["generator"]["name"],
                    load(ROOT / "derived/artifacts/candidate/build.json")["model"]}
    for row in performance["records"]:
        if row["condition"] == "model_cold" and (not row["reset"]["reranker_unloaded"] or
                any(model.get("name", model.get("model")) in pinned_names for model in row["residency_before"])):
            raise ValueError("A model-cold response started with a pinned model still resident")
    versions = []
    for component, component_lock in ((folder, lock), (performance_folder, performance_lock)):
        with zipfile.ZipFile(component / "source_snapshot.zip") as archive:
            source = json.loads(archive.read("snapshot_manifest.json"))
            if source["lock_hash"] != component_lock["lock_hash"] or any(sha(archive.read(name)) != digest for name, digest in source["files_sha256"].items()):
                raise ValueError("Source snapshot differs from lock")
            versions.append({name: archive.read(name) for name in source["files_sha256"]})
    changed_files = [name for name in versions[0] if versions[0][name] != versions[1][name]]
    if changed_files:
        if changed_files != ["derived/evaluation_service.py"]:
            raise ValueError("Unexpected component code difference")
        def without_reset(data):
            tree = ast.parse(data.decode("utf-8"))
            tree.body = [node for node in tree.body if not isinstance(node, ast.FunctionDef) or node.name != "reset_models"]
            return ast.dump(tree, include_attributes=False)
        if without_reset(versions[0][changed_files[0]]) != without_reset(versions[1][changed_files[0]]):
            raise ValueError("Changes beyond reset readiness are not an equivalent component setup revision")
    counts = {}
    oracle_answers = []
    equivalence = []
    prior = {r["question_id"]: r["run"] for r in reviewed_bundle(gold)["records"] if r["run"]["system"] == "D"}
    for record in controls["records"]:
        qid, response = record["request"]["question_id"], record["response"]
        metric = control_metric(gold, qid, response)
        if metric != record["metrics"]:
            raise ValueError("Stored control metric mismatch")
        item = counts.setdefault(response["control"], {"answerable": 0, "complete_evidence": 0, "negative_not_scored": 0})
        if metric["answerable"]:
            item["answerable"] += 1; item["complete_evidence"] += metric["exact_evidence"]["all_evidence"]
        else:
            item["negative_not_scored"] += 1
        if response.get("generation"):
            oracle_answers.append(record)
        if response["control"] == "no_citations":
            equivalence.append({"question_id": qid, "same_final_context_as_fresh_v2_D": response["evidence_trace"]["stages"]["final_context"] == prior[qid]["evidence_trace"]["stages"]["final_context"]})
    final_outputs = sum(gold.questions[r["request"]["question_id"]]["split"] == "final_test" and r["response"].get("generation") is not None for r in controls["records"])
    final_outputs += sum(gold.questions[r["question_id"]]["split"] == "final_test" for r in performance["records"])
    if final_outputs:
        raise ValueError("Calibration archive contains held-out generated answers")
    result = {"schema": "research_calibration_validation_v1", "research_lock_hash": lock["lock_hash"],
              "performance_lock_hash": performance_lock["lock_hash"],
              "setup_revision": {"changed_files": changed_files, "only_reset_readiness_changed": bool(changed_files),
                                 "answering_retrieval_model_configuration_identical": True,
                                 "reason": "Ollama unload acknowledgement can precede /api/ps removal. Wait up to 10 seconds for verified absence before the timer starts. No failed-setup answer was measured or reused."},
              "control_requests": len(controls["records"]), "oracle_generated_answers": len(oracle_answers),
              "performance_generated_answers": len(performance["records"]), "final_test_generated_answers": final_outputs,
              "control_evidence_results": counts, "no_citations_identity_checks": equivalence,
              "memory_sampling_errors": [e for r in performance["records"] for e in r["memory"]["errors"]],
              "unobserved_memory_roots": [{"question_id": r["question_id"], "system": r["system"], "condition": r["condition"],
                  "missing_pids": sorted(set(r["memory"]["roots"]) - {p["pid"] for p in r["memory"]["processes"]})}
                  for r in performance["records"] if set(r["memory"]["roots"]) - {p["pid"] for p in r["memory"]["processes"]}],
              "oracle_semantic_scores": None, "pooled_ndcg": None,
              "new_unresolved_calibration_judgments": mapping["unresolved_judgments"],
              "known_unknowns": ["New oracle outputs have no human claim/qualification labels; no automatic accuracy is assigned.",
                  "Full main/repeat/final controls and performance populations are not collected by this calibration.",
                  "Retrospective extraction/embedding and manual-curation time are unrecorded."]}
    inputs = [folder / f for f in ("research_lock.json", "controls.json.gz", "source_snapshot.zip", "construction_profile.json")]
    inputs += [performance_folder / f for f in ("research_lock.json", "performance.json.gz", "source_snapshot.zip")]
    inputs += [BENCH / "research_environment_v1.json", BENCH / "curation_effort_v1.json", BENCH / "calibration_mappings_v1/answer_mappings.json"]
    result["input_sha256"] = {p.relative_to(ROOT).as_posix(): file_hash(p) for p in inputs}
    result["report_code_sha256"] = file_hash(Path(__file__))
    result["validation_hash"] = sha(canonical(result))
    save(folder / "validation.json", result)

    lines = ["# Fresh controls and performance calibration", "",
        "**30 control requests; five oracle generations; eight fresh cold/warm A–D generations. Zero held-out answers.**", "",
        "These are implementation checks on six selected pilot/development questions, not final benchmark estimates. The original calibration answers and frozen artifacts are unchanged.", "",
        "Controls and performance have separate locks. The performance setup adds a bounded Ollama-unload readiness wait after the initial guard stopped before any measured response. Source snapshots/AST checks verify that only `reset_models` changed; A–D answering/retrieval code, data, prompts and model settings are identical. All eight performance answers use the same corrected service version. This setup revision is complete before the final main lock.", "",
        "## Control evidence checks", "", "| Control | Complete annotated evidence / answerable | Negatives (N/A) |", "|---|---:|---:|"]
    for name, item in counts.items():
        lines += [f"| {name} | {item['complete_evidence']}/{item['answerable']} | {item['negative_not_scored']} |"]
    lines += ["", "Gold-context coverage is an oracle construction check, not a retrieval win. Generated oracle answers have no automatic semantic accuracy score. Other controls are retrieval-only.", "",
              f"No-citation final contexts match the earlier fresh v2 D contexts for {sum(x['same_final_context_as_fresh_v2_D'] for x in equivalence)}/{len(equivalence)} questions. Citation edges are inactive in D's algorithm; this is an equivalence check.", "",
              "The structure/citation control retains author-selected support membership but removes semantic labels from ranking. It therefore does not estimate an annotation-free graph. Flat metadata retains the same reviewed knowledge and support rows without semantic edge joins. These comparisons do not isolate topology alone.", "",
              "## Controlled model-cold/warm smoke", "", "One pilot question per system/condition; **n=1 per cell**. p50 equals p95 here and cannot describe a latency distribution. The final design uses 20 prespecified questions per cell.", "",
              "| Condition / system | Client p50=p95 (s) | Generator-call (s) | Sampled peak deployment RSS (MiB) |", "|---|---:|---:|---:|"]
    for name, item in performance["summary"].items():
        lines += [f"| {name} | {item['measurements']['client_seconds']['p50']:.3f} | {item['measurements']['generation_seconds']['p50']:.3f} | {item['sampled_peak_sum_rss_bytes']/2**20:.1f} |"]
    lines += ["", "RSS covers the shared three-service deployment and descendant workers, including idle services for A. It is not the minimal standalone footprint of each architecture. Shared pages can be counted more than once; private-commit and per-process counters are retained in the raw data. GPU peaks are not measured. Ollama `size_vram` snapshots are separate model-residency observations.", "",
              "Model cold means verified pinned-model unload plus reranker release; OS caches, service/framework state and allocators remain. Warm repeats retain model/prompt-cache state while clearing query and score caches. No controlled-performance request overlapped the isolated construction profile or another benchmark request.", "",
              "## Isolated reconstruction costs", "", "| Stage | Seconds |", "|---|---:|"]
    for stage, value in profile["stages"].items():
        lines += [f"| {stage} | {value:.3f} |"]
    lines += ["", f"Validated all {profile['validated_vectors']:,} frozen vectors and the {profile['graph_nodes']}-node/{profile['graph_edges']}-edge graph in a separate directory. SHACL and before/after input hashes passed. These are reconstruction/materialization timings from cached embeddings and approved RDF, not historical extraction or human annotation time.", "",
              "Construction memory also has an external process-tree sampler: native index construction cannot hold its Python GIL. The inner thread sampler and observed gaps remain in the archive for audit. The external scope includes library imports and validation as well as construction; all memory peaks remain sampled observations.", "",
              "Human effort is recorded separately in [curation_effort_v1.json](../curation_effort_v1.json); unrecorded minutes remain null. The [hardware/runtime snapshot](../research_environment_v1.json) records CPU, RAM, GPU/driver, power scheme, dependency and Ollama versions.", "",
              "## Saved outputs", "", "- `controls.json.gz`: complete control traces, requests and five raw oracle answers.",
              "- [Performance archive](../" + performance_folder.name + "/performance.json.gz): eight native A–D answers, model-residency checks, memory and timing records.",
              "- `oracle_answers.md` and `performance_answers.md`: readable exact answer prose.",
              "- `research_lock.json`, `source_snapshot.zip`, `validation.json`: locked settings, exact source bytes and input hashes.",
              "- `controls_summary.json`, [performance summary](../" + performance_folder.name + "/performance_summary.json), `construction_profile.json`: numerical measurements.", "",
              "## Next", "", "No new substantive judgment blocks main collection. Lock the main and research configurations with the approved 239-unit sidecar, then collect all 120 × A–D answers afresh, the prescribed repeats and controls. Review newly generated answer claims/citations and pooled relevance afterwards. Keep pilot/development/final and answerable/negative populations separate. Do not tune from held-out results."]
    (folder / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for name, rows in (("oracle_answers.md", oracle_answers), ("performance_answers.md", performance["records"])):
        lines = ["# " + name.removesuffix(".md").replace("_", " ").title(), "", "Exact generated prose. Semantic judgments are not inferred from the generator's separate claims array.", ""]
        for row in rows:
            if name.startswith("oracle"):
                qid, response = row["request"]["question_id"], row["response"]
                gen = response["generation"]
                answer = (gen.get("parsed") or {}).get("answer", gen["raw_response"])
                label = "gold-context control"
            else:
                qid, response = row["question_id"], row["response"]
                answer, label = response["answer"], row["system"] + " / " + row["condition"]
            lines += [f"## {qid} — {label}", "", gold.questions[qid]["question"], "", answer, ""]
        (folder / name).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("control_requests", "oracle_generated_answers", "performance_generated_answers", "final_test_generated_answers", "memory_sampling_errors")}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment", required=True)
    p.add_argument("--performance-experiment")
    args = p.parse_args()
    if Path(args.experiment).name != args.experiment:
        raise ValueError("Use an experiment directory name")
    if args.performance_experiment and Path(args.performance_experiment).name != args.performance_experiment:
        raise ValueError("Use a performance experiment directory name")
    summarize(BENCH / args.experiment, BENCH / args.performance_experiment if args.performance_experiment else None)
