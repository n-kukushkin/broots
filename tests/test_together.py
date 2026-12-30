"""One family in family.md and in a tree at once, and several equal answers to one question."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from broots import brief, consistency, family, kin, nextstep, together, tree
from broots.research import open_case
from test_tree import OAK

RECORD = """# Family record

## People
### P-1 Ada Oak
- living: no
- born: 1901 [S-1]
- parent: P-2 [S-1]
### P-2 {}
- living: {}
## Sources
### S-1 A letter
- kind: document
"""


class TogetherTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)

    def quiet(self, program, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = program(list(map(str, args)))
        return code, out.getvalue()

    def both(self, name="Ben Oak", living="no"):
        (self.folder / "family.md").write_text(RECORD.format(name, living), encoding="utf-8")
        (self.folder / "one.ged").write_text(OAK, encoding="utf-8")
        self.quiet(tree.main, "--tree", self.folder / "tree", "import", self.folder / "one.ged")

    def check(self):
        return self.quiet(family.main, self.folder / "family.md")

    def test_each_command_reads_the_tree_once_and_still_reports_the_disagreement(self):
        self.both("Zoe Reed")
        for program in (brief.main, kin.main, nextstep.main):
            with self.subTest(program=program.__module__), mock.patch.object(tree.Tree, "load", wraps=tree.Tree.load) as load:
                code, text = self.quiet(program, "--case", self.folder)
                self.assertEqual(0, code, text)
                self.assertIn("MUST BE SETTLED" if program is brief.main else "different things", text)
                self.assertEqual(1, load.call_count)

    def test_selection_respects_an_explicit_file_and_does_not_hide_a_broken_tree(self):
        self.both("Zoe Reed")
        record = self.folder / "family.md"
        self.assertEqual("Ben Oak", together.selected(self.folder)[0].people["P-2"].name)
        self.assertEqual("Zoe Reed", together.selected(record)[0].people["P-2"].name)
        (self.folder / "tree" / "links.csv").unlink()
        with self.assertRaisesRegex(ValueError, "links.csv"):
            together.selected(self.folder)
        case, seen = together.selected(record)
        self.assertEqual("Zoe Reed", case.people["P-2"].name)
        self.assertIn("the tree", seen.invalid)

    def test_standalone_brief_keeps_the_original_scope(self):
        self.both("Zoe Reed")
        for name in ("family.md", "notes.md"):
            record = self.folder / name
            record.write_text(RECORD.format("Zoe Reed", "no"), encoding="utf-8")
            data = brief.brief(record)
            self.assertEqual(together.revision(record), data["revision"])
            self.assertEqual([], data["compared"])

    def test_two_places_that_agree(self):
        self.both()
        hard, soft = together.look(self.folder)
        self.assertEqual(([], 1), (hard, len(soft)))  # proven here, copied there
        self.assertIn("is proven in family.md, not in the tree", self.check()[1])

    def test_a_parent_missing_in_either_place(self):
        self.both()
        path = self.folder / "family.md"
        path.write_text(path.read_text(encoding="utf-8").replace("- parent: P-2 [S-1]\n", ""), encoding="utf-8")
        self.assertEqual(["P-2 Ben Oak is a parent of P-1 Ada Oak in the tree, not in family.md"], together.look(self.folder)[1])

    def test_one_number_for_two_people(self):
        self.both("Zoe Reed")
        code, said = self.check()
        self.assertEqual((1, True), (code, "one number for two people" in said))
        self.assertIn("say different things", self.quiet(kin.main, "P-1", "--case", self.folder)[1])

    def test_living_here_and_dead_there(self):
        self.both(living="yes")
        self.assertIn("is living in family.md and dead in the tree", self.check()[1])

    def test_a_link_rejected_in_the_tree_still_stands_in_the_record(self):
        self.both()
        self.quiet(tree.main, "--tree", self.folder / "tree", "set", "P-2 P-1", "--status", "contradicted", "--why", "another man")
        code, said = self.check()
        self.assertEqual((1, True), (code, "was rejected in the tree and still stands in family.md" in said))

    def test_one_or_the_other_and_nobody_knows_which(self):
        path = self.folder / "family.md"
        path.write_text(RECORD.format("Ben Oak", "no").replace("- parent: P-2 [S-1]", "- parent: P-2 [S-1]\n- parent: P-3 Cora Reed or P-4 or P-5 [S-1]\n- because: the aunts never agreed")
                        .replace("## Sources", "### P-3 Cora Reed\n- living: no\n### P-4 Dora Moss\n- living: no\n### P-5 Eve Lane\n- living: no\n## Sources"), encoding="utf-8")
        self.assertEqual([], family.Record(path).errors)
        case = open_case(path)
        links = [case.parents["P-1"][person] for person in ("P-3", "P-4", "P-5")]
        self.assertEqual([("hypothesis", ["the aunts never agreed"])] * 3, [(link["status"], link["why"]) for link in links])
        self.assertEqual(["P-4", "P-5"], links[0]["alternatives"])
        self.assertIn("? P-4 Dora Moss (or P-3 Cora Reed, P-5 Eve Lane)", kin.shown(kin.Kin(case, "P-1").as_data()))
        self.assertEqual([], consistency.Check(case).run().found)

    def test_three_guesses_are_not_a_contradiction_three_statements_are(self):
        for word, code in ((" possibly", ["possible-parents"]), ("", ["many-parents"])):
            path = self.folder / "family.md"
            path.write_text(RECORD.format("Ben Oak", "no").replace("- parent: P-2 [S-1]", "".join(f"- parent: P-{n}{word} [S-1]\n" for n in (2, 3, 4)).rstrip())
                            .replace("## Sources", "### P-3 Cora Reed\n- living: no\n### P-4 Dora Moss\n- living: no\n## Sources"), encoding="utf-8")
            self.assertEqual(code, [one.code for one in consistency.Check(open_case(path)).run().found])


if __name__ == "__main__":
    unittest.main()
