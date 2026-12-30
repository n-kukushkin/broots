"""The installed form: one description, one version, one skill in a folder of its own name."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = "broots-family-history"


class PackTest(unittest.TestCase):
    def test_every_catalogue_gets_the_same_skill(self):
        with tempfile.TemporaryDirectory() as place:
            out = Path(place) / "plugin"
            subprocess.run([sys.executable, "-B", str(ROOT / "ci" / "pack.py"), str(out)], check=True, capture_output=True)
            text = (out / "skills" / SKILL / "SKILL.md").read_text(encoding="utf-8")
            self.assertEqual((ROOT / "SKILL.md").read_text(encoding="utf-8"), text)
            head = dict(line.split(": ", 1) for line in text.split("---")[1].strip().splitlines())
            self.assertEqual(SKILL, head["name"])  # the open standard: the name is the name of the folder
            self.assertLessEqual(len(head["description"]), 1024)
            manifests = [json.loads((out / name).read_text(encoding="utf-8")) for name in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".cursor-plugin/plugin.json", "gemini-extension.json")]
            version = re.search(r'__version__ = "(.+)"', (ROOT / "broots" / "__init__.py").read_text(encoding="utf-8"))[1]
            self.assertEqual({(version, "broots")}, {(one["version"], one["name"]) for one in manifests})
            self.assertEqual(1, len({one["description"] for one in manifests}))
            self.assertFalse([path for path in out.rglob("*") if path.is_file() and path.stat().st_size > 256 * 1024])  # larger ones wait for a reviewer
            said = subprocess.run([sys.executable, "-B", str(out / "skills" / SKILL / "run.py"), "about"], cwd=place, capture_output=True, text=True, encoding="utf-8")
            self.assertIn(f"broots {version}", said.stdout)


if __name__ == "__main__":
    unittest.main()
