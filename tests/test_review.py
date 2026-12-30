"""Faults that an independent review found in 0.10.0. Each input is as it was reported."""
import contextlib
import io
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from broots import book, consistency, coverage, family, gedcomx, kin, leads, nextstep, routing, tree
from broots.research import open_case

GX = "http://gedcomx.org/"


def record(text):
    return "# Family record\n" + text


class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def write(self, text, name="family.md"):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_quietly(self, main, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = main(list(map(str, args)))
        return code, out.getvalue(), err.getvalue()

    def tables(self, **files):
        for name, text in files.items():
            self.write(text, name.replace("_", "-") + ".csv")
        return self.folder

    def imported(self, middle, end=""):
        path = self.write("0 HEAD\n1 SOUR Toy\n0 @I1@ INDI\n1 NAME Lia /Vale/\n1 BIRT\n" + middle + end + "0 TRLR\n", "toy.ged")
        folder = self.folder / "case"
        self.assertEqual(0, self.run_quietly(tree.main, "--tree", folder, "import", path)[0])
        return next(place.parent for place in folder.rglob("people.csv"))


class ReviewTest(Cases):
    def test_1_a_date_of_death_that_has_not_come(self):
        path = self.write(record("## People\n### P-1 Lia Testvale\n- born: 1995\n- died: 2099\n### P-2 Max Testvale\n- living: no\n"))
        self.assertFalse(family.known_death("2099"))
        self.run_quietly(book.main, "--family", path, "--out", self.folder / "book.html")
        text = (self.folder / "book.html").read_text(encoding="utf-8")
        self.assertNotIn("Lia Testvale", text)
        self.assertIn("Max Testvale", text)
        self.assertIn("P-1 stays out of the book", self.run_quietly(family.main, path)[1])

    def test_2_a_death_that_is_denied_or_empty(self):
        for line, living in (("1 DEAT N", "unknown"), ("1 DEAT", "unknown"), ("1 DEAT\n2 DATE 3 MAR 2099", "unknown"), ("1 DEAT Y", "deceased"), ("1 DEAT\n2 PLAC Rome", "deceased"), ("1 BURI\n2 DATE 1950", "deceased")):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as folder:
                self.folder = Path(folder)
                case = open_case(self.imported("2 DATE 1995\n2 PLAC Rome\n", line + "\n"))
                self.assertEqual(living, next(iter(case.people.values())).living)
                self.assertEqual(living == "unknown", any("does not say" in note for note in case.notes))

    def test_3_unknown_is_no_reason_for_a_death(self):
        path = self.write(record("## People\n### P-1 Lia Vale\n- living: yes\n- parent: P-2 [S-1]\n### P-2 Ben Testvale\n- living: no\n- born: 1960 [S-1]\n- died: unknown [S-1]\n## Sources\n### S-1 Telling\n- kind: memory\n"))
        self.assertIn("without a reason: P-2", self.run_quietly(family.main, path)[1])

    def test_4_the_living_are_not_looked_up(self):
        for text in ("### P-1 Lia Vale\n- living: yes\n- born: 1995, Rome\n- parent: P-2 [S-1]\n### P-2 Ben Vale\n## Sources\n### S-1 One\n- kind: document\n", "### P-1 Lia Vale\n- born: 1995, Rome\n- living: unknown\n- died: unknown\n"):
            found = nextstep.Next(open_case(self.write(record("## People\n" + text))), "P-1")
            self.assertEqual(["home"], [one.rule for one in found.steps])

    def test_5_a_reason_does_not_settle_a_dispute(self):
        path = self.write(record("## People\n### P-1 Lia Vale\n- living: no\n- born: 1900, Rome\n- parent: P-2 [S-1; against S-2]\n- because: The records disagree and neither can be preferred.\n### P-2 Ben Vale\n- living: no\n- born: 1870, Rome\n"
                                 "## Sources\n### S-1 One\n- kind: document\n### S-2 Two\n- kind: document\n"))
        found = nextstep.Next(open_case(path), "P-1")
        self.assertEqual(["P-2"], found.waiting)
        self.assertIn("weighed", [one.rule for one in found.steps])
        self.assertFalse(any(one.people == ("P-2",) for one in found.steps))

    def test_6_told_is_not_certain(self):
        text = "## People\n### P-1 Lia Vale\n- living: yes\n- parent: P-2 [S-1]\n### P-2 Ben Testvale\n- living: no\n## Sources\n### S-1 Telling\n- kind: {}\n"
        for kind, certain in (("memory", False), ("first-hand memory", True), ("document", True)):
            found = kin.Kin(open_case(self.write(record(text.format(kind)))), "P-1").as_data()
            self.assertEqual(certain, found["people"][0]["certain"], kind)

    def test_7_two_halves_of_a_search_are_not_one_whole(self):
        path = self.write(record("## People\n### P-1 Lia Vale\n- living: no\n- born: 1900, Rome\n## Searches\n- 2026-01-01 | A | P-1 births 1900 scope: pages 1-5 of 10, page by page, every name | nothing |\n- 2026-01-02 | A | P-1 births 1900 scope: pages 6-10 of 10, page by page, spellings: Vale | nothing |\n"
                                 "- 2026-01-01 | B | P-1 births 1900 all pages every name index only | nothing |\n- 2026-01-02 | B | P-1 births 1900 pages 1-2 of 10 every name | partly read |\n"))
        case = open_case(path)
        self.assertEqual([False, False], [one["reliable"] for one in coverage.Coverage(case, coverage.searches_of(case)).negative])
        self.assertNotIn("do not repeat", nextstep.shown(nextstep.Next(case, "P-1")))
        whole = open_case(self.write(path.read_text(encoding="utf-8").replace("spellings: Vale", "every name")))
        self.assertTrue(coverage.Coverage(whole, coverage.searches_of(whole)).negative[0]["reliable"])

    def test_8_christened_later_than_born(self):
        events = "event_id,person_id,event_type,date\nE-1,P-1,death,1901\n{}E-3,P-2,christening,1905-01-01\n"
        for born in ("E-2,P-2,birth,1900\n", ""):
            place = self.tables(person_register="person_id,preferred_label,sex\nP-1,Lia Vale,F\nP-2,Ben Vale,M\n", event_register=events.format(born),
                                relationship_register="relationship_id,person_a_id,relationship_type,person_b_id,status\nR-1,P-1,parent-of,P-2,single-source\n")
            self.assertEqual([], [one.code for one in consistency.Check(open_case(place)).run().found if one.code == "born-after-death"])

    def test_9_a_refuted_birth_does_not_come_back(self):
        place = self.tables(person_register="person_id,preferred_label\nP-1,Lia Vale\n", event_register="event_id,person_id,event_type,date,status\nE-1,P-1,birth,1900,contradicted\nE-2,P-1,birth,1995,single-source\n")
        document = {"persons": [{"id": "a", "names": [{"nameForms": [{"fullText": "Lia Vale"}]}], "facts": [{"type": GX + "Birth", "date": {"original": "1995"}}]}]}
        found = gedcomx.compare(gedcomx.load(self.write(json.dumps(document), "record.json")), open_case(place))
        self.assertEqual("do not exclude", found["people"][0]["compare_with"][0]["birth_dates"])

    def test_10_a_date_with_one_end(self):
        data = routing.route("Veneto", "before 1900", "birth", "Catholic")
        self.assertEqual([], data["fits"])
        self.assertLessEqual({"it-veneto-parish", "it-veneto-civil"}, {one["id"] for one in data["maybe"]})
        self.assertEqual(["it-veneto-civil"], [one["id"] for one in routing.route("Veneto", "after 1900", "birth", "Catholic")["maybe"]])

    def test_11_a_reference_in_the_title_of_a_source(self):
        place = self.imported("2 SOUR @S1@\n", "0 @S1@ SOUR\n1 TITL Certificate 1234\n")
        self.assertEqual([("reference", "born", "Certificate 1234")], [(one.kind, one.event, one.text) for one in leads.leads(tree.Tree.load(place))])

    def test_12_a_link_to_nobody(self):
        place = self.tables(person_register="person_id,preferred_label\nP-1,Lia Vale\n", relationship_register="relationship_id,person_a_id,relationship_type,person_b_id,status\nR-1,P-1,parent-of,P-2,single-source\n")
        for main in (kin.main, nextstep.main):
            code, _, said = self.run_quietly(main, "--case", place)
            self.assertEqual(2, code)
            self.assertIn("R-1: there is no person P-2", said)


class SecondReviewTest(Cases):
    """What the same reviewer found in the corrections."""

    def next(self, text, person="P-1"):
        return nextstep.Next(open_case(self.write(record(text))), person)

    def test_21_a_death_later_this_year(self):
        today = date.today()
        self.assertFalse(family.known_death(f"{today + timedelta(1)}"))
        self.assertTrue(family.known_death(f"{today}"))
        self.assertTrue(family.known_death(f"{today.year}"))

    def test_22_only_a_plain_word_says_that_somebody_died(self):
        for line, living in (("1 DEAT 0", "unknown"), ("1 DEAT\n2 DATE UNKNOWN", "unknown"), ("1 DEAT\n2 NOTE Still alive", "unknown"), ("1 DEAT\n2 DATE 2099\n3 TIME 12:00", "unknown"),
                             ("1 DEAT N\n1 BURI N\n2 DATE 2020", "unknown"), ("1 DEAT\n2 CAUS fever", "deceased"), ("1 BURI Old cemetery, row 3", "deceased"), ("1 DEAT\n2 DATE BEF 2010", "deceased"), ("1 DEAT\n2 SOUR a letter", "deceased")):
            with self.subTest(line=line), tempfile.TemporaryDirectory() as folder:
                self.folder = Path(folder)
                case = open_case(self.imported("2 DATE 1995\n2 PLAC Rome\n", line + "\n"))
                self.assertEqual(living, next(iter(case.people.values())).living)
                self.assertEqual("home" if living == "unknown" else "parents", nextstep.Next(case, next(iter(case.people))).steps[0].rule)

    def test_23_the_log_does_not_go_around_the_rules(self):
        living = self.next("## People\n### P-1 Lia Vale\n- living: yes\n- born: 1995, Rome\n## Searches\n- 2026-01-01 | Rome | P-1 births 1995 | planned |\n")
        self.assertEqual((["home"], 1), ([one.rule for one in living.steps], len(living.held)))
        self.assertIn("Held back", nextstep.shown(living))
        disputed = self.next("## People\n### P-1 Lia Vale\n- living: no\n- born: 1900, Rome\n- parent: P-2 [S-1; against S-2]\n### P-2 Ben Vale\n- living: no\n- born: 1870, Rome\n"
                             "## Sources\n### S-1 One\n- kind: document\n### S-2 Two\n- kind: document\n## Searches\n- 2026-01-01 | Rome | P-2 births 1870 | planned |\n")
        self.assertEqual(1, len(disputed.held))
        self.assertNotIn("is known", " ".join(one.what for one in disputed.steps))

    def test_24_somebody_elses_tree_is_not_the_word_of_the_family(self):
        text = "## People\n### P-1 Lia Vale\n- living: yes\n- parent: P-2 [S-1]\n### P-2 Ben Testvale\n- living: no\n- born: 1960, Rome [S-1]\n## Sources\n### S-1 One\n- kind: {}\n"
        self.assertEqual(["P-2"], self.next(text.format("online tree")).waiting)
        told = self.next(text.format("memory"))
        self.assertEqual([], told.waiting)
        self.assertIn("only told", " ".join(told.steps[-1].careful))

    def test_25_generations_are_counted_on_the_way_that_was_taken(self):
        found = self.next("## People\n### P-1 Lia Vale\n- living: yes\n- parent: P-2 [S-1]\n- parent: P-3 [S-1; against S-2]\n### P-2 Ann Vale\n- living: yes\n- parent: P-3 [S-1]\n### P-3 Ada Vale\n- living: yes\n- parent: P-4 [S-3]\n"
                          "### P-4 Ben Vale\n- living: no\n- born: 1900, Rome\n## Sources\n### S-1 One\n- kind: document\n### S-2 Two\n- kind: document\n### S-3 Three\n- kind: memory\n")
        self.assertEqual(["P-4"], found.waiting)

    def test_26_pages_without_a_spelling_count_for_none(self):
        case = open_case(self.write(record("## People\n### P-1 Lia Vale\n- living: no\n- born: 1900, Rome\n## Searches\n- 2026-01-01 | A | P-1 births 1900 pages 1-5 of 10 | nothing |\n- 2026-01-02 | A | P-1 births 1900 scope: pages 6-10 of 10, page by page, spellings: Vale, Vail | nothing |\n")))
        self.assertEqual([False], [one["reliable"] for one in coverage.Coverage(case, coverage.searches_of(case)).negative])


if __name__ == "__main__":
    unittest.main()
