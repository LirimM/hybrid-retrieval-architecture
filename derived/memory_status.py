"""Physical RAM availability for supervised local runs."""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path


def available_physical_bytes() -> int:
    if sys.platform == "win32":
        status = ctypes.create_string_buffer(64)
        ctypes.c_ulong.from_buffer(status).value = ctypes.sizeof(status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(status):
            raise OSError(ctypes.get_last_error(), "GlobalMemoryStatusEx failed")
        return int.from_bytes(status.raw[16:24], "little")
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text(encoding="ascii").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    raise RuntimeError("Physical memory availability is unsupported on this platform")
