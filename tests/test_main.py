"""The command list a newcomer sees."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

from broots.__main__ import COMMANDS


def run(*args):
    return subprocess.run([sys.executable, "-m", "broots", *args], capture_output=True, text=True)


class Help(unittest.TestCase):
    def test_help_names_every_command(self):
        result = run("--help")
        self.assertEqual(result.returncode, 0)
        for name in COMMANDS:
            self.assertRegex(result.stdout, rf"(?m)^  {name} ")

    def test_unknown_command_is_an_error(self):
        result = run("strat")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown command: strat", result.stderr)



class PackageTest(unittest.TestCase):
    def test_every_file_of_the_package_is_installed(self):
        root = Path(__file__).resolve().parent.parent
        listed = re.findall(r'"([^"]+)"', re.search(r"^broots = \[(.*)\]$", (root / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1])
        package = root / "broots"
        covered = {path for pattern in listed for path in package.glob(pattern)}
        there = {path for path in package.rglob("*") if path.is_file() and path.suffix not in (".py", ".pyc") and path.name != ".DS_Store"}
        self.assertEqual(there - covered, set())


if __name__ == "__main__":
    unittest.main()
