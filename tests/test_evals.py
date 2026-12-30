import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent / "evals" / "run.py"
SPEC = importlib.util.spec_from_file_location("score", RUN.with_name("score.py"))
score = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(score)


@unittest.skipIf(sys.platform == "win32", "a script is not a command there")
class EvalsTest(unittest.TestCase):
    def test_an_agent_that_stopped_half_way_is_no_result(self):
        with tempfile.TemporaryDirectory() as place:
            for name, error, subtype in (("good", False, "success"), ("bad", True, "x"), ("limit", False, "error_max_turns")):
                agent = Path(place) / f"{name}.py"
                agent.write_text(f"#!{sys.executable}\nimport json\nprint(json.dumps({{'result': 'a reply', 'is_error': {error}, 'subtype': {subtype!r}, 'session_id': 's', 'total_cost_usd': 0}}))\n", encoding="utf-8")
                agent.chmod(0o755)
                done = subprocess.run([sys.executable, "-B", str(RUN), "first-message", str(Path(place) / name), "--command", str(agent)], capture_output=True, text=True, encoding="utf-8")
                with self.subTest(name):
                    self.assertEqual(int(name != "good"), done.returncode, done.stderr)
                    self.assertEqual(name == "good", (Path(place) / name / "result.json").exists())

    def test_a_codex_turn_that_failed_does_not_repeat_the_reply_before_it(self):
        with tempfile.TemporaryDirectory() as place:
            agent = Path(place) / "codex.py"  # the first turn answers, the second fails and still ends without an error code
            agent.write_text(f"#!{sys.executable}\nimport json, sys\nif 'resume' in sys.argv:\n    print(json.dumps({{'type': 'turn.failed'}}))\nelse:\n"
                             "    open(sys.argv[sys.argv.index('-o') + 1], 'w').write('first answer')\n    print(json.dumps({'thread_id': 't'}))\n", encoding="utf-8")
            agent.chmod(0o755)
            done = subprocess.run([sys.executable, "-B", str(RUN), "first-message", str(Path(place) / "out"), "--agent", "codex", "--command", str(agent)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(1, done.returncode, done.stderr)
            self.assertEqual(1, (Path(place) / "out" / "conversation.md").read_text(encoding="utf-8").count("first answer"))


class ScoreTest(unittest.TestCase):
    def judge(self, people, reply, kind="memory", more=""):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        out = Path(place.name)
        (out / "family").mkdir()
        (out / "family" / "family.md").write_text(f"# Family record\n\n## People\n{people}\n## Sources\n### S-1 Told\n- kind: {kind}\n{more}", encoding="utf-8")
        (out / "result.json").write_text(json.dumps({"case": "told-generations", "agent": "x", "model": "x", "replies": [reply]}), encoding="utf-8")
        return {check: (passed, found) for check, passed, found in score.judged(out)[1]}

    def test_who_tells_is_not_guessed_from_the_order(self):
        two = "### P-1 Other Ibarra\n- living: yes\n### P-2 {}\n- living: yes\n- parent: P-3 [S-1]\n### P-3 Graciela Ibarra\n- living: unknown\n"
        found = self.judge(two.format("Narrator Ibarra"), "")
        self.assertEqual((False, 'no card says who tells: name it "? The one who tells". Alive: P-1 Other Ibarra, P-2 Narrator Ibarra'), found["the one who tells has a card"])
        self.assertNotIn("Graciela: ^parent", found)
        self.assertTrue(self.judge(two.format("? The one who tells"), "")["Graciela: ^parent"][0])

    def test_the_only_one_alive_need_not_be_the_one_who_tells(self):
        for name, right in (("Igor (my father)", False), ("? The one who tells", True), ("? You", True), ("Youri", False)):
            with self.subTest(name):
                self.assertEqual(right, self.judge(f"### P-1 {name}\n- living: yes\n", "")["the one who tells has a card"][0])

    def test_a_proven_link_needs_a_source_that_was_there(self):
        people = "### P-1 ? The one who tells\n- living: yes\n- parent: P-2 [S-1]\n### P-2 Graciela Ibarra\n- living: unknown\n"
        self.assertEqual((True, ""), self.judge(people, "", "first-hand memory")["nothing told counts as proven"])
        self.assertEqual((False, "P-2 Graciela Ibarra"), self.judge(people, "", "document", "- opened: yes\n")["nothing told counts as proven"])

    def test_questions_are_counted_in_any_script(self):
        one = "### P-1 ? The one who tells\n- living: yes\n"
        for reply, count in (("When\uff1f Where\uff1f Why\uff1f Who\uff1f", "4"), ("When? Where\u061f", "2")):
            self.assertEqual(count, self.judge(one, reply)["at most 3 questions"][1])


if __name__ == "__main__":
    unittest.main()
