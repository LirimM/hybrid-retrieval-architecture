"""Archive the exact source bytes pinned by a research lock for later reproduction."""
import argparse
import io
import zipfile
from pathlib import Path

from evaluation_core import ROOT, canonical, load, sha, verify_hash
from run_experiment import file_hash


def archive(lock_path, output):
    lock = load(lock_path); verify_hash(lock, "lock_hash")
    core = lock["base_experiment_lock"]; verify_hash(core, "lock_hash")
    names = {**core["evaluator_files_sha256"], **core["configuration"]["runtime_fingerprint"], **lock["research_files"]}
    entries = {}
    for name, digest in names.items():
        path = ROOT / "derived" / name
        if file_hash(path) != digest:
            raise ValueError("Cannot snapshot changed locked code: " + name)
        entries["derived/" + name] = path.read_bytes()
    supplement = ROOT / "derived/benchmark/evaluation_controls_supplement_v1.md"
    if file_hash(supplement) != lock["supplement_sha256"]:
        raise ValueError("Controls supplement differs from lock")
    entries["derived/benchmark/evaluation_controls_supplement_v1.md"] = supplement.read_bytes()
    entries["snapshot_manifest.json"] = canonical({"schema": "research_code_snapshot_v1", "lock_hash": lock["lock_hash"],
        "files_sha256": {name: sha(data) for name, data in entries.items()},
        "note": "Exact byte preservation; models, vector data and Python dependencies are separately pinned by the research lock."})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive_file:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            archive_file.writestr(info, data)
    if output.exists() or not output.resolve().is_relative_to((ROOT / "derived").resolve()):
        raise ValueError("Use a new output file under derived")
    output.parent.mkdir(parents=True, exist_ok=True); output.write_bytes(buffer.getvalue())
    return {"files": len(entries), "sha256": file_hash(output), "output": str(output)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(); print(archive(args.lock, args.output))
