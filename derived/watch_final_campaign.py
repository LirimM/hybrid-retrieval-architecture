"""Publish local progress bars and prevent idle sleep while the campaign runs."""
from __future__ import annotations

import ctypes
import json
import msvcrt
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "derived/artifacts/candidate/experiments/final_campaign_v1"
OUTPUT = ROOT / "derived/benchmark/final_execution_v1/execution_status.md"


def running(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.GetExitCodeProcess.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
    finally:
        kernel.CloseHandle(handle)


def render(state):
    alive = state["status"] == "running" and running(state["supervisor_pid"])
    status = state["status"] if state["status"] != "running" or alive else "interrupted"
    lines = ["# Final experiment execution", "", f"**Status: {status}.** Active phase: `{state.get('active_phase')}`.",
             "", f"Last recorded activity (UTC): {state['updated_utc']}.", "",
             "| Phase | Progress | Validated responses | Status |", "|---|---|---:|---|"]
    for name, row in state["phases"].items():
        fraction = row["completed"] / row["planned"]
        filled = min(10, int(fraction * 10))
        bar = "█" * filled + "░" * (10-filled)
        lines.append(f"| {name} | `{bar}` {fraction:.1%} | {row['completed']}/{row['planned']} | {row['status']} |")
    lines.extend(["", "Main/repeat/performance rows are generations. Controls include retrieval-only requests,",
                  "96 oracle generations and 24 negative oracle requests without generation.",
                  "Warmups are excluded. Collection progress is not answer accuracy.", "",
                  "Live details: `derived/artifacts/candidate/experiments/final_campaign_v1/status.json`.",
                  "Logs: the same directory, one file per invocation.",
                  "Validated main answers: `derived/artifacts/candidate/experiments/final_main_v1/run/raw/`.",
                  "On full completion: `derived/benchmark/final_experiment_v1/README.md` and `main_answers.md`.", ""])
    if state.get("error"):
        lines.extend(["## Failure", "", state["error"], "", "No failed answer is automatically regenerated.", ""])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return alive


def main():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.SetThreadExecutionState.argtypes = (ctypes.c_ulong,)
    kernel.SetThreadExecutionState.restype = ctypes.c_ulong
    with (FOLDER / "watcher.lock").open("a+b") as guard:
        if guard.tell() == 0:
            guard.write(b"1"); guard.flush()
        guard.seek(0)
        msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
        previous = None
        try:
            # Keep system computation available without waking the display or
            # changing the user's persistent Windows power configuration.
            if not kernel.SetThreadExecutionState(0x80000001):
                raise ctypes.WinError(ctypes.get_last_error())
            while True:
                state = json.loads((FOLDER / "status.json").read_text(encoding="utf-8"))
                key = (state["updated_utc"], state["status"])
                alive = running(state["supervisor_pid"]) if state["status"] == "running" else False
                if key != previous or not alive:
                    render(state)
                    previous = key
                if not alive:
                    break
                time.sleep(30)
        finally:
            kernel.SetThreadExecutionState(0x80000000)


if __name__ == "__main__":
    main()
