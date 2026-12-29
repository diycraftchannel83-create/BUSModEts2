from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "ets2" / "validate_scs_project.py"


class ScsProjectValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.manifest = self.root / "manifest.sii"
        self.manifest.write_text(
            'SiiNunit\\n{\\nmod_package : .test\\n{\\n'
            ' package_version: "1.0"\\n display_name: "Test"\\n'
            ' category[]: "truck"\\n}\\n}\\n',
            encoding="utf-8",
        )
        (self.project / "model.pim").write_text("model", encoding="utf-8")
        (self.project / "model.pit").write_text("materials", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_validator(self):
        report = self.root / "report.json"
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--project-base", str(self.project),
             "--manifest", str(self.manifest), "--json", str(report)],
            capture_output=True, text=True, timeout=15,
        )
        data = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
        return result, data

    def test_minimal_project_passes_with_texture_warning(self):
        result, report = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report["status"], "ready-for-conversion-with-warnings")
        self.assertEqual(report["modelPimCount"], 1)
        self.assertEqual(report["modelPitCount"], 1)
        self.assertTrue(any("No texture image files" in item for item in report["warnings"]))

    def test_missing_pit_blocks_project(self):
        (self.project / "model.pit").unlink()
        result, report = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(report["status"], "blocked")
        self.assertTrue(any(".pit" in item for item in report["errors"]))

    def test_missing_referenced_texture_blocks_project(self):
        material_dir = self.project / "vehicle" / "skins"
        material_dir.mkdir(parents=True)
        (self.project / "body.mat").write_text(
            'texture : "vehicle/skins/body.tobj"\\n', encoding="utf-8"
        )
        result, report = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("Referenced resource not found" in item for item in report["errors"]))

    def test_manifest_placeholder_blocks_project(self):
        self.manifest.write_text(
            'SiiNunit\\n{\\nmod_package : .test\\n{\\n'
            ' display_name: "REPLACE_NAME"\\n}\\n}\\n',
            encoding="utf-8",
        )
        result, report = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("placeholders" in item for item in report["errors"]))

    def test_resource_path_cannot_escape_project_base(self):
        (self.project / "body.mat").write_text(
            'texture : "../outside.tobj"\\n', encoding="utf-8"
        )
        result, report = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("escapes project base" in item for item in report["errors"]))


if __name__ == "__main__":
    unittest.main()
