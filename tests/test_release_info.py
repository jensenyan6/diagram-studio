from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_info


class ReleaseInfoTests(unittest.TestCase):
    def test_release_increments_patch_once_per_batch(self):
        log = (release_info.ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        versions = re.findall(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", log, re.M)
        self.assertIn("1.1.0", versions)
        self.assertEqual(len(versions), len(set(versions)), "变更记录中存在重复版本号")
        self.assertEqual(versions[0], release_info.metadata()["version"])
        # The patch-only policy starts after the 1.0.0 -> 1.1.0 transition.
        for i in range(versions.index("1.1.0")):
            previous = versions[i + 1]
            prefix, patch_number = previous.rsplit(".", 1)
            expected = f"{prefix}.{int(patch_number) + 1}"
            self.assertEqual(versions[i], expected, f"{previous} 的下一版本应为 {expected}")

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
