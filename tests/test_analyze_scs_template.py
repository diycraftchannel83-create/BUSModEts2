from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.ets2.analyze_scs_template import inspect_archive


class AnalyzeScsTemplateTests(unittest.TestCase):
    def test_material_texture_slots_are_mapped(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = Path(tmp) / "sample.scs"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "material/vehicle/body.mat",
                    'effect : "eut2.dif"\ntexture[0] : "/vehicle/truck/body.dds"\n',
                )
                archive.writestr("vehicle/truck/body.dds", b"not-a-real-dds")
                archive.writestr("def/vehicle/truck/sample.sii", 'name: "sample"\n')

            report = inspect_archive(str(archive_path))
            self.assertEqual(report["materials_with_texture_refs"], 1)
            self.assertEqual(report["material_texture_slot_count"], 1)
            slot = report["material_texture_map"][0]["texture_slots"][0]
            self.assertEqual(slot["path"], "/vehicle/truck/body.dds")
            self.assertEqual(slot["role_hint"], "possible-diffuse-or-base-color")
            self.assertTrue(report["checks"]["vehicle_definitions"])

    def test_material_without_texture_reference_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = Path(tmp) / "empty.scs"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("material/empty.mat", 'effect : "eut2.dif"\n')
            report = inspect_archive(str(archive_path))
            self.assertEqual(report["material_texture_map"][0]["texture_slots"], [])
            self.assertEqual(report["materials_with_texture_refs"], 0)

    def test_reports_skin_definition_candidates_as_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = Path(tmp) / "skin.scs"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "def/vehicle/truck/paint_job/sample.sii",
                    'accessory_paint_job_data : sample.paint_job {\\n name: "Sample"\\n }\\n',
                )
            report = inspect_archive(str(archive_path))
            self.assertEqual(report["skin_definition_candidate_count"], 1)
            candidate = report["skin_definition_candidates"][0]
            self.assertEqual(candidate["file"], "def/vehicle/truck/paint_job/sample.sii")
            self.assertIn("paint_job", candidate["marker_types"])


if __name__ == "__main__":
    unittest.main()
