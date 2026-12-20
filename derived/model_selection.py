"""Resolve the generator lock used by a fresh experiment."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOCK = ROOT / "derived/model_lock.json"


def lock_path() -> Path:
    value = os.environ.get("THESIS_MODEL_LOCK")
    path = (Path(value) if value else DEFAULT_LOCK).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("THESIS_MODEL_LOCK must be a file inside this checkout")
    return path


def load_lock() -> dict:
    lock = json.loads(lock_path().read_text(encoding="utf-8"))
    if not all(lock.get(key, {}).get(field) for key, field in
               (("generator", "name"), ("generator", "digest"),
                ("reranker", "repo"), ("reranker", "revision"))):
        raise ValueError("Incomplete generator/reranker model lock")
    return lock
