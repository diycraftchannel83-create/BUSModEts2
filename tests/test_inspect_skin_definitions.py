import tempfile
import unittest
from pathlib import Path

from tools.ets2.inspect_skin_definitions import inspect_definition_text, inspect_directory


class SkinDefinitionInspectorTests(unittest.TestCase):
    def test_extracts_complete_nested_paint_job_block(self):
        source = '''SiiNunit
{
accessory_paint_job_data : paint.test
{
 name: "Test { Coach }"
 data_path: "/def/vehicle/foo.sii"
 nested: { value: 1 }
}
}
'''
        found = inspect_definition_text(source, "def/test.sii")
        self.assertEqual(len(found), 1)
        self.assertIn('name: "Test { Coach }"', found[0]["definition"])
        self.assertIn("nested: { value: 1 }", found[0]["definition"])
        self.assertEqual(found[0]["line_start"], 3)

    def test_ignores_braces_in_comments_and_strings(self):
        source = '''accessory_paint_job_data : paint.test {
 // } ignored
 name: "brace } still text"
 /* { ignored */
 value: 1
}
'''
        found = inspect_definition_text(source)
        self.assertEqual(len(found), 1)
        self.assertIn("value: 1", found[0]["definition"])

    def test_resolves_referenced_resources_and_reports_missing_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "material").mkdir()
            (root / "vehicle").mkdir()
            (root / "vehicle" / "body.dds").write_bytes(b"dds")
            (root / "def.sii").write_text(
                'accessory_paint_job_data : paint.test {\n'
                ' texture: "/vehicle/body.dds"\n'
                ' material: "/material/missing.mat"\n'
                '}\n',
                encoding="utf-8",
            )
            report = inspect_directory(str(root))
            self.assertEqual(report["candidate_block_count"], 1)
            block = report["candidates"][0]
            self.assertEqual(block["resource_references"][0]["resolved_path"], "vehicle/body.dds")
            self.assertEqual(block["missing_resource_references"][0]["reason"], "not-found-in-template")

    def test_unclosed_block_is_not_reported(self):
        self.assertEqual(inspect_definition_text("accessory_paint_job_data : bad { name: 1"), [])


if __name__ == "__main__":
    unittest.main()
