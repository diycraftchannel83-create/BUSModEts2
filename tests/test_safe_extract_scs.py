from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.ets2.safe_extract_scs import safe_extract_scs


class SafeExtractScsTests(unittest.TestCase):
    def test_extracts_valid_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "valid.scs"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("vehicle/bus/model.pmd", b"model")
                zf.writestr("def/vehicle/bus.sii", b"definition")
            destination = root / "out"
            self.assertEqual(safe_extract_scs(archive, destination), 2)
            self.assertEqual((destination / "vehicle/bus/model.pmd").read_bytes(), b"model")

    def test_rejects_path_traversal_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.scs"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("safe/file.txt", b"safe")
                zf.writestr("../escape.txt", b"escape")
            destination = root / "out"
            with self.assertRaises(ValueError):
                safe_extract_scs(archive, destination)
            self.assertFalse((destination / "safe/file.txt").exists())
            self.assertFalse((root / "escape.txt").exists())

    def test_requires_empty_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "valid.scs"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("file.txt", b"content")
            destination = root / "out"
            destination.mkdir()
            (destination / "keep.txt").write_text("keep")
            with self.assertRaises(ValueError):
                safe_extract_scs(archive, destination)
            self.assertEqual((destination / "keep.txt").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
