import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent / "evals" / "run.py"


@unittest.skipIf(sys.platform == "win32", "a script is not a command there")
class EvalsTest(unittest.TestCase):
    def test_an_agent_that_stopped_half_way_is_no_result(self):
        with tempfile.TemporaryDirectory() as place:
            for name, error in (("good", False), ("bad", True)):
                agent = Path(place) / f"{name}.py"
                agent.write_text(f"#!{sys.executable}\nimport json\nprint(json.dumps({{'result': 'a reply', 'is_error': {error}, 'subtype': 'x', 'session_id': 's', 'total_cost_usd': 0}}))\n", encoding="utf-8")
                agent.chmod(0o755)
                done = subprocess.run([sys.executable, "-B", str(RUN), "first-message", str(Path(place) / name), "--command", str(agent)], capture_output=True, text=True, encoding="utf-8")
                with self.subTest(name):
                    self.assertEqual(int(error), done.returncode, done.stderr)
                    self.assertEqual(not error, (Path(place) / name / "result.json").exists())


if __name__ == "__main__":
    unittest.main()
