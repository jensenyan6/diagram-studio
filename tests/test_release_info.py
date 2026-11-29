from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_info


class ReleaseInfoTests(unittest.TestCase):
    def test_published_assets_match_the_pins(self):
        self.assertTrue(release_info.mermaid_path().is_file())
        self.assertTrue(release_info.rough_path().is_file())

    def test_missing_and_modified_runtime_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(release_info, "ROOT", Path(tmp)):
            with self.assertRaisesRegex(ValueError, "校验失败"):
                release_info.mermaid_path()
            assets = Path(tmp) / "assets"
            assets.mkdir()
            (assets / "mermaid.min.js").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "校验失败"):
                release_info.mermaid_path()

    def test_version_is_read_from_skill_metadata(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(release_info, "ROOT", Path(tmp)):
            (Path(tmp) / "SKILL.md").write_text(
                '---\nname: diagram-studio\nmetadata:\n  version: "2.3.4"\n---\n', encoding="utf-8",
            )
            self.assertEqual(release_info.metadata(), {"name": "diagram-studio", "version": "2.3.4"})
