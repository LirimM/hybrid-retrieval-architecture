"""Capture hardware/runtime facts without host/user identifiers or changing settings."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import ctypes
import winreg
from datetime import datetime, timezone
from pathlib import Path

from evaluation_core import canonical, sha, ROOT
from local_http import json_request


def capture():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu = {"name": winreg.QueryValueEx(key, "ProcessorNameString")[0].strip(),
               "nominal_mhz": winreg.QueryValueEx(key, "~MHz")[0], "logical_processors": os.cpu_count()}
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in
            ("total_physical", "available_physical", "total_pagefile", "available_pagefile", "total_virtual", "available_virtual", "extended")]
    memory = Memory(); memory.length = ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise OSError("Unable to read Windows physical memory capacity")
    hardware = {"cpu": cpu, "total_physical_memory_bytes": memory.total_physical,
                "source": "Read-only Windows processor registry, logical processor count and GlobalMemoryStatusEx"}
    power = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True)
    gpu = None
    executable = shutil.which("nvidia-smi")
    if executable:
        result = subprocess.run([executable, "--query-gpu=name,driver_version,memory.total,power.limit", "--format=csv,noheader,nounits"], capture_output=True, text=True)
        gpu = {"query": "name,driver_version,memory.total MiB,power.limit W", "returncode": result.returncode,
               "output": result.stdout.strip(), "error": result.stderr.strip() or None}
    out = {"schema": "research_environment_v1", "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
        "hardware": hardware, "power_scheme": power.stdout.strip() if power.returncode == 0 else None,
        "nvidia_smi": gpu, "ollama_version": json_request(os.environ.get("THESIS_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/version"),
        "packages": {name: importlib.metadata.version(name) for name in
            ("chromadb", "bm25s", "torch", "transformers", "numpy", "fastapi", "pydantic", "networkx", "rdflib", "pyshacl")},
        "limitations": "Observed hardware/settings snapshot; no power plan, CPU affinity, GPU clocks or thermal settings were changed."}
    out["environment_hash"] = sha(canonical(out))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / "derived").resolve()):
        raise ValueError("Use a new output file under derived")
    value = capture()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(value, indent=2), encoding="utf-8")
    print(json.dumps({"environment_hash": value["environment_hash"], "hardware": value["hardware"], "ollama_version": value["ollama_version"]}))
