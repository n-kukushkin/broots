import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from broots import consistency, dates
from broots.research import open_case

ROOT = Path(__file__).resolve().parent.parent


def ged(people, families):
    """{number: (sex, born, died, other lines)}, [(husband, wife, children, married)]"""
    out = ["0 HEAD", "1 GEDC", "2 VERS 5.5.1", "1 CHAR UTF-8"]
    for number, (sex, born, died, *more) in people.items():
        out += [f"0 @I{number}@ INDI", f"1 NAME Person{number} /Oak/", f"1 SEX {sex}"]
        out += ["1 BIRT", f"2 DATE {born}"] * bool(born) + ["1 DEAT", f"2 DATE {died}"] * bool(died) + more
        out += [f"1 FAMS @F{n}@" for n, one in enumerate(families) if number in one[:2]] + [f"1 FAMC @F{n}@" for n, one in enumerate(families) if number in one[2]]
    for n, (husband, wife, children, married) in enumerate(families):
        out += [f"0 @F{n}@ FAM"] + [f"1 HUSB @I{husband}@"] * bool(husband) + [f"1 WIFE @I{wife}@"] * bool(wife) + [f"1 CHIL @I{child}@" for child in children]
        out += ["1 MARR", f"2 DATE {married}"] * bool(married)
    return "\n".join([*out, "0 TRLR", ""])


class DatesTest(unittest.TestCase):
    def test_what_a_date_can_mean(self):
        for text, first, last in [("3 March 1921", "1921-03-03", "1921-03-03"), ("BET 1890 AND 1895", "1890-01-01", "1895-12-31"), ("BEF 1888", None, "1887-12-31"),
                                  ("after 1888", "1889-01-01", None), ("1921-02", "1921-02-01", "1921-02-28"), ("17.10.1863", "1863-10-17", "1863-10-17"),
                                  ("3/4/1890", "1890-03-04", "1890-04-03"), ("1892 or 1893", "1892-01-01", "1893-12-31"), ("1890s", "1890-01-01", "1899-12-31"),
                                  ("2 FEB 1732/33", "1732-02-02", "1733-02-02"), ("FROM 1900 TO 1910", "1900-01-01", "1910-12-31"), ("3 de marzo de 1921", "1921-03-03", "1921-03-03")]:
            with self.subTest(text):
                one = dates.of(text)
                self.assertEqual((one.first, one.last), tuple(value and date.fromisoformat(value) for value in (first, last)))
                self.assertFalse(one.about or one.unread)

    def test_calendars(self):
        self.assertEqual(dates.of("@#DJULIAN@ 17 OCT 1863").first, date(1863, 10, 29))
        self.assertEqual(dates.of("17 October 1863 (old style)").first, date(1863, 10, 29))
        for text, day in [("12 Khordad 1304 S.H.", date(1925, 6, 2)), ("1 Rajab 1300 AH", date(1883, 5, 8))]:
            one = dates.of(text)
            self.assertTrue(one.first <= day <= one.last and (one.last - one.first).days <= 4, text)

    def test_what_is_not_understood_is_not_guessed(self):
        for text in ("30 February 1890", "@#DHEBREW@ 5 TSH 5650", "in the year of the flood 1890", "44 B.C.", "1888, Port Elsa"):
            with self.subTest(text):
                self.assertTrue(dates.of(text).unread)
                self.assertFalse(dates.of(text))
        self.assertFalse(dates.of("unknown").unread)

    def test_about_has_an_assumed_margin_and_says_so(self):
        for text in ("ABT 1860", "about 1860", "1860?", "1860 (from the age)"):
            self.assertTrue(dates.of(text).about, text)


class ConsistencyTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)

    def tree(self, people, families=()):
        from broots import tree
        (self.folder / "a.ged").write_text(ged(people, list(families)), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tree.main(["--tree", str(self.folder / "tree"), "import", str(self.folder / "a.ged")]), 0)
        return consistency.Check(open_case(self.folder)).run()

    def codes(self, *args):
        return {(one.code, one.level) for one in self.tree(*args).found}

    def test_an_ordinary_family_is_silent(self):
        self.assertEqual(self.codes({1: ("M", "1860", "1930"), 2: ("F", "1865", "1940"), 3: ("M", "2 JAN 1890", "1950"), 4: ("F", "3 JAN 1890", "")}, [(1, 2, [3, 4], "1888")]), set())

    def test_what_cannot_be(self):
        for people, families, wanted in [
                ({1: ("M", "1900", "1890")}, (), ("dead-before-born", "conflict")),
                ({1: ("M", "1900", ""), 2: ("M", "1880", "")}, [(1, None, [2], "")], ("child-first", "conflict")),
                ({1: ("F", "1860", "1890"), 2: ("M", "1892", "")}, [(None, 1, [2], "")], ("born-after-death", "conflict")),
                ({1: ("M", "1860", "1890"), 2: ("M", "1893", "")}, [(1, None, [2], "")], ("born-after-death", "conflict")),
                ({1: ("M", "1860", "1890", "1 BIRT", "2 DATE 1871")}, (), ("two-dates", "conflict")),
                ({1: ("M", "1860", "1890"), 2: ("F", "1862", "")}, [(1, 2, [], "1895")], ("after-death", "conflict"))]:
            with self.subTest(wanted):
                self.setUp()
                self.assertIn(wanted, self.codes(people, families))

    def test_what_is_only_seldom_is_never_called_impossible(self):
        for people, families, wanted in [
                ({1: ("M", "1800", "1905")}, (), "long-life"),
                ({1: ("F", "1880", ""), 2: ("M", "1892", "")}, [(None, 1, [2], "")], "young-parent"),
                ({1: ("F", "1840", ""), 2: ("M", "1895", "")}, [(None, 1, [2], "")], "old-parent"),
                ({1: ("F", "1860", ""), 2: ("M", "1 JAN 1890", ""), 3: ("M", "1 MAY 1890", "")}, [(None, 1, [2, 3], "")], "births-too-close"),
                ({1: ("M", "1860", "", "1 RESI", "2 DATE 5 MAY 1890", "2 PLAC Harwell", "1 RESI", "2 DATE 5 MAY 1890", "2 PLAC Merrin")}, (), "two-places")]:
            with self.subTest(wanted):
                self.setUp()
                self.assertEqual(self.codes(people, families), {(wanted, "unusual")})

    def card(self, *lines):
        (self.folder / "family.md").write_text("# Family record\n\n## People\n### P-1 Peter Stone\n- living: no\n- born: 1790 [S-1]\n- died: 1850 [S-1]\n" + "".join(f"{line}\n" for line in lines) + "\n## Sources\n### S-1 A book\n- kind: document\n", encoding="utf-8")
        return consistency.Check(open_case(self.folder)).run()

    def test_a_line_with_a_year_that_nobody_read_is_named(self):
        check = self.card("- census: 1857, Lower Mill, head of the household [S-1]", "- trade: miller", "1861 moved away")
        self.assertEqual(check.found, [])
        text = consistency.report(check)
        self.assertIn("2 lines with a year whose first word is not known", text)
        self.assertIn("P-1 'census: 1857, Lower Mill", text)
        self.assertNotIn("nothing was left out", text)
        self.assertIn("nothing was left out", consistency.report(self.card("- trade: miller")))

    def test_a_fact_that_begins_with_its_date_is_compared(self):
        found = self.card("- fact: 1857, census, head of the household [S-1]", "- fact: 1801, school [S-1]", "- fact: a miller; his son said so in 1857 [S-1]", "- guess: 1858, perhaps in the city").found
        self.assertEqual([(one.code, one.level) for one in found], [("after-death", "unusual")])
        self.assertIn("1857, census", " ".join(found[0].because))
        self.assertEqual(open_case(self.folder).events, [event for event in open_case(self.folder).events if "census" not in event.words])

    def test_a_child_cannot_be_a_parent(self):
        for born, wanted in (("1808", "conflict"), ("1810", "unusual"), ("ABT 1801", "unusual")):
            with self.subTest(born):
                self.setUp()
                self.assertEqual(self.codes({1: ("F", "1800", ""), 2: ("M", born, "")}, [(None, 1, [2], "")]), {("young-parent", wanted)})

    def test_a_death_about_a_year_before_the_birth_is_a_question(self):
        for died, born, sex, wanted in (("ABT 1830", "1834", "F", True), ("ABT 1830", "1834", "M", True), ("ABT 1830", "1831", "M", False), ("ABT 1830", "1830", "F", False), ("1830", "ABT 1834", "F", True), ("ABT 1836", "1834", "F", False)):
            with self.subTest((died, born, sex)):
                self.setUp()
                family = [(None, 1, [2], "")] if sex == "F" else [(1, None, [2], "")]
                self.assertEqual(self.codes({1: (sex, "1800", died), 2: ("M", born, "")}, family), {("born-after-death", "unusual")} if wanted else set())

    def test_a_posthumous_child_is_in_order(self):
        self.assertEqual(self.codes({1: ("M", "1860", "1 JAN 1890"), 2: ("M", "1 AUG 1890", "")}, [(1, None, [2], "")]), set())

    def test_about_and_an_unnamed_calendar_soften_a_conflict(self):
        self.assertEqual(self.codes({1: ("M", "ABT 1885", ""), 2: ("M", "1879", "")}, [(1, None, [2], "")]), {("child-first", "unusual")})
        self.setUp()  # ten days apart: one of the two books may follow the old calendar
        self.assertEqual(self.codes({1: ("M", "15 MAR 1890", "5 MAR 1890")}), {("dead-before-born", "unusual")})
        self.setUp()
        self.assertEqual(self.codes({1: ("M", "@#DJULIAN@ 15 MAR 1890", "@#DJULIAN@ 5 MAR 1890")}), {("dead-before-born", "conflict")})

    def test_an_adopted_child_is_not_judged_by_birth(self):
        record = """# Family record

## People
### P-1 Ada Oak
- living: no
- born: 1900 [S-1]
- parent: P-2 adoptive [S-1]

### P-2 Ben Oak
- living: no
- born: 1890 [S-1]
- died: 1895 [S-1]

## Sources
### S-1 A paper
- kind: document
"""
        (self.folder / "family.md").write_text(record, encoding="utf-8")
        self.assertEqual(consistency.Check(open_case(self.folder)).run().found, [])
        (self.folder / "family.md").write_text(record.replace(" adoptive", ""), encoding="utf-8")
        found = consistency.Check(open_case(self.folder)).run().found
        self.assertIn("born-after-death", {one.code for one in found})

    def test_every_remark_names_its_statements_and_the_open_link(self):
        found = self.tree({1: ("M", "1900", ""), 2: ("M", "1880", "")}, [(1, None, [2], "")]).found[0]
        self.assertEqual(found.people, ("P-1", "P-2"))
        self.assertRegex(" ".join(found.because), r"1900 \[T-\d+.*1880 \[T-\d+.*is open")
        self.assertIn("not proven", found.look)

    def test_spaces_that_a_hand_left_around_an_id_change_nothing(self):
        said = [(1, None, [2], "")]
        people = {1: ("M", "1900", ""), 2: ("M", "1880", "")}
        expected = self.tree(people, said).found
        links = next(self.folder.rglob("links.csv"))
        links.write_bytes(links.read_bytes().replace(b"P-1", b" P-1").replace(b"P-2", b"P-2 "))
        case = open_case(self.folder)
        self.assertEqual([link["ids"] for link in case.links.values()], [["P-1 P-2"]])
        self.assertEqual(consistency.Check(case).run().found, expected)

    def test_silence_is_explained(self):
        check = self.tree({1: ("M", "", ""), 2: ("M", "in a cold winter 1880", "")}, [(1, None, [2], "")])
        text = consistency.report(check)
        for part in ("dates this program cannot read", "people without a date", "without the dates to check them"):
            self.assertIn(part, text)

    def test_nothing_is_changed_and_json_is_plain_data(self):
        self.tree({1: ("M", "1900", "1890")})
        before = {path: path.read_bytes() for path in self.folder.rglob("*") if path.is_file()}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(consistency.main([str(self.folder), "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["findings"][0]["code"], "dead-before-born")
        self.assertEqual(before, {path: path.read_bytes() for path in self.folder.rglob("*") if path.is_file()})

    def test_the_same_family_in_three_stores(self):
        """The example as family.md and as registers gives the same people, links and dates."""
        from broots.family import Record
        source = ROOT / "examples" / "ancona-rosario" / "family.md"
        Record(source).write_case(self.folder / "case")
        one, two = open_case(source), open_case(self.folder / "case")
        self.assertEqual(one.people, two.people)
        self.assertEqual(one.links, two.links)
        self.assertEqual([(event.kind, event.people, event.date) for event in one.events], [(event.kind, event.people, event.date) for event in two.events])
        self.assertEqual([len(one.sources), len(one.searches)], [len(two.sources), len(two.searches)])


if __name__ == "__main__":
    unittest.main()
