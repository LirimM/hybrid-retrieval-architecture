"""Sample a separate construction process so native indexing cannot block its sampler."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from evaluation_core import ROOT, canonical, load, sha
from performance_measurements import MemoryMonitor
from profile_index_construction import BUILDS
from run_experiment import file_hash


def run(name):
    if not name or Path(name).name != name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in name):
        raise ValueError("Use a simple new build name")
    folder = BUILDS / name
    log = BUILDS / (name + ".external.log")
    if folder.exists() or log.exists():
        raise ValueError("External construction profiling requires a new directory/log")
    BUILDS.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as stream:
        proc = subprocess.Popen([sys.executable, str(ROOT / "derived/profile_index_construction.py"), "--name", name],
            cwd=ROOT, stdout=stream, stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        with MemoryMonitor([proc.pid]) as monitor:
            code = proc.wait()
    if code:
        raise RuntimeError(f"Construction failed with code {code}; inspect {log}")
    result = load(folder / "profile.json")
    result.pop("profile_hash")
    result["inner_profile_sha256"] = file_hash(folder / "profile.json")
    result["external_sampler_sha256"] = file_hash(Path(__file__))
    result["external_memory"] = monitor.summary()
    result["external_memory_scope"] = "Entire separate construction job, including imports and validation. The inner thread sampler is retained for audit but can be delayed by native code holding the GIL."
    result["profile_hash"] = sha(canonical(result))
    target = folder / "external_profile.json"
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(target), "validated_vectors": result["validated_vectors"],
                      "construction_seconds": result["stages"]["chroma_create_insert_seconds"], "external_memory": result["external_memory"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    run(parser.parse_args().name)
