"""Run the already locked final campaign sequentially, preserving every response."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "derived/artifacts/candidate/experiments"
CAMPAIGN = BASE / "final_campaign_v1"
MAIN = BASE / "final_main_v1"
RESEARCH = BASE / "final_research_v1"
UNITS = ROOT / "derived/benchmark/final_test_atomic_units_v2.approved.json"
PROGRESS = re.compile(r"(?:control |performance )?(\d+)/(\d+)")


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_status(value):
    value["updated_utc"] = now()
    path = CAMPAIGN / "status.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    # Windows readers/antivirus can briefly deny replacement even though both
    # files are writable. Retain the old complete JSON until atomic replacement
    # succeeds, and bound retries so persistent permission errors remain visible.
    deadline = time.monotonic() + 5
    while True:
        try:
            temporary.replace(path)
            break
        except PermissionError as error:
            if getattr(error, "winerror", None) not in (5, 32, 33) or time.monotonic() >= deadline:
                raise
            time.sleep(.05)


def phases():
    common = ["--experiment", str(MAIN), "--units", str(UNITS)]
    rows = [("main", "run_experiment.py", ["collect", *common], MAIN / "run/responses.json", 480)]
    rows += [(f"repeat_{n}", "run_experiment.py", ["collect", *common, "--repetition", str(n)],
              MAIN / f"repeat_{n}/responses.json", 80) for n in (1, 2, 3)]
    common = ["--experiment", RESEARCH.name, "--units", str(UNITS)]
    rows += [(name, "run_research_measurements.py", [name, *common], RESEARCH / name / "completed.json", count)
             for name, count in (("controls", 600), ("performance", 160))]
    return rows


def execute(name, script, arguments, state):
    path = CAMPAIGN / f"{name}_{len(state['invocations']):02d}.log"
    command = [sys.executable, "-u", str(ROOT / "derived" / script), *arguments]
    invocation = {"phase": name, "command": command, "log": str(path.relative_to(ROOT)), "started_utc": now()}
    state["invocations"].append(invocation)
    state["active_phase"] = name
    save_status(state)
    print(f"Starting {name}; log={path}", flush=True)
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    with path.open("x", encoding="utf-8", newline="\n") as log:
        child = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace", env=env)
        invocation["child_pid"] = child.pid
        save_status(state)
        for line in child.stdout:
            log.write(line)
            log.flush()
            print(line.rstrip(), flush=True)
            match = PROGRESS.match(line)
            if match and name in state["phases"]:
                state["phases"][name]["completed"] = int(match[1])
                save_status(state)
        code = child.wait()
    invocation.update(exit_code=code, finished_utc=now())
    save_status(state)
    if code:
        raise RuntimeError(f"{name} stopped with exit code {code}; inspect {path}. No automatic response retry.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--plan", action="store_true", help="Print the sequence without starting collection")
    args = parser.parse_args()
    if args.plan:
        print(json.dumps([{"phase": n, "requests": count, "output": str(output)}
                          for n, _, _, output, count in phases()], indent=2))
        return
    CAMPAIGN.mkdir(parents=True, exist_ok=True)
    # A process-scoped lock prevents two supervisors issuing interleaved requests.
    import msvcrt
    with (CAMPAIGN / "supervisor.lock").open("a+b") as guard:
        if guard.tell() == 0:
            guard.write(b"1"); guard.flush()
        guard.seek(0)
        msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
        state_path = CAMPAIGN / "status.json"
        pins = {str(p.relative_to(ROOT)): digest(p) for p in
                (MAIN / "experiment_lock.json", RESEARCH / "research_lock.json", UNITS)}
        if state_path.exists():
            if not args.resume:
                raise ValueError("Campaign already started; inspect status and use --resume explicitly")
            state = read(state_path)
            if state["pinned_files_sha256"] != pins:
                raise ValueError("Campaign lock/scoring files changed")
        else:
            state = {"schema": "final_campaign_execution_v1", "started_utc": now(),
                     "pinned_files_sha256": pins, "invocations": [],
                     "phases": {n: {"planned": count, "completed": 0, "status": "pending"}
                                for n, _, _, _, count in phases()}}
        state.update(status="running", supervisor_pid=os.getpid())
        save_status(state)
        try:
            execute("check_main", "run_experiment.py", ["check", "--experiment", str(MAIN), "--units", str(UNITS)], state)
            execute("check_research", "run_research_measurements.py", ["check", "--experiment", RESEARCH.name,
                                                                       "--units", str(UNITS)], state)
            for name, script, arguments, output, count in phases():
                phase = state["phases"][name]
                if output.exists():
                    bundle = read(output)
                    if len(bundle["records"]) != count:
                        raise ValueError(f"Incomplete completion artifact: {output}")
                    # Resuming completed phases must not rerun or overwrite them.
                    if not args.resume or phase.get("output_sha256") != digest(output):
                        raise ValueError(f"Unexpected completed output: {output}")
                    continue
                phase["status"] = "running"
                save_status(state)
                if output.parent.exists():
                    arguments = [*arguments, "--resume"]
                execute(name, script, arguments, state)
                if not output.exists() or len(read(output)["records"]) != count:
                    raise ValueError(f"Missing or incomplete output after {name}")
                phase.update(status="complete", completed=count, output_sha256=digest(output), finished_utc=now())
                save_status(state)
            execute("finalize", "finalize_full_experiment.py", [], state)
            state.update(status="complete", active_phase=None, finished_utc=now())
            save_status(state)
        except BaseException as error:
            state.update(status="failed", error=f"{type(error).__name__}: {error}")
            save_status(state)
            raise


if __name__ == "__main__":
    main()
