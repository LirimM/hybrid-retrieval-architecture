"""Shared read-only inputs and separate working labels for exploratory main-run review."""
from __future__ import annotations

from collections import Counter
import gzip
import json
from pathlib import Path

from evaluate_benchmark import validate_bundle
from evaluation_core import BENCH, ROOT, Gold, binding, canonical, load, sha
from prepare_context_review_batch import protect_write

SOURCE = BENCH / "final_experiment_v1"
HANDOFF = BENCH / "exploratory_review_v1"
SPLITS = ("pilot", "development")
LABEL_FILES = ("answer_labels.json", "context_labels.json", "relevance_labels.json")


def write_json(path, value, protect=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if protect:
        protect_write(path, text)
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def working(split):
    if split not in SPLITS:
        raise ValueError("Only pilot/development can have exploratory working labels")
    return HANDOFF / "_private" / "working_labels" / split


def batch_dir(split):
    return HANDOFF / ("batch_01_pilot" if split == "pilot" else "batch_02_development")


def inputs():
    gold = Gold(units_path=BENCH / "final_test_atomic_units_v2.approved.json")
    raw = (SOURCE / "main.json.gz").read_bytes()
    if sha(raw) != load(SOURCE / "manifest.json")["bundles"]["main"]["archive_sha256"]:
        raise ValueError("Saved main-response archive differs from its certified export")
    bundle = json.loads(gzip.decompress(raw))
    validate_bundle(gold, bundle, load(SOURCE / "main_lock.json"))
    if len(bundle["records"]) != 480:
        raise ValueError("Expected the original 120-question, four-system main run")
    return gold, bundle


def subset(gold, bundle, split):
    return {**bundle, "records": [r for r in bundle["records"]
                                   if gold.questions[r["question_id"]]["split"] == split]}


def native(split):
    return SOURCE / "reviews" / "main" / split


def initialize_working(gold, bundle, split):
    src, out = native(split), working(split)
    out.mkdir(parents=True, exist_ok=True)
    mapping = load(src / "mapping_private.json")
    part = subset(gold, bundle, split)
    if mapping["bundle_hash"] != sha(canonical(part)) or mapping["inventory_hash"] != gold.manifest["inventory_hash"]:
        raise ValueError("Original review packets differ from the saved split bundle")
    for filename in ("mapping_private.json", *LABEL_FILES):
        target = out / filename
        if not target.exists():
            target.write_bytes((src / filename).read_bytes())
    if load(out / "mapping_private.json") != mapping:
        raise ValueError("Working mapping changed")
    records = {"S" + binding(gold,r)[:16]:r for r in part["records"]}
    for filename in LABEL_FILES[:2]:
        labels=load(out / filename)
        if set(labels)!=set(records):
            raise ValueError("Working label membership differs from the split")
        if any(labels[s]["binding"]!=binding(gold,r) for s,r in records.items()):
            raise ValueError("Working label is bound to a different saved response")
    return part, mapping


def readiness():
    splits={}
    for split in SPLITS:
        folder=working(split)
        if not folder.exists():
            splits[split]={"status":"not_prepared"}
            continue
        answers,contexts,relevance=[load(folder/name) for name in LABEL_FILES]
        ac=Counter(v["status"] for v in answers.values())
        cc=Counter(v["status"] for v in contexts.values())
        total=sum(len(v["grades"]) for v in relevance.values())
        done=sum(x["grade"] is not None for v in relevance.values() for x in v["grades"].values())
        receipts={phase:(HANDOFF/"_private"/f"{split}_{phase}_import_receipt.json").exists()
                  for phase in ("contexts","answers","relevance")}
        complete=(ac=={"complete":80} and cc=={"complete":48,"not_applicable":32}
                  and done==total and all(receipts.values()))
        splits[split]={"status":"complete" if complete else "awaiting_adjudication",
                       "questions":20,"answers":dict(ac),"contexts":dict(cc),
                       "relevance_complete":done,"relevance_total":total,"import_receipts":receipts}
    return {"schema":"exploratory_review_readiness_v1",
            "status":"ready" if all(s.get("status")=="complete" for s in splits.values()) else "awaiting_adjudication",
            "splits":splits,"final_test":"80 questions already adjudicated; original labels remain unchanged",
            "supplementary_120_semantic_results_available":all(s.get("status")=="complete" for s in splits.values()),
            "pending_is_not_zero":True}


def protected_inputs():
    presentation=BENCH/"thesis_results_v2"
    previous=load(presentation/"validation.json")
    paths={ROOT/name for name in previous["input_files_sha256"]}
    paths.update(p for p in presentation.rglob("*") if p.is_file())
    paths.add(ROOT/"derived/build_thesis_presentation_v2.py")
    preparation=HANDOFF/"preparation_validation.json"
    earlier=load(preparation).get("input_files_sha256",{}) if preparation.exists() else {}
    paths.update(ROOT/name for name in earlier)
    hashes={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted(paths)}
    for key,value in {**previous["input_files_sha256"],**previous["output_files_sha256"]}.items():
        if hashes[key]!=value:
            raise ValueError(f"Certified source changed: {key}")
    for key,value in earlier.items():
        if hashes[key]!=value:
            raise ValueError(f"Prepared review source changed: {key}")
    return hashes


def check_protected(hashes):
    if any(sha((ROOT/name).read_bytes())!=value for name,value in hashes.items()):
        raise ValueError("An original experiment, final-test or presentation artifact changed")
