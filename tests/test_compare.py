import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "ci" / "compare.py"


@unittest.skipUnless(SCRIPT.is_file(), "ci/outside.sh substitutes the maintainer's own ci folder")
class CompareTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        (self.repo / "ci").mkdir()
        shutil.copyfile(SCRIPT, self.repo / "ci" / SCRIPT.name)
        (self.repo / "examples").mkdir()
        (self.repo / "examples" / "README.md").write_text("Examples", encoding="utf-8")
        self.git("init", "-q")
        self.program = self.repo / "run.py"
        (self.repo / "sibling.py").write_text("value = 'same'", encoding="utf-8")
        self.revision("from sibling import value; print(value)")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgSign=false", *args], cwd=self.repo, check=True)

    def revision(self, code):
        self.program.write_text("import sys\n" + code + "\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "Example")

    def compare(self, *args):
        return subprocess.run([sys.executable, "ci/compare.py", *args], cwd=self.repo, capture_output=True, text=True)

    def test_equal_revisions_ignore_uncommitted_work(self):
        self.program.write_text("raise SystemExit(9)", encoding="utf-8")
        result = self.compare("HEAD")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(7, result.stdout.count("  same"))
        self.assertEqual("raise SystemExit(9)", self.program.read_text(encoding="utf-8"))

    def test_changed_answer_and_a_command_specific_exception(self):
        self.revision("print('new' if sys.argv[1] == 'brief' else 'same')")
        result = self.compare("HEAD~1", "HEAD", "--expect", "kin")
        self.assertEqual(1, result.returncode, result.stderr)
        self.assertIn("-same\n+new", result.stdout)
        allowed = self.compare("HEAD~1", "--expect", "brief")
        self.assertEqual(0, allowed.returncode, allowed.stderr)
        self.assertIn("expected", allowed.stdout)

    def test_expected_changes_do_not_excuse_failed_commands(self):
        self.revision("sys.exit(7)")
        result = self.compare("HEAD", "--expect", "brief")
        self.assertEqual(2, result.returncode)
        self.assertIn("exited 7", result.stderr)
