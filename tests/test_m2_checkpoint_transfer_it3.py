from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.m2_checkpoint_transfer_it3 import (
    append_verified_chunk,
    finalize_transfer,
    sha256_file,
    split_checkpoint,
    verified_prefix_count,
)


class M2CheckpointTransferIT3(unittest.TestCase):
    def test_split_resume_and_finalize_only_after_full_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pt"
            payload = bytes(range(251)) * 7
            source.write_bytes(payload)
            chunk_dir = root / "chunks"
            manifest_path = root / "transfer.json"
            manifest = split_checkpoint(source, chunk_dir, manifest_path, chunk_size=300)
            partial = root / "source.pt.part"
            complete = root / "source.pt.complete"

            append_verified_chunk(partial, chunk_dir / manifest["chunks"][0]["name"], manifest, 0)
            self.assertEqual(verified_prefix_count(partial, manifest), 1)
            with self.assertRaises(ValueError):
                finalize_transfer(partial, complete, manifest)

            for index in range(1, len(manifest["chunks"])):
                append_verified_chunk(partial, chunk_dir / manifest["chunks"][index]["name"], manifest, index)
            finalize_transfer(partial, complete, manifest)
            self.assertFalse(partial.exists())
            self.assertEqual(sha256_file(complete), manifest["source_sha256"])

    def test_rejects_corrupt_chunk_and_partial_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pt"
            source.write_bytes(b"abcdefgh")
            chunk_dir = root / "chunks"
            manifest = split_checkpoint(source, chunk_dir, root / "transfer.json", chunk_size=4)
            corrupt = root / "corrupt.bin"
            corrupt.write_bytes(b"xxxx")
            with self.assertRaises(ValueError):
                append_verified_chunk(root / "out.pt.part", corrupt, manifest, 0)

            partial = root / "out.pt.part"
            partial.write_bytes(b"xxxx")
            with self.assertRaises(ValueError):
                verified_prefix_count(partial, manifest)


if __name__ == "__main__":
    unittest.main()
