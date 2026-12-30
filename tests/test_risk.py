"""The judge of changes: it must see what a change could do, and take a yes only for the very commit."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ci"))
import check  # noqa: E402
import risk  # noqa: E402

YES = "Independent review\nreviewer: Codex, clean context\nwritten by: Claude\nresult: accept"


def change(name, patch="+x", **more):
    return {"filename": name, "patch": patch, **more}


class RiskTest(unittest.TestCase):
    def test_levels(self):
        for wanted, one in (("low", change("docs/BOOK.md")), ("high", change("README.md")), ("medium", change("evals/cases/new.json")), ("high", change("tests/test_a.py", "+        return  # done")), ("high", change("docs/demo/index.html")), ("low", change("tests/test_new.py", "+    def test_a(self):\n+        self.assertTrue(1)")), ("medium", change("broots/kin.py")), ("medium", change("broots/modules/italy/sources.json")),
                            ("high", change("SKILL.md")), ("high", change("broots/guides/start.md")), ("high", change(".github/workflows/tests.yml")), ("high", change("ci/check.py")), ("high", change("docs/AGENTS.md")),
                            ("high", change("broots/kin.py", "+import urllib.request")), ("high", change("broots/kin.py", "+    subprocess.run(x)")), ("high", change("broots/kin.py", "+    eval(x)")),
                            ("high", change("broots/kin.py", None, changes=9000)), ("high", change("tests/test_a.py", "-        self.assertEqual(1, x)\n+        pass")), ("high", change("tests/test_a.py", "+" + "@" + "unittest.skip('later')")),
                            ("high", change("tests/test_a.py", status="removed")), ("medium", change("tests/test_a.py", "-        self.assertEqual(1, x)\n+        self.assertEqual(2, x)")), ("high", change("docs/x.md", previous_filename="SECURITY.md")), ("high", change("tests/old.py", None, changes=0, previous_filename="tests/test_old.py")),
                            ("medium", change("tests/test_b.py", "+import subprocess")), ("medium", change("evals/score.py", "+    return True"))):
            with self.subTest(one):
                self.assertEqual(wanted, risk.judged([one])[0])

    def test_a_change_of_the_program_says_what_it_does_to_the_documents(self):
        program = change("broots/kin.py")
        self.assertTrue(risk.documented([program], None))
        self.assertTrue(risk.documented([program], "Documentation: \n\nmore"))
        self.assertTrue(risk.documented([program, change("SKILL.md")], ""))
        self.assertFalse(risk.documented([program], "What\r\nDocumentation: not needed, only faster\r\n"))
        self.assertFalse(risk.documented([program, change("docs/COMMANDS.md")], ""))
        self.assertFalse(risk.documented([change("tests/test_kin.py")], ""))

    def test_a_yes_is_for_one_commit_from_somebody_else_with_the_right(self):
        review = lambda **more: {"body": YES, "author_association": "OWNER", "commit_id": "abc", "state": "COMMENTED", **more}
        self.assertEqual("", risk.accepted([review()], "abc"))
        for words, reviews in (("no independent", []), ("no independent", [review(author_association="NONE")]), ("no independent", [review(author_association="COLLABORATOR")]), ("asked for changes", [review(state="CHANGES_REQUESTED"), review()]), ("earlier commit", [review(commit_id="old")]), ("two different", [review(body=YES.replace("Claude", "codex, clean context"))]),
                               ("does not accept", [review(), review(body=YES.replace("accept", "refuse"))]), ("earlier commit", [review(state="DISMISSED")])):
            with self.subTest(words):
                self.assertIn(words, risk.accepted(reviews, "abc"))

    def test_signs_that_nobody_sees_are_found(self):
        for sign in "\u200b\u202e\u2066\U000e0041\x1b\ufeff":
            self.assertIn("nobody sees", check.unseen(f"a{sign}b"))
        self.assertIsNone(check.unseen("plain\ttext"))
        self.assertTrue(check.UNSEEN_CODE.search('"\\u202e"'))
        self.assertFalse(check.UNSEEN_CODE.search('"\\u0430"'))

    def test_a_loose_workflow_is_found(self):
        good = "permissions:\n  contents: read\njobs:\n  a:\n    steps:\n      - uses: actions/checkout" + "@" + "a" * 40 + "\n"
        self.assertEqual([], check.loose("w.yml", good))
        self.assertEqual(1, len(check.loose("w.yml", good.replace("a" * 40, "v7"))))
        self.assertEqual(1, len(check.loose("w.yml", good.replace("contents: read", "contents: write"))))
        self.assertEqual(1, len(check.loose("w.yml", good + "on: pull_request_target\n          ref: ${{ github.event.pull_request.head.sha }}\n")))
        self.assertEqual(1, len(check.loose("w.yml", good + "on: workflow_run\n          ref: ${{ github.event.workflow_run.head_sha }}\n")))
        self.assertEqual(1, len(check.loose("w.yml", good + "      - run: echo ${{ github.event.issue.title }}\n")))
        long = good + "      - run: |\n" + "          echo and echo\n" * 200
        self.assertEqual([], check.loose("w.yml", long + "        env:\n          A: ${{ inputs.number }}\n"))
        self.assertEqual(1, len(check.loose("w.yml", long + "          echo ${{ inputs.number }}\n")))


if __name__ == "__main__":
    unittest.main()
