"""Measured elapsed times and Windows process-tree memory, using only stdlib."""
from __future__ import annotations

import ctypes
import os
import re
import subprocess
import threading
import time
from collections import defaultdict

from evaluation_core import percentile


def windows_processes():
    from ctypes import wintypes as w
    class Entry(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
                    ("heap", ctypes.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                    ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD), ("name", w.WCHAR * 260)]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype = w.HANDLE
    kernel.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]
    kernel.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.CreateToolhelp32Snapshot(2, 0)
    if handle == w.HANDLE(-1).value:
        raise OSError(ctypes.get_last_error(), "Process snapshot failed")
    result, entry = {}, Entry(); entry.size = ctypes.sizeof(Entry)
    try:
        more = kernel.Process32FirstW(handle, ctypes.byref(entry))
        while more:
            result[entry.pid] = {"parent": entry.parent, "name": entry.name}
            more = kernel.Process32NextW(handle, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(handle)
    return result


def windows_memory(pid):
    from ctypes import wintypes as w
    class Counters(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [(name, ctypes.c_size_t) for name in
            ("peak_ws", "ws", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile", "private")]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.POINTER(Counters), w.DWORD]
    handle = kernel.OpenProcess(0x410, False, pid)
    if not handle:
        return None
    try:
        counter = Counters(); counter.cb = ctypes.sizeof(counter)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counter), counter.cb):
            return None
        return {"rss_bytes": counter.ws, "private_commit_bytes": counter.private}
    finally:
        kernel.CloseHandle(handle)


def descendants(processes, roots):
    selected = set(roots)
    while True:
        added = {pid for pid, p in processes.items() if p["parent"] in selected} - selected
        if not added:
            return selected & processes.keys()
        selected |= added


def listener_pids(ports=(8000, 11434)):
    result = {}
    text = subprocess.check_output(["netstat", "-ano", "-p", "tcp"], text=True)
    for line in text.splitlines():
        m = re.search(r"TCP\s+127\.0\.0\.1:(\d+)\s+\S+\s+LISTENING\s+(\d+)", line)
        if m and int(m[1]) in ports:
            result[int(m[1])] = int(m[2])
    if set(result) != set(ports):
        raise RuntimeError("Cannot identify all local service listeners for memory measurement")
    return result


class MemoryMonitor:
    def __init__(self, roots, interval=.25):
        self.roots, self.interval = list(roots), interval
        self.samples, self.errors = [], []
        self.stopped = threading.Event()

    def sample(self):
        if os.name != "nt":
            raise RuntimeError("This memory collector implements Windows process counters only")
        processes = windows_processes()
        rows = []
        for pid in sorted(descendants(processes, self.roots)):
            counters = windows_memory(pid)
            if counters is not None:
                rows.append({"pid": pid, "name": processes[pid]["name"], **counters})
        self.samples.append({"elapsed_seconds": time.perf_counter() - self.started, "processes": rows})

    def loop(self):
        while not self.stopped.wait(self.interval):
            try:
                self.sample()
            except Exception as exc:
                self.errors.append(str(exc))

    def __enter__(self):
        self.started = time.perf_counter()
        self.sample()
        self.thread = threading.Thread(target=self.loop, daemon=True); self.thread.start()
        return self

    def __exit__(self, *_):
        self.stopped.set(); self.thread.join(); self.sample()

    def summary(self):
        by_pid = defaultdict(list)
        for sample in self.samples:
            for row in sample["processes"]:
                by_pid[row["pid"]].append(row)
        gaps = [b["elapsed_seconds"] - a["elapsed_seconds"] for a, b in zip(self.samples, self.samples[1:])]
        return {"roots": self.roots, "sampling_interval_seconds": self.interval, "samples": len(self.samples),
                "observed_sampling_gap_p50_seconds": percentile(gaps, .5),
                "observed_sampling_gap_max_seconds": max(gaps, default=None),
                "sampled_peak_sum_rss_bytes": max((sum(p["rss_bytes"] for p in s["processes"]) for s in self.samples), default=None),
                "sampled_peak_sum_private_commit_bytes": max((sum(p["private_commit_bytes"] for p in s["processes"]) for s in self.samples), default=None),
                "processes": [{"pid": pid, "name": rows[0]["name"], "peak_rss_bytes": max(r["rss_bytes"] for r in rows),
                               "peak_private_commit_bytes": max(r["private_commit_bytes"] for r in rows)} for pid, rows in sorted(by_pid.items())],
                "errors": self.errors,
                "limitations": "Sampled process working sets can double-count shared pages; private commit is not private resident memory. Neither is GPU memory or machine-wide physical usage."}


def timing_summary(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["condition"], row["system"])].append(row)
    out = {}
    for (condition, system), group in sorted(grouped.items()):
        measurements = {}
        for field in ("client_seconds", "api_seconds", "generation_seconds", "retrieval_and_overhead_seconds", "ollama_load_seconds", "decode_tokens_per_second"):
            values = [r[field] for r in group if r.get(field) is not None]
            measurements[field] = {"n": len(values), "p50": percentile(values, .5), "p95": percentile(values, .95)}
        out[condition + "/" + system] = {"responses": len(group), "measurements": measurements,
            "sampled_peak_sum_rss_bytes": max(r["memory"]["sampled_peak_sum_rss_bytes"] for r in group),
            "small_sample": len(group) < 20}
    return out
