"""Agent Plugins 1.0.0 packaging checks; no network or third-party validator."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import build


class AgentPluginsLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name) / "product"
        shutil.copytree(REPO, cls.root,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", "dist"))
        cls.command = [sys.executable, "-I", str(cls.root / "tools" / "build.py")]
        result = subprocess.run(cls.command, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        cls.src = build.load_sources(str(cls.root))
        cls.manifest = json.loads((cls.root / "plugin.json").read_text(encoding="utf-8"))

    def test_apm_root_manifest_exists_after_build(self):
        self.assertTrue((self.root / "plugin.json").is_file())

    def test_apm_manifest_has_only_allowed_top_level_fields(self):
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(self.manifest), allowed)
        expected = ["$schema", "name", "version", "description", "license", "keywords"]
        if build.repo_is_real(self.src):
            expected.append("repository")
        self.assertEqual(list(self.manifest), expected)
        self.assertEqual(self.manifest["description"], self.src["description"])
        self.assertEqual(self.manifest["license"], self.src["license"])
        self.assertEqual(self.manifest["keywords"], self.src["product"]["keywords"])

    def test_apm_schema_identifier_is_exact(self):
        self.assertEqual(self.manifest["$schema"],
                         "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")

    def test_apm_name_matches_skill_directory_and_name_rules(self):
        name = self.manifest["name"]
        self.assertEqual(name, self.src["product"]["name"])
        self.assertEqual([p.name for p in (self.root / "skills").iterdir()], [name])
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)

    def test_apm_version_matches_existing_source_and_changelog(self):
        # product.json has no version today: the existing source is SKILL metadata.
        version = self.manifest["version"]
        self.assertEqual(version, self.src["version"])
        if "version" in self.src["product"]:
            self.assertEqual(version, self.src["product"]["version"])
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, r"(?m)^## \[" + re.escape(version) + r"\]")

    def test_apm_auto_discovered_skill_is_present(self):
        self.assertTrue((self.root / "skills" / self.manifest["name"] / "SKILL.md").is_file())
        self.assertNotIn("skills", self.manifest)

    def test_apm_no_mcp_manifest_is_shipped(self):
        self.assertFalse(list(self.root.rglob("mcp.json")))

    def test_apm_two_builds_are_byte_identical(self):
        expected = build.generated(self.src)
        before = {rel: (self.root / rel).read_bytes() for rel in expected}
        result = subprocess.run(self.command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(before, {rel: (self.root / rel).read_bytes() for rel in expected})

    def test_apm_check_detects_modified_root_manifest(self):
        path = self.root / "plugin.json"
        original = path.read_bytes()
        try:
            clean = subprocess.run(self.command + ["--check"], capture_output=True, text=True)
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            path.write_bytes(original + b"\n")
            stale = subprocess.run(self.command + ["--check"], capture_output=True, text=True)
            self.assertEqual(stale.returncode, 1, stale.stdout + stale.stderr)
            self.assertIn("plugin.json", stale.stderr)
            self.assertEqual(path.read_bytes(), original + b"\n")
        finally:
            path.write_bytes(original)

    def test_apm_readme_sections_are_inside_generated_markers(self):
        for filename in ("README.md", "README.ar.md"):
            text = (self.root / filename).read_text(encoding="utf-8")
            block = text.split(build.INSTALL_START, 1)[1].split(build.INSTALL_END, 1)[0]
            self.assertEqual(block.count("### Agent Plugins 1.0 layout"), 1)
            self.assertIn("plugin.json", block)


if __name__ == "__main__":
    unittest.main()
