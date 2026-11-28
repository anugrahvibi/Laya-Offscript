"""Chunked, hash-verified transfer for IT3 checkpoint artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

CHUNK_SIZE = 128 * 1024 * 1024
HASH_BLOCK = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(HASH_BLOCK), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".part")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def _chunk_hashes(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise ValueError("transfer manifest has no chunk list")
    expected_size = int(manifest["source_size"])
    chunk_size = int(manifest["chunk_size"])
    total = 0
    for index, chunk in enumerate(chunks):
        if chunk.get("name") != f"chunk_{index:05d}.bin":
            raise ValueError("transfer manifest has an unexpected chunk name")
        size = int(chunk["size"])
        if not 0 < size <= chunk_size or (index < len(chunks) - 1 and size != chunk_size):
            raise ValueError("transfer manifest has an invalid chunk size")
        digest = chunk.get("sha256", "")
        if len(digest) != 64:
            raise ValueError("transfer manifest has an invalid chunk hash")
        total += size
    if total != expected_size:
        raise ValueError("transfer chunk sizes do not match source size")
    if len(manifest.get("source_sha256", "")) != 64:
        raise ValueError("transfer manifest has an invalid source hash")
    return chunks


def split_checkpoint(
    source: Path,
    chunk_dir: Path,
    manifest_path: Path,
    chunk_size: int = CHUNK_SIZE,
) -> dict[str, Any]:
    if chunk_size < 1:
        raise ValueError("chunk size must be positive")
    if not source.is_file():
        raise FileNotFoundError(source)
    chunk_dir.mkdir(parents=True, exist_ok=True)
    source_hash = hashlib.sha256()
    chunks: list[dict[str, Any]] = []
    with source.open("rb") as handle:
        index = 0
        while True:
            payload = handle.read(chunk_size)
            if not payload:
                break
            source_hash.update(payload)
            name = f"chunk_{index:05d}.bin"
            chunk_path = chunk_dir / name
            chunk_hash = hashlib.sha256(payload).hexdigest()
            if chunk_path.exists():
                if chunk_path.stat().st_size != len(payload) or sha256_file(chunk_path) != chunk_hash:
                    raise ValueError(f"existing transfer chunk differs: {chunk_path}")
            else:
                temp = chunk_path.with_name(chunk_path.name + ".part")
                with temp.open("wb") as out:
                    out.write(payload)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(temp, chunk_path)
            chunks.append({"name": name, "size": len(payload), "sha256": chunk_hash})
            index += 1
    expected_names = {chunk["name"] for chunk in chunks}
    extras = {path.name for path in chunk_dir.iterdir() if path.is_file()} - expected_names
    if extras:
        raise ValueError(f"unexpected files in transfer chunk directory: {sorted(extras)}")
    manifest = {
        "source_path": str(source),
        "source_size": source.stat().st_size,
        "source_sha256": source_hash.hexdigest(),
        "chunk_size": chunk_size,
        "remote_chunk_dir": str(chunk_dir),
        "chunks": chunks,
    }
    _chunk_hashes(manifest)
    _write_json(manifest_path, manifest)
    return manifest


def verified_prefix_count(partial: Path, manifest: dict[str, Any]) -> int:
    chunks = _chunk_hashes(manifest)
    if not partial.exists():
        return 0
    size = partial.stat().st_size
    if size > int(manifest["source_size"]):
        raise ValueError("partial transfer is larger than its source")
    complete = 0
    consumed = 0
    with partial.open("rb") as handle:
        for chunk in chunks:
            if consumed + int(chunk["size"]) > size:
                break
            digest = hashlib.sha256()
            remaining = int(chunk["size"])
            while remaining:
                block = handle.read(min(HASH_BLOCK, remaining))
                if not block:
                    raise ValueError("partial transfer ended inside a chunk")
                digest.update(block)
                remaining -= len(block)
            if digest.hexdigest() != chunk["sha256"]:
                raise ValueError(f"previously downloaded chunk {complete} failed verification")
            consumed += int(chunk["size"])
            complete += 1
    if consumed != size:
        raise ValueError("partial transfer ends in the middle of a chunk")
    return complete


def append_verified_chunk(
    partial: Path,
    chunk_path: Path,
    manifest: dict[str, Any],
    index: int,
) -> None:
    chunks = _chunk_hashes(manifest)
    if not 0 <= index < len(chunks):
        raise IndexError(index)
    expected_offset = sum(int(item["size"]) for item in chunks[:index])
    current_size = partial.stat().st_size if partial.exists() else 0
    if current_size != expected_offset:
        raise ValueError("partial transfer is not positioned at the requested chunk")
    chunk = chunks[index]
    if chunk_path.stat().st_size != int(chunk["size"]) or sha256_file(chunk_path) != chunk["sha256"]:
        raise ValueError(f"downloaded chunk {index} failed verification")
    partial.parent.mkdir(parents=True, exist_ok=True)
    with chunk_path.open("rb") as source, partial.open("ab") as target:
        while True:
            block = source.read(HASH_BLOCK)
            if not block:
                break
            target.write(block)
        target.flush()
        os.fsync(target.fileno())


def finalize_transfer(partial: Path, destination: Path, manifest: dict[str, Any]) -> None:
    chunks = _chunk_hashes(manifest)
    if verified_prefix_count(partial, manifest) != len(chunks):
        raise ValueError("transfer is incomplete")
    if sha256_file(partial) != manifest["source_sha256"]:
        raise ValueError("assembled source hash does not match transfer manifest")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    os.replace(partial, destination)


def download_checkpoint(
    session: str,
    remote_manifest: str,
    local_manifest: Path,
    partial: Path,
    destination: Path,
    *,
    chunk_dir: str | None = None,
) -> Path:
    if not local_manifest.exists():
        subprocess.run(
            ["colab", "download", remote_manifest, str(local_manifest), "--session", session],
            check=True,
        )
    manifest = json.loads(local_manifest.read_text(encoding="utf-8"))
    chunks = _chunk_hashes(manifest)
    remote_dir = chunk_dir or manifest.get("remote_chunk_dir")
    if not remote_dir:
        raise ValueError("remote chunk directory is missing")
    start = verified_prefix_count(partial, manifest)
    print(f"Verified {start}/{len(chunks)} existing chunks", flush=True)
    for index in range(start, len(chunks)):
        chunk = chunks[index]
        temp = partial.with_name(partial.name + ".download")
        if temp.exists():
            try:
                if temp.stat().st_size != int(chunk["size"]) or sha256_file(temp) != chunk["sha256"]:
                    temp.unlink()
            except OSError:
                temp.unlink(missing_ok=True)
        if not temp.exists():
            remote_path = f"{remote_dir.rstrip('/')}/{chunk['name']}"
            subprocess.run(
                ["colab", "download", remote_path, str(temp), "--session", session],
                check=True,
            )
        append_verified_chunk(partial, temp, manifest, index)
        temp.unlink()
        print(f"Verified and saved chunk {index + 1}/{len(chunks)}", flush=True)
    finalize_transfer(partial, destination, manifest)
    print(f"Complete: {destination} sha256={manifest['source_sha256']}", flush=True)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    split = sub.add_parser("split")
    split.add_argument("--source", type=Path, required=True)
    split.add_argument("--chunk-dir", type=Path, required=True)
    split.add_argument("--manifest", type=Path, required=True)
    split.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    download = sub.add_parser("download")
    download.add_argument("--session", required=True)
    download.add_argument("--remote-manifest", required=True)
    download.add_argument("--local-manifest", type=Path, required=True)
    download.add_argument("--partial", type=Path, required=True)
    download.add_argument("--destination", type=Path, required=True)
    download.add_argument("--chunk-dir")
    args = parser.parse_args()
    if args.command == "split":
        print(json.dumps(split_checkpoint(args.source, args.chunk_dir, args.manifest, args.chunk_size), indent=2))
    else:
        download_checkpoint(args.session, args.remote_manifest, args.local_manifest,
                           args.partial, args.destination, chunk_dir=args.chunk_dir)


if __name__ == "__main__":
    main()
