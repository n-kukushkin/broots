import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from broots import __version__

ROOT = Path(__file__).resolve().parent.parent


def head(path):
    """Name and description, as an agent reads them before it opens the skill."""
    text = path.read_text(encoding="utf-8")
    return dict(re.findall(r"^(\w+): (.+)$", text.split("---\n")[1], re.M))


class SkillTest(unittest.TestCase):
    def test_there_is_one_skill(self):
        self.assertEqual(sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("SKILL.md") if "build" not in p.parts),
                         [".codex-plugin/skills/broots-family-history/SKILL.md", "SKILL.md"])
        for path in ROOT.rglob("SKILL.md"):
            self.assertEqual(head(path)["name"], "broots-family-history")
            self.assertLessEqual(len(head(path)["description"]), 1024)  # the limit of the Agent Skills standard

    def test_signpost_of_the_codex_plugin(self):
        plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["version"], __version__)
        sign = ROOT / plugin["skills"] / "broots-family-history" / "SKILL.md"
        target = re.search(r"`([./]+SKILL\.md)`", sign.read_text(encoding="utf-8"))[1]
        self.assertEqual((sign.parent / target).resolve(), ROOT / "SKILL.md")

    def test_both_marketplaces_list_this_repository(self):
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))["plugins"]
        self.assertEqual([(p["name"], p["source"]) for p in claude], [("broots", "./")])
        self.assertEqual([(p["name"], p["source"]["path"]) for p in codex], [("broots", "./")])

    def test_files_named_in_the_skill_exist(self):
        for name in re.findall(r"SKILL/([\w/.]+\.\w+)", (ROOT / "SKILL.md").read_text(encoding="utf-8")):
            self.assertTrue((ROOT / name).is_file(), name)

    def test_installed_copy_makes_two_families_and_updates_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            skill = home / ".claude" / "skills" / "broots-family-history"
            shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            before = sorted(p for p in skill.rglob("*"))
            env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}

            def broots(*words):
                return subprocess.run([sys.executable, str(skill / "run.py"), *words], cwd=home, env=env, capture_output=True, text=True)

            for name in ("gavrilov", "rossi"):
                folder = home / "family-history" / name
                folder.mkdir(parents=True)
                (folder / "family.md").write_text(f"record of {name}", encoding="utf-8")  # begun without Python
                self.assertEqual(broots("start", str(folder)).returncode, 0)
                self.assertEqual(broots("update", str(folder)).returncode, 0)
                self.assertEqual((folder / "family.md").read_text(encoding="utf-8"), f"record of {name}")
            self.assertEqual(broots("start", str(skill / "family")).returncode, 2)
            self.assertEqual(sorted(p for p in skill.rglob("*")), before)


if __name__ == "__main__":
    unittest.main()
