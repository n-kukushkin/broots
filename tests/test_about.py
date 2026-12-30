"""Is it connected, and the package for Claude Cowork."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from broots import __version__, about, start

ROOT = Path(__file__).resolve().parent.parent


class AboutTest(unittest.TestCase):
    def test_says_the_version_and_asks_nobody(self):
        out = io.StringIO()
        with mock.patch.object(about.urllib.request, "urlopen", side_effect=AssertionError("no network without --online")), contextlib.redirect_stdout(out):
            self.assertEqual(0, about.main([]))
        self.assertIn(f"broots {__version__} is connected", out.getvalue())

    def test_no_network_is_told_and_is_not_a_failure(self):
        with mock.patch.object(about.urllib.request, "urlopen", side_effect=OSError("blocked")):
            data = about.look(online=True)
        self.assertEqual("", data["newest"])
        self.assertIn("blocked", data["works"]["guides from GitHub, new versions"])

    def test_the_copy_in_a_family_folder_knows_where_it_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = start.write_new(Path(tmp) / "family", start.family_files())
            done = subprocess.run([sys.executable, "run.py", "about", "--json"], cwd=folder, capture_output=True, text=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            data = json.loads(done.stdout)
        self.assertEqual((__version__, "the copy inside this family folder"), (data["family_version"], data["installed_as"]))

    def test_only_a_newer_version_is_an_update(self):
        def told(newest):
            with mock.patch.object(about, "newest", return_value=(newest, "", "")):
                return about.shown(about.look(online=True))
        self.assertIn("nothing to update", told(__version__))
        self.assertIn("nothing to update", told("0.0.9"))
        self.assertIn("update by", told("99.10.0"))
        self.assertGreater(about.number("0.10.0"), about.number("0.9.1"))

    def test_a_withdrawn_version_says_stop_and_the_page_is_never_run(self):
        self.assertEqual("It lost files.", about.withdrawn('WITHDRAWN = {"1.0.0": "It lost files."}\n', "1.0.0"))
        self.assertEqual("", about.withdrawn('WITHDRAWN = {"1.0.0": "It lost files."}\n', "1.0.1"))
        self.assertEqual("It lost files.", about.withdrawn('WITHDRAWN = {  # sad\n    "1.0.0": "It lost files.",\n}  # more\n', "1.0.0"))
        self.assertEqual("It lost files.", about.withdrawn('WITHDRAWN: dict = {"1.0.0": "It lost files."}\n', "1.0.0"))
        for bad in ('WITHDRAWN = {"1.0.0"}\n', 'WITHDRAWN = {"1.0.0": __import__("os").getcwd()}\n', "", "WITHDRAWN = ("):
            with self.subTest(bad), self.assertRaises((ValueError, SyntaxError, AttributeError)):
                about.withdrawn(bad, "1.0.0")
        self.assertEqual("", about.withdrawn((ROOT / "broots" / "__init__.py").read_text(encoding="utf-8"), __version__))
        with mock.patch.object(about, "newest", return_value=("9.0.0", "", "It lost files.")):
            self.assertTrue(about.shown(about.look(online=True)).startswith(f"STOP: broots {__version__} was withdrawn"))

    def test_notes_that_do_not_exist_are_not_promised(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = start.write_new(Path(tmp) / "family", start.family_files())
            for begun in (False, True):
                if begun:
                    (Path(folder) / "family.md").write_text("# Family", encoding="utf-8")
                with contextlib.chdir(folder) if hasattr(contextlib, "chdir") else mock.patch.object(about.Path, "cwd", return_value=Path(folder)):
                    self.assertEqual(not begun, "not begun yet" in about.shown(about.look()))

    def test_the_package_works_on_its_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(ROOT / "ci/pack.py"), str(Path(tmp) / "broots.zip")], check=True, capture_output=True)
            with zipfile.ZipFile(Path(tmp) / "broots.zip") as package:
                package.extractall(Path(tmp) / "plugin")
            plugin = Path(tmp) / "plugin"
            self.assertEqual(__version__, json.loads((plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"])
            self.assertEqual([plugin / "skills/broots-family-history/SKILL.md"], list(plugin.rglob("SKILL.md")))
            self.assertFalse((plugin / "bin").exists())  # Claude Cowork refuses a plugin with a folder bin at the top
            done = subprocess.run([sys.executable, str(plugin / "skills/broots-family-history/run.py"), "start", str(Path(tmp).resolve() / "family")], capture_output=True, text=True)
            self.assertEqual(0, done.returncode, done.stderr)


if __name__ == "__main__":
    unittest.main()
