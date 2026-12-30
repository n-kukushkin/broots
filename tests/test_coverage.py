import contextlib
import io
import json
import random
import re
import tempfile
import unittest
from pathlib import Path

from broots import coverage, tree
from broots.research import open_case

ROOT = Path(__file__).resolve().parent.parent
PEOPLE = """# Family record

## People
### P-1 Ann Oak
- written as: Ann Oake
- living: no
- born: 3 May 1884, Elmford [S-1]
- parent: P-2 [S-1]

### P-2 John Oak
- living: no
- born: about 1850

## Sources
### S-1 Birth entry of Ann
- kind: document

## Searches
"""


class CoverageTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)

    def run_on(self, *lines, record=PEOPLE):
        path = self.folder / "family.md"
        path.write_text(record + "".join(f"- {line}\n" for line in lines), encoding="utf-8")
        case = open_case(path)
        return coverage.Coverage(case, coverage.searches_of(case))

    def reasons(self, *lines):
        return " / ".join(why for one in self.run_on(*lines).negative for why in one["reasons"])

    def test_a_complete_search_holds_within_its_scope(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: whole book, page by page, spellings: Oak, Oake | nothing |")
        self.assertEqual([(one["reliable"], one["reasons"]) for one in found.negative], [(True, [])])
        self.assertIn("not proof that there was nothing", coverage.report(found))

    def test_every_reason_not_to_rely_on_an_empty_result(self):
        whole = "1884, scope: whole book, page by page, spellings: Oak, Oake"
        for line, why in [
                ("1884, spellings: Oak, Oake", "it is not said that every page was read"),
                ("1884, frames 1-40 of 60, spellings: Oak, Oake", "not every page was read: frame: gaps 41-60"),
                (f"{whole}, frame 7 illegible", "another list of pages"),
                (f"{whole}, some are faded", "something was illegible"),
                (f"{whole}; then the site refused", "refused"),
                ("1884, scope: whole book, page by page, spelling: Oak", "only one spelling was tried: Oak"),
                ("1884, scope: whole book, page by page", "no spelling of the name is stated"),
                (f"index only, {whole}", "an index or a machine search"),
                ("1890-1900, scope: whole book, page by page, spellings: Oak, Oake, births", "the years do not cover the birth of P-1 Ann Oak"),
                ("spellings: Oak, Oake", "no scope is stated"),
                (f"{whole}, not opened", "only found, not opened"),
        ]:
            with self.subTest(line):
                self.assertIn(why, self.reasons(f"2026-01-01 | Births of Elmford | {line} | nothing |"))

    def test_a_lost_volume_and_a_blocked_site(self):
        self.assertIn("missing or lost", self.reasons("2026-01-01 | Births of Elmford | 1884 | nothing: the volume for 1884 is missing |"))
        found = self.run_on("2026-01-01 | Births of Elmford | 1884 | blocked: captcha |")
        self.assertEqual(found.negative, [])
        self.assertIn("blocked", [one["kind"] for one in found.left])
        self.assertFalse(found.sources[0]["opened"])

    def test_pages_and_gaps(self):
        read, bad, total, rest = coverage.pages("frames 12-140 of 200, frame 57 illegible; pages 3, 5-9, 1884; skipped: pages 11-12")
        self.assertEqual((coverage.spans(read["frame"]), coverage.spans(read["page"]), total["frame"]), ("12-140", "3, 5-9", 200))
        self.assertEqual((bad["frame"]["illegible"], bad["page"]["skipped"]), ({57}, {11, 12}))
        self.assertIn("1884", rest)
        state = self.run_on("2026-01-01 | Census | frames 12-140 of 200, frame 57 illegible | nothing |").sources[0]
        self.assertEqual(state["units"]["frame"], {"read": "12-56, 58-140", "total": 200, "gaps": "1-11, 141-200", "complete": False, "unsure": "12-56, 58-140", "illegible": "57"})
        self.assertTrue(state["in_part"])

    def test_visits_to_one_source_are_joined(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: pages 1-30 of 60, page by page, spellings: Oak, Oake | nothing |",
                            "2026-01-02 | births of Elmford. | 1884, scope: pages 31-60 of 60, page by page, spellings: Oak, Oake | nothing |")
        self.assertEqual((len(found.sources), [one["searches"] for one in found.negative]), (1, [["L-1", "L-2"]]))
        self.assertTrue(found.sources[0]["complete"] and found.negative[0]["reliable"])

    def test_one_spelling_in_each_half_is_not_both_in_the_whole(self):
        self.assertIn("not every page was read for the spelling", self.reasons("2026-01-01 | Births of Elmford | 1884, scope: pages 1-30 of 60, page by page, spelling: Oak | nothing |",
                                                                               "2026-01-02 | Births of Elmford | 1884, scope: pages 31-60 of 60, page by page, spelling: Oake | nothing |"))

    def test_a_skipped_page_read_later(self):
        state = self.run_on("2026-01-01 | Census | scope: pages 1-3, 5-10 of 10, not read 4, page by page | nothing |", "2026-01-02 | Census | scope: pages 4 of 10, page by page | nothing |").sources[0]
        self.assertTrue(state["complete"])

    def test_pages_read_for_another_name_or_year_do_not_count(self):
        self.assertIn("it is not said that every page was read",
                      self.reasons("2026-01-01 | Births of Elmford | 1884, spellings: Oak, Oake | nothing |", "2026-01-02 | Births of Elmford | 1884, scope: whole book, page by page, spelling: Thornbury | nothing |"))
        self.assertIn("no pages are stated for the years 1890", self.reasons("2026-01-01 | Deaths of Elmford | 1884, scope: whole book, page by page, every name | nothing |",
                                                                              "2026-01-02 | Deaths of Elmford | 1890, every name | nothing |"))

    def test_what_to_look_at_again(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: whole book, page by page, spelling: Oak | nothing |")
        self.assertIn(("spelling", "the spelling Oake is known and was not tried"), [(one["kind"], one["what"]) for one in found.recheck])

    def test_a_person_date_and_place_that_came_later(self):
        record = PEOPLE.replace("## Sources", """### P-3 Mary Oak
- living: no
- born: 1870, Ashby [S-2]

## Sources
### S-2 Census of Ashby
- kind: document
- people: P-3""")
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: whole book, page by page | no Oak | census", "2026-01-05 | Census of Ashby | scope: whole book, page by page | found S-2 |", record=record)
        later = {one["kind"]: one for one in found.recheck if one["searches"] == ["L-1"] and one["found"]}
        self.assertEqual({kind: one["found"] for kind, one in later.items()}, dict.fromkeys(["date", "place", "person"], "2026-01-05"))
        self.assertIn("Ashby", later["place"]["what"])

    def test_the_plan_from_next_steps_empty_results_and_missing_records(self):
        found = self.run_on("2026-01-01 | Marriages of Elmford | 1884 | | ask the archive about Ann Oak")
        kinds = [one["kind"] for one in found.left]
        self.assertEqual((kinds.count("no result"), kinds.count("next step")), (1, 1))
        missing = [one["what"] for one in found.left if one["kind"] == "record"]
        self.assertIn("P-2 John Oak: the birth record was neither found nor searched", missing)
        self.assertNotIn("P-1 Ann Oak: the birth record was neither found nor searched", missing)

    def test_nothing_is_planned_about_the_living(self):
        found = self.run_on(record=PEOPLE.replace("- living: no\n- born: about 1850", "- living: yes\n- born: 1950"))
        self.assertFalse([one for one in found.left if "P-2" in one["people"]])

    def test_only_the_person_named_in_the_line(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: whole book, page by page, birth of Ann, spellings: Oak, Oake | nothing |")
        self.assertEqual((found.visits[0].about, found.negative[0]["reasons"]), (("P-1",), []))

    def test_other_scripts_and_unread_results(self):
        found = self.run_on("2026-01-01 | Books | 1884, scope: whole book, page by page, spellings: \u041e\u043a, \u041e\u043a\u043a | see notes |")
        self.assertEqual(sorted(found.visits[0].names.values()), ["\u041e\u043a", "\u041e\u043a\u043a"])
        self.assertIn("cannot read", found.unchecked[0])

    def test_registers_a_tree_and_the_command_change_nothing(self):
        example = ROOT / "examples" / "gavrilov"
        before = {path: path.read_bytes() for path in example.rglob("*") if path.is_file()}
        for args in ([str(example), "--json"], [str(ROOT / "examples" / "ancona-rosario" / "family.md"), "--person", "P-4"]):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(coverage.main(args), 0)
            self.assertIn("L-7", out.getvalue()) if "--person" in args else self.assertTrue(json.loads(out.getvalue())["sources"])
        self.assertEqual(before, {path: path.read_bytes() for path in example.rglob("*") if path.is_file()})
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(coverage.main([str(self.folder / "nowhere")]), 2)

    def test_a_tree_takes_the_searches_from_the_record_beside_it(self):
        lines = ["0 HEAD", "1 GEDC", "2 VERS 5.5.1", "1 CHAR UTF-8", "0 @I1@ INDI", "1 NAME Ann /Oak/", "1 NAME Ann /Oake/", "1 BIRT", "2 DATE 1884", "1 DEAT Y", "0 TRLR", ""]
        (self.folder / "a.ged").write_text("\n".join(lines), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tree.main(["--tree", str(self.folder / "tree"), "import", str(self.folder / "a.ged")]), 0)
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, scope: whole book, page by page, spelling: Oak | nothing |", record="## Searches\n")
        self.assertEqual(open_case(self.folder).place, str(self.folder / "tree"))
        found = coverage.Coverage(open_case(self.folder), coverage.searches_of(open_case(self.folder)))
        self.assertIn("the spelling Oake is known and was not tried", [one["what"] for one in found.recheck])
    def test_free_words_never_make_a_search_complete(self):
        for said in ("all pages except the last ten", "all pages, only the first half was checked", "ALL PAGES SAVE TWO", "all pages 10-90", "the whole book without the appendix", "all pages OMITTING pages 40-45", "all pages with Omissions",
                     "all pages Visually", "all pages, no page 10", "all pages or pages 1-2", "all pages, pages 1-5 of 10", "all 0 pages", "all pages", "every page", "the whole book", "pages 1-90 of 90"):
            with self.subTest(said):
                self.assertIn("it is not certain what was read", self.reasons(f"2026-01-01 | Births of Elmford | 1884, {said}, spellings: Oak, Oake | nothing |"))

    def test_beside_a_scope_words_can_only_take_away(self):
        for said in ("with Omissions", "EXCL. the annex", "but not the last", "no page 10", "pages 1-5 of 10", "skipped page 3", "missed ten pages", "MISSED TEN PAGES", "stopped halfway", "10", "St Mary, Dublin", "checked by hand", "spellings: Oak, Oake only on the first page"):
            with self.subTest(said):
                self.assertIn('beside "scope:" stands', self.reasons(f"2026-01-01 | Births of Elmford | 1884, scope: pages 1-90 of 90, page by page, {said}, spellings: Oak, Oake | nothing |"))
        for said in ("volume 2", "film 1234567", "births of Ann Oak", "every name"):
            with self.subTest(said):
                self.assertEqual("", self.reasons(f"2026-01-01 | Births of Elmford | 1884, {said}, scope: pages 1-90 of 90, page by page, spellings: Oak, Oake | nothing found |"))

    def test_one_year_does_not_speak_for_another(self):
        line = "2026-01-01 | Births of Elmford | {}, scope: pages {}, page by page, spellings: Oak, Oake | nothing |"
        self.assertIn("not every page was read for the years 1885", self.reasons(line.format(1884, "1-10 of 10"), line.format(1885, "1-5 of 10")))
        self.assertIn("not every page was read for the years 1884-1885", self.reasons(line.format(1884, "1-5 of 10"), line.format(1885, "6-10 of 10")))
        self.assertEqual("", self.reasons(line.format("1884-1885", "1-5 of 10"), line.format("1884-1885", "6-10 of 10")))

    def test_a_name_counts_only_where_the_book_was_read_for_it(self):
        line = "2026-01-01 | Births of Elmford | {}, scope: {}, {} | nothing |"
        book = "whole book, page by page"
        said = self.reasons(line.format(1884, book, "spelling: Oak"), line.format(1885, book, "spelling: Oake"))
        self.assertIn("not every page was read for the spelling Oak, Oake", said)
        self.assertIn("no spelling of the name is stated", self.reasons(line.format(1884, book, "every name"), line.format(1885, book, "").replace(", |", " |")))
        self.assertIn("only one spelling was tried: Oak", self.reasons(line.format(1884, book, "every name"), line.format(1885, book, "spelling: Oak")))
        self.assertEqual("", self.reasons(line.format(1884, book, "every name"), line.format(1885, book, "spellings: Oak, Oake")))
        self.assertIn("not looked for in the book itself: Oaks", self.reasons(line.format(1884, book, "spellings: Oak, Oake"), line.format(1884, "pages 1-10 of 10, index", "spelling: Oaks")))

    def test_by_chance_nothing_is_closed_that_nobody_read(self):
        """Searches made by chance. The program may call them complete only where every page of every year was read for every name it reports."""
        closed = 0
        for seed in range(400):
            chance, lines, read = random.Random(seed), [], {}
            for _ in range(chance.randint(1, 4)):
                years = chance.choice([[1884], [1885], [1884, 1885]])
                pages = chance.choice([range(1, 5), range(1, 5), range(1, 3), range(3, 5)])
                names = chance.choice([["Oak"], ["Oake"], ["Oak", "Oake"], ["Oak", "Oake"], ["every name"]])
                book = chance.random() < 0.85
                lines.append(f"2026-01-01 | Births of Elmford | {years[0]}{f'-{years[-1]}' * (len(years) > 1)}, scope: pages {pages[0]}-{pages[-1]} of 4, {'page by page' if book else 'index'}, "
                             f"{names[0] if names[0].startswith('every') else 'spellings: ' + ', '.join(names)} | nothing |")
                for year in years:
                    for name in ("Oak", "Oake") if names[0].startswith("every") else names:
                        read.setdefault((year, name), set()).update(pages if book else ())
            for one in self.run_on(*lines).negative:
                if one["reliable"]:
                    closed += 1
                    asked = [int(year) for year in re.findall(r"\d{4}", one["years"])]
                    with self.subTest(seed=seed, lines=lines):
                        self.assertTrue(all(read.get((year, name)) == {1, 2, 3, 4} for year in range(asked[0], asked[-1] + 1) for name in one["looked_for"] or ("Oak", "Oake")))
        self.assertGreater(closed, 30)

    def test_a_stated_scope_has_one_form(self):
        line = "2026-01-01 | Births of Elmford | 1884, scope: {}, spellings: Oak, Oake | nothing |"
        self.assertEqual([], self.run_on(line.format("pages 1-120 of 120, page by page")).negative[0]["reasons"])
        for scope, why in (("pages 1-39, 46-120 of 120, not read 40-45, page by page", "skipped 40-45"), ("pages 1-119 of 120, illegible 120, page by page", "illegible 120"), ("pages 1-90 of 120, page by page", "gaps 91-120"),
                           ("pages 1-120 of 120, index", "an index or a machine search"), ("pages 1-50 of 50, not read 45-40, page by page", "45-40 runs backwards"), ("pages 50-1 of 50, page by page", "runs backwards"), ("pages 1-120 of 120", "its form is another one"), ("pages 1-130 of 120, page by page", "outside 1-120"),
                           ("pages 1-120 of 120, not read 4, page by page", "called read and not read"), ("pages 1-120 of 120, page by page, but not the last", 'beside "scope:" stands but')):
            with self.subTest(scope=scope):
                self.assertIn(why, self.reasons(line.format(scope)))


if __name__ == "__main__":
    unittest.main()
