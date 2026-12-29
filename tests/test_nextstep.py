"""What to do next: from the known to the unknown, and nothing above a link that is not proven."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from broots import nextstep
from broots.research import open_case

SOURCES = """
## Sources
### S-1 Told
- kind: memory
- says: words
### S-2 Birth entry
- kind: document
### S-3 Another entry
- kind: document
"""
TELLER = "### P-1 ? The one who tells\n- living: yes\n- parent: P-2 [S-1]\n"
OLD = "### P-2 Odd Vik\n- living: no\n- born: 1890, Trentino [S-2]\n"


def steps(people, searches="", person="P-1"):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "family.md"
        path.write_text("# Family record\n## People\n" + people + SOURCES + "## Searches\n" + searches, encoding="utf-8")
        return nextstep.Next(open_case(path), person)


def rules(found):
    return [one.rule for one in found.steps]


class NextTest(unittest.TestCase):
    def test_the_living_are_asked_and_the_dead_are_looked_up(self):
        found = steps(TELLER + OLD)
        self.assertEqual(["home", "parents"], rules(found))
        self.assertIn("Trentino", found.steps[1].what)
        self.assertTrue(any("Diocesan Archive of Trento" in line for line in found.steps[1].where))

    def test_nothing_is_proposed_above_an_open_link(self):
        above = "### P-3 Per Vik\n- living: no\n- born: 1860, Trentino [S-2]\n### P-4 Aud Vik\n- living: no\n"
        weak = steps(TELLER + OLD + "- parent: P-3 [S-1]\n" + above.replace("### P-4", "- parent: P-4 [S-2]\n### P-4"))
        self.assertEqual(["home", "image"], rules(weak))
        self.assertEqual(["P-3", "P-4"], weak.waiting)
        self.assertIn("Not yet", nextstep.shown(weak))
        proven = steps(TELLER + OLD + "- parent: P-3 [S-2]\n" + above.replace("### P-4", "- parent: P-4 [S-2]\n### P-4"))
        self.assertEqual([], proven.waiting)
        self.assertIn("P-4", {person for one in proven.steps for person in one.people})

    def test_what_could_overturn_comes_first(self):
        two = OLD + "- parent: P-3 [S-2; against S-3]\n"
        third = "### P-3 Per Vik\n- living: no\n"
        self.assertEqual("disputed", rules(steps(TELLER + two + third))[0])
        weighed = steps(TELLER + two + "- because: the records disagree and neither can be preferred\n" + third)
        self.assertIn("weighed", rules(weighed))
        self.assertNotIn("disputed", rules(weighed))
        self.assertEqual(["P-3"], weighed.waiting)
        impossible = steps(TELLER + OLD + "- parent: P-3 [S-2]\n### P-3 Per Vik\n- living: no\n- born: 1895, Trentino [S-2]\n")
        self.assertEqual("conflict", rules(impossible)[0])

    def test_a_missing_year_or_place_or_name_is_found_first(self):
        self.assertIn("the place of the birth", steps(TELLER + "### P-2 Odd Vik\n- living: no\n- born: 1890 [S-2]\n").steps[1].what)
        self.assertIn("the year and the place", steps(TELLER + "### P-2 Odd Vik\n- living: no\n").steps[1].what)
        self.assertIn("the name", steps(TELLER + "### P-2 ? Father of the one who tells\n- living: no\n").steps[1].what)

    def test_an_unknown_place_names_no_archive(self):
        found = steps(TELLER + OLD.replace("Trentino", "Bergen"))
        self.assertIn("do not name an archive from memory", found.steps[1].where[0])

    def test_earlier_searches_are_not_forgotten(self):
        found = steps(TELLER + OLD, "- 2026-01-05 | Baptisms of Trento | births 1890, Odd Vik, P-2, index | nothing found |\n- 2026-01-06 | Parish of Ala | births 1890, P-2 | blocked |\n")
        text = " ".join(found.steps[1].careful)
        self.assertIn("proves little", text)
        self.assertIn("Was blocked", text)

    def test_great_grandparents_are_not_taken_for_living(self):
        chain = "".join(f"### P-{n} Name{n} Vik\n- living: unknown\n- parent: P-{n + 1} [S-1]\n" for n in (2, 3)) + "### P-4 Name4 Vik\n- living: unknown\n"
        found = steps(TELLER + chain)
        self.assertEqual((["home"], ["P-4"]), (rules(found), found.waiting))
        self.assertIn("P-3 Name3 Vik", found.steps[0].what)  # the grandparent's certificate names the great-grandparent
        self.assertIn("P-4 Name4 Vik", nextstep.shown(found))

    def test_nothing_left_is_not_the_end(self):
        full = OLD + "- parent: P-3 [S-2]\n- parent: P-4 [S-2]\n### P-3 Per Vik\n- living: no\n### P-4 Aud Li\n- living: no\n"
        found = steps(full, person="P-2")
        found.steps = []
        self.assertIn("does not mean the search is finished", nextstep.shown(found))

    def test_command(self):
        example = Path(__file__).resolve().parent.parent / "examples/ancona-rosario"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(0, nextstep.main(["--case", str(example)]))
        self.assertIn("Luigi Bellandi", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, nextstep.main(["P-999", "--case", str(example)]))


if __name__ == "__main__":
    unittest.main()
