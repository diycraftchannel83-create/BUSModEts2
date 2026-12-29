from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.ets2.create_skin_workspace import create_workspace


class CreateSkinWorkspaceTests(unittest.TestCase):
    def test_creates_workspace_and_checks_material_texture_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "template"
            (root / "material").mkdir(parents=True)
            (root / "vehicle").mkdir()
            (root / "material" / "body.mat").write_text(
                'texture[0] : "/vehicle/body.dds"\n', encoding="utf-8"
            )
            (root / "vehicle" / "body.dds").write_bytes(b"texture-data")
            destination = Path(tmp) / "new-skin"
            result = create_workspace(
                str(root), "material/body.mat", "vehicle/body.dds", str(destination), "Test Skin"
            )
            self.assertEqual(result["workflow_state"], "texture-workspace-created")
            self.assertEqual(result["selected_texture_reference_status"], "matched")
            self.assertEqual(result["matching_material_references"], ["/vehicle/body.dds"])
            self.assertEqual((destination / "texture" / "livery_source.dds").read_bytes(), b"texture-data")
            self.assertTrue((destination / "skin-project.json").is_file())
            self.assertIn("not a ready-to-install SCS mod", (destination / "README.txt").read_text())

    def test_warns_when_selected_texture_is_not_referenced_by_material(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "template"
            root.mkdir()
            (root / "body.mat").write_text('texture[0] : "/vehicle/other.dds"\n', encoding="utf-8")
            (root / "body.dds").write_bytes(b"texture")
            result = create_workspace(
                str(root), "body.mat", "body.dds", str(Path(tmp) / "workspace")
            )
            self.assertEqual(result["selected_texture_reference_status"], "not-matched")
            self.assertTrue(any("not found among quoted texture references" in item for item in result["warnings"]))

    def test_does_not_treat_matching_filename_as_verified_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "template"
            root.mkdir()
            (root / "body.mat").write_text(
                'texture[0] : "/different-folder/body.dds"\\n', encoding="utf-8"
            )
            (root / "body.dds").write_bytes(b"texture")
            result = create_workspace(
                str(root), "body.mat", "body.dds", str(Path(tmp) / "workspace")
            )
            self.assertEqual(result["selected_texture_reference_status"], "basename-only-candidate")
            self.assertEqual(result["matching_material_references"], [])
            self.assertEqual(result["basename_only_texture_candidates"], ["/different-folder/body.dds"])
            self.assertTrue(any("filename matches" in item for item in result["warnings"]))

    def test_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "template"
            root.mkdir()
            with self.assertRaises(ValueError):
                create_workspace(str(root), "../outside.mat", "body.dds", str(Path(tmp) / "out"))

    def test_refuses_nonempty_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "template"
            root.mkdir()
            (root / "body.mat").write_text("material", encoding="utf-8")
            (root / "body.dds").write_bytes(b"texture")
            destination = Path(tmp) / "out"
            destination.mkdir()
            (destination / "keep.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(ValueError):
                create_workspace(str(root), "body.mat", "body.dds", str(destination))
            self.assertEqual((destination / "keep.txt").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
