"""Windows foreground RAM guard for a single supervised API process.

This stops only the process opened at startup if available physical RAM falls
below the chosen threshold. It does not replace observing the machine.
"""
from __future__ import annotations

import argparse
import ctypes
import subprocess
import sys
import time

PROCESS_TERMINATE = 0x0001
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102


def available_bytes(kernel):
    status = ctypes.create_string_buffer(64)
    ctypes.c_ulong.from_buffer(status).value = ctypes.sizeof(status)
    if not kernel.GlobalMemoryStatusEx(status):
        raise OSError(ctypes.get_last_error(), "GlobalMemoryStatusEx failed")
    return int.from_bytes(status.raw[16:24], "little")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True, help="API process to stop on low RAM")
    parser.add_argument("--min-free-gib", type=float, default=2.0)
    parser.add_argument("--interval", type=float, default=0.2)
    args = parser.parse_args()
    if sys.platform != "win32" or args.pid <= 0 or args.min_free_gib <= 0 or args.interval <= 0:
        parser.error("requires Windows, a positive PID, RAM threshold and interval")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(PROCESS_TERMINATE | SYNCHRONIZE, 0, args.pid)
    if not handle:
        raise OSError(ctypes.get_last_error(), f"Cannot open API PID {args.pid}")
    minimum = float("inf")
    last_report = 0.0
    try:
        while kernel.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT:
            free_gib = available_bytes(kernel) / 2**30
            minimum = min(minimum, free_gib)
            if free_gib < args.min_free_gib:
                print(f"RAM guard stopping PID {args.pid}: {free_gib:.2f} GiB free < {args.min_free_gib:.2f} GiB", flush=True)
                stopped = subprocess.run(["taskkill", "/PID", str(args.pid), "/T", "/F"],
                                         capture_output=True, text=True)
                if stopped.returncode and kernel.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT:
                    raise RuntimeError(f"Could not stop API process tree: {stopped.stderr.strip()}")
                return 2
            now = time.monotonic()
            if now - last_report >= 5:
                print(f"RAM guard: {free_gib:.2f} GiB free; minimum {minimum:.2f} GiB", flush=True)
                last_report = now
            time.sleep(args.interval)
        print(f"API exited; minimum observed free RAM {minimum:.2f} GiB", flush=True)
    except KeyboardInterrupt:
        print(f"RAM guard stopped; minimum observed free RAM {minimum:.2f} GiB", flush=True)
    finally:
        kernel.CloseHandle(handle)


if __name__ == "__main__":
    raise SystemExit(main())
