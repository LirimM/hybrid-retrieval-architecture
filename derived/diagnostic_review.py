"""Read-only frozen experiment inputs for separately bound diagnostic reviews."""
from __future__ import annotations

import gzip
import json

from evaluation_core import BENCH,ROOT,binding,canonical,load,sha,verify_hash
from exploratory_review import HANDOFF,SOURCE,check_protected,inputs,native,protected_inputs,working
from evaluate_benchmark import validate_bundle


def archive(path,pins):
    raw=path.read_bytes()
    if sha(raw)!=pins["archive_sha256"]:raise ValueError(f"Archive changed: {path}")
    bundle=json.loads(gzip.decompress(raw))
    if sha(canonical(bundle))!=pins["bundle_sha256"] or len(bundle["records"])!=pins["records"]:
        raise ValueError(f"Archive content differs from certified export: {path}")
    return bundle


def main_inputs():
    gold,main=inputs()
    export=load(SOURCE/"manifest.json");verify_hash(export,"export_hash")
    lock=load(SOURCE/"main_lock.json")
    if export["main_lock_hash"]!=lock["lock_hash"]:raise ValueError("Main lock identity changed")
    return gold,main,export,lock


def repeat_inputs(name,gold,export,lock):
    bundle=archive(SOURCE/f"{name}.json.gz",export["bundles"][name])
    validate_bundle(gold,bundle,lock)
    expected={(qid,s) for qid in lock["stability_question_ids"] for s in "ABCD"}
    actual={(r["question_id"],r["run"]["system"]) for r in bundle["records"]}
    if actual!=expected or len(bundle["records"])!=len(expected):raise ValueError("Repeat membership differs from schedule")
    if bundle["repetition"]!=int(name[-1]):raise ValueError("Repeat identity changed")
    return bundle


def research_inputs(export,lock):
    research=load(SOURCE/"research/research_lock.json");verify_hash(research,"lock_hash")
    base=research["base_experiment_lock"];verify_hash(base,"lock_hash")
    # Research has its own experiment ID; every non-identity setting must agree.
    settings=lambda value:{k:v for k,v in value.items() if k not in {"experiment_id","lock_hash"}}
    if research["lock_hash"]!=export["research_lock_hash"] or settings(base)!=settings(lock):
        raise ValueError("Research lock differs from saved experiment")
    for name,digest in research["research_files"].items():
        if sha((ROOT/"derived"/name).read_bytes())!=digest:raise ValueError(f"Locked research code changed: {name}")
    bundle=archive(SOURCE/"research/controls.json.gz",load(SOURCE/"research/controls_summary.json"))
    if bundle["lock_hash"]!=research["lock_hash"] or len(bundle["records"])!=600:
        raise ValueError("Control bundle differs from research lock")
    if [r["request"] for r in bundle["records"]]!=research["control_schedule"]:
        raise ValueError("Control schedule differs")
    return research,bundle


def sealed_inputs():
    """Protect the closed main reports and every original collected/review artifact."""
    hashes=protected_inputs()
    closure=load(HANDOFF/"closure.json")
    output=BENCH/"supplementary_120_results_v1"
    for name,digest in closure["supplementary_output_files_sha256"].items():
        path=output/name
        if sha(path.read_bytes())!=digest:raise ValueError(f"Closed supplementary output changed: {name}")
    paths=set(SOURCE.rglob("*"))|set(output.rglob("*"))|set((BENCH/"final_test_results_v1").rglob("*"))
    paths.update((HANDOFF/"_private").rglob("*"))
    paths.update(HANDOFF/name for name in ("author_approval.json","closure.json","closure.md"))
    for path in sorted(p for p in paths if p.is_file()):hashes[path.relative_to(ROOT).as_posix()]=sha(path.read_bytes())
    return hashes


def source_labels(gold,record):
    split=gold.questions[record["question_id"]]["split"]
    folder=native(split) if split=="final_test" else working(split)
    sid="S"+binding(gold,record)[:16]
    answer=load(folder/"answer_labels.json")[sid]
    context=load(folder/"context_labels.json")[sid]
    if answer["status"]!="complete" or answer["origin"]!="human" or answer["binding"]!=binding(gold,record):
        raise ValueError("Source answer has no completed bound adjudication")
    return folder,sid,answer,context
