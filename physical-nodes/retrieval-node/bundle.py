"""Build, install, or verify the frozen retrieval-node assets (Python stdlib only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
MANIFEST = HERE / "manifest.json"
CANDIDATE = Path("derived/artifacts/candidate")
RERANKER = Path("derived/models/qwen3-reranker-0.6b")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory() -> dict[str, list[Path]]:
    candidate = [CANDIDATE / name for name in
                 ("build.json", "source_manifest.json", "lookup.sqlite3", "exact_vectors.npz")]
    for name in ("chroma", "reviewed_graph", "development_graph"):
        candidate.extend(sorted(p.relative_to(ROOT) for p in (ROOT / CANDIDATE / name).rglob("*") if p.is_file()))
    reranker = sorted(p.relative_to(ROOT) for p in (ROOT / RERANKER).iterdir() if p.is_file())
    for group in (candidate, reranker):
        for path in group:
            if not (ROOT / path).is_file():
                raise FileNotFoundError(ROOT / path)
    return {"candidate.zip": candidate, "reranker.zip": reranker}


def stopped() -> None:
    for port in (8000, 8001):
        with socket.socket() as sock:
            sock.settimeout(0.2)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Stop Chroma and the retrieval API before copying assets (port {port})")


def build() -> None:
    stopped()
    if MANIFEST.exists() or any(ASSETS.glob("*.zip")):
        raise FileExistsError("Bundle already exists; do not overwrite the frozen package")
    groups = inventory()
    ASSETS.mkdir(parents=True, exist_ok=True)
    result = {"schema": "retrieval_node_assets_v1", "archives": {}}
    for name, paths in groups.items():
        archive = ASSETS / name
        entries = {}
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1,
                             allowZip64=True) as output:
            for path in paths:
                source = ROOT / path
                key = path.as_posix()
                output.write(source, arcname=key)
                entries[key] = {"sha256": digest(source), "bytes": source.stat().st_size}
        result["archives"][name] = {"sha256": digest(archive), "bytes": archive.stat().st_size,
                                    "files": entries}
        print(f"Built {archive}: {len(entries)} files, {archive.stat().st_size:,} bytes", flush=True)
    MANIFEST.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def verify_or_install(install: bool) -> None:
    stopped()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["schema"] != "retrieval_node_assets_v1":
        raise ValueError("Unknown asset manifest")
    for name, meta in manifest["archives"].items():
        archive = ASSETS / name
        if archive.stat().st_size != meta["bytes"] or digest(archive) != meta["sha256"]:
            raise ValueError(f"Archive is absent, incomplete, or corrupt: {name}; run git lfs pull")
        with zipfile.ZipFile(archive) as source:
            if set(source.namelist()) != set(meta["files"]):
                raise ValueError(f"Unexpected archive members: {name}")
            for key, file_meta in meta["files"].items():
                with source.open(key) as packed:
                    checksum = hashlib.sha256()
                    size = 0
                    for block in iter(lambda: packed.read(1024 * 1024), b""):
                        checksum.update(block)
                        size += len(block)
                if size != file_meta["bytes"] or checksum.hexdigest() != file_meta["sha256"]:
                    raise ValueError(f"Archive member differs from manifest: {key}")
                target = ROOT / key
                if target.exists():
                    if target.stat().st_size != file_meta["bytes"] or digest(target) != file_meta["sha256"]:
                        raise ValueError(f"Existing asset differs; refusing to replace: {key}")
                    continue
                if not install:
                    raise FileNotFoundError(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                temp_name = None
                try:
                    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out, source.open(key) as inp:
                        temp_name = out.name
                        shutil.copyfileobj(inp, out, length=1024 * 1024)
                    temp = Path(temp_name)
                    if temp.stat().st_size != file_meta["bytes"] or digest(temp) != file_meta["sha256"]:
                        raise ValueError(f"Extracted asset differs: {key}")
                    os.replace(temp, target)
                finally:
                    if temp_name and Path(temp_name).exists():
                        Path(temp_name).unlink()
        print(f"Verified {name}: {len(meta['files'])} files", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "install", "verify"))
    action = parser.parse_args().command
    if action == "build":
        build()
    else:
        verify_or_install(action == "install")
