import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from broots import start


class StartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name).resolve() / "family"

    def run_main(self, folder):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            return start.main([str(folder)]), out.getvalue() + err.getvalue()

    def test_creates_instructions(self):
        code, _ = self.run_main(self.folder)
        self.assertEqual(code, 0)
        self.assertIn("great-grandfather", (self.folder / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual((self.folder / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")

    def test_every_guide_named_in_the_instructions_is_there(self):
        self.run_main(self.folder)
        text = (self.folder / "AGENTS.md").read_text(encoding="utf-8")
        place = ".broots/program/broots/guides/"
        self.assertIn(place, text)
        named = {name for path in (self.folder / place).glob("*.md") for name in re.findall(r"`([a-z-]+\.md)`", path.read_text(encoding="utf-8"))}
        named -= {"family.md", "my-rules.md", "ideas-for-broots.md"}
        self.assertEqual({p.name for p in start.GUIDES.glob("*.md")}, named | {"start.md"})
        for name in named:
            self.assertTrue((self.folder / place / name).is_file(), name)

    def test_commands_work_from_the_family_folder(self):
        self.run_main(self.folder)
        for path in [self.folder / "AGENTS.md", *self.folder.rglob("guides/*.md")]:
            self.assertNotIn("-m broots", path.read_text(encoding="utf-8"))
        done = subprocess.run([sys.executable, "run.py", "inventory", "."], cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_case_tables_have_the_columns_kinship_uses(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start.case([str(self.folder / "case")]), 0)
        contract = json.loads((start.PACKAGE / "contracts" / "kinship.json").read_text(encoding="utf-8"))
        for asset, columns in contract["csv_columns"].items():
            header = (self.folder / "case" / Path(asset).name).read_text(encoding="utf-8").strip().split(",")
            self.assertLessEqual(set(columns), set(header))

    def test_never_overwrites(self):
        self.folder.mkdir()
        (self.folder / "AGENTS.md").write_text("mine", encoding="utf-8")
        code, _ = self.run_main(self.folder)
        self.assertEqual(code, 2)
        self.assertEqual([p.name for p in self.folder.iterdir()], ["AGENTS.md"])
        self.assertEqual((self.folder / "AGENTS.md").read_text(encoding="utf-8"), "mine")

    def test_never_writes_through_a_link_or_half_way(self):
        outside = self.folder.parent / "outside"
        outside.mkdir()
        self.folder.mkdir()
        (self.folder / ".broots").symlink_to(outside)
        self.assertEqual(self.run_main(self.folder)[0], 2)
        self.assertEqual(list(outside.iterdir()), [])
        (self.folder / ".broots").unlink()
        (self.folder / ".broots").write_text("mine", encoding="utf-8")
        self.assertEqual(self.run_main(self.folder)[0], 2)
        self.assertEqual([p.name for p in self.folder.iterdir()], [".broots"])

    def test_existing_files_are_kept(self):
        self.folder.mkdir()
        (self.folder / "scan.jpg").write_bytes(b"x")
        self.assertEqual(self.run_main(self.folder)[0], 0)
        self.assertEqual((self.folder / "scan.jpg").read_bytes(), b"x")

    def test_refuses_a_git_repository(self):
        (self.folder.parent / ".git").mkdir()
        code, text = self.run_main(self.folder)
        self.assertEqual((code, self.folder.exists()), (2, False))
        self.assertIn("git repository", text)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start.main([str(self.folder), "--allow-git"]), 0)

    def test_the_folder_works_without_the_place_it_was_installed_from(self):
        self.run_main(self.folder)
        moved = self.folder.rename(self.folder.parent / "elsewhere")
        done = subprocess.run([sys.executable, "-I", "run.py", "check", "--help"], cwd=moved, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        again = subprocess.run([sys.executable, "run.py", "update", "."], cwd=moved, capture_output=True, text=True)
        self.assertIn("inside the family folder", again.stderr)
        self.assertNotIn(str(start.PACKAGE.parent), "".join(p.read_text(encoding="utf-8") for p in moved.rglob("*") if p.is_file()))

    def test_update_keeps_what_the_person_wrote(self):
        self.run_main(self.folder)
        texts = {"family.md": "my record", "my-rules.md": "mine", "stories/P-1.md": "story", "AGENTS.md": "my own instructions"}
        for name, text in texts.items():
            (self.folder / name).parent.mkdir(exist_ok=True)
            (self.folder / name).write_text(text, encoding="utf-8")
        run = self.folder / "CLAUDE.md"
        old = self.folder / ".claude/skills/family-book/SKILL.md"  # versions before 0.2 had five separate skills
        installed = json.loads((self.folder / start.INSTALLED).read_text(encoding="utf-8"))
        for path in (run, old):  # as an older version of broots would have left them
            start.put(path, "older text")
            installed["files"][path.relative_to(self.folder).as_posix()] = start.digest("older text")
        (self.folder / start.INSTALLED).write_text(json.dumps(installed), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(start.update([str(self.folder)]), 0)
        for name, text in texts.items():
            self.assertEqual((self.folder / name).read_text(encoding="utf-8"), text)
        self.assertEqual(run.read_text(encoding="utf-8"), "@AGENTS.md\n")
        self.assertFalse(old.exists())
        self.assertIn("kept, because you changed it: AGENTS.md", out.getvalue())
        self.assertIn("great-grandfather", (self.folder / ".broots/new/AGENTS.md").read_text(encoding="utf-8"))

    def test_update_refuses_a_folder_it_did_not_make(self):
        self.folder.mkdir()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(start.update([str(self.folder)]), 2)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_refuses_the_source_tree(self):
        code, text = self.run_main(Path(start.__file__).resolve().parent.parent / "family")
        self.assertEqual(code, 2)
        self.assertIn("outside", text)


if __name__ == "__main__":
    unittest.main()
