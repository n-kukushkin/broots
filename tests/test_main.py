"""The command list a newcomer sees."""
import subprocess
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
