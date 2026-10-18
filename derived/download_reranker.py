"""Download the pinned official Qwen reranker snapshot under derived/models."""
import os
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
model_dir = HERE / "models" / "qwen3-reranker-0.6b"
lock = json.loads((HERE / "model_lock.json").read_text(encoding="utf-8"))["reranker"]
os.environ["HF_HOME"] = str(HERE / "models" / "hf_cache")

from huggingface_hub import snapshot_download

snapshot_download(repo_id=lock["repo"],
                  revision=lock["revision"],
                  local_dir=str(model_dir),
                  allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model"])
(model_dir / "download_complete.json").write_text(json.dumps({
    "repo": lock["repo"],
    "revision": lock["revision"],
    "model_bytes": (model_dir / "model.safetensors").stat().st_size
}, indent=2), encoding="utf-8")
print(model_dir)
