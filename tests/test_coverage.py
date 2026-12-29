import contextlib
import io
import json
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
        return coverage.Coverage(case, coverage.rows_of(case))

    def reasons(self, *lines):
        return " / ".join(why for one in self.run_on(*lines).negative for why in one["reasons"])

    def test_a_complete_search_holds_within_its_scope(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, all pages, spellings: Oak, Oake | nothing |")
        self.assertEqual([(one["reliable"], one["reasons"]) for one in found.negative], [(True, [])])
        self.assertIn("not proof that there was nothing", coverage.report(found))

    def test_every_reason_not_to_rely_on_an_empty_result(self):
        whole = "1884, all pages, spellings: Oak, Oake"
        for line, why in [
                ("1884, spellings: Oak, Oake", "it is not said that every page was read"),
                ("1884, frames 1-40 of 60, spellings: Oak, Oake", "not every page was read: frame: gaps 41-60"),
                (f"{whole}, frame 7 illegible", "illegible 7"),
                (f"{whole}, some are faded", "something was illegible"),
                (f"{whole}; then the site refused", "refused"),
                ("1884, all pages, spelling: Oak", "only one spelling was tried: Oak"),
                ("1884, all pages", "no spelling of the name is stated"),
                (f"index only, {whole}", "an index or a machine search"),
                ("1890-1900, all pages, spellings: Oak, Oake, births", "the years do not cover the birth of P-1 Ann Oak"),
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
        self.assertEqual(state["units"]["frame"], {"read": "12-56, 58-140", "total": 200, "gaps": "1-11, 141-200", "complete": False, "illegible": "57"})
        self.assertTrue(state["in_part"])

    def test_visits_to_one_source_are_joined(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, pages 1-30 of 60, spellings: Oak, Oake | nothing |",
                            "2026-01-02 | births of Elmford. | 1884, pages 31-60 of 60, spellings: Oak, Oake | nothing |")
        self.assertEqual((len(found.sources), [one["searches"] for one in found.negative]), (1, [["L-1", "L-2"]]))
        self.assertTrue(found.sources[0]["complete"] and found.negative[0]["reliable"])

    def test_one_spelling_in_each_half_is_not_both_in_the_whole(self):
        self.assertIn("not every page was read for the spelling", self.reasons("2026-01-01 | Births of Elmford | 1884, pages 1-30 of 60, spelling: Oak | nothing |",
                                                                               "2026-01-02 | Births of Elmford | 1884, pages 31-60 of 60, spelling: Oake | nothing |"))

    def test_a_skipped_page_read_later(self):
        state = self.run_on("2026-01-01 | Census | pages 1-10 of 10, page 4 skipped | nothing |", "2026-01-02 | Census | page 4 | nothing |").sources[0]
        self.assertTrue(state["complete"])

    def test_pages_read_for_another_name_or_year_do_not_count(self):
        self.assertIn("it is not said that every page was read",
                      self.reasons("2026-01-01 | Births of Elmford | 1884, spellings: Oak, Oake | nothing |", "2026-01-02 | Births of Elmford | 1884, all pages, spelling: Thornbury | nothing |"))
        self.assertIn("no pages are stated for the years 1890", self.reasons("2026-01-01 | Deaths of Elmford | 1884, all pages, every name | nothing |",
                                                                              "2026-01-02 | Deaths of Elmford | 1890, every name | nothing |"))

    def test_what_to_look_at_again(self):
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, all pages, spelling: Oak | nothing |")
        self.assertIn(("spelling", "the spelling Oake is known and was not tried"), [(one["kind"], one["what"]) for one in found.recheck])

    def test_a_person_date_and_place_that_came_later(self):
        record = PEOPLE.replace("## Sources", """### P-3 Mary Oak
- living: no
- born: 1870, Ashby [S-2]

## Sources
### S-2 Census of Ashby
- kind: document
- people: P-3""")
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, all pages | no Oak | census", "2026-01-05 | Census of Ashby | all pages | found S-2 |", record=record)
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
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, all pages, birth of Ann, spellings: Oak, Oake | nothing |")
        self.assertEqual((found.visits[0].about, found.negative[0]["reasons"]), (("P-1",), []))

    def test_other_scripts_and_unread_results(self):
        found = self.run_on("2026-01-01 | Books | 1884, all pages, spellings: \u041e\u043a, \u041e\u043a\u043a | see notes |")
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
        found = self.run_on("2026-01-01 | Births of Elmford | 1884, all pages, spelling: Oak | nothing |", record="## Searches\n")
        self.assertEqual(open_case(self.folder).place, str(self.folder / "tree"))
        found = coverage.Coverage(open_case(self.folder), coverage.rows_of(open_case(self.folder)))
        self.assertIn("the spelling Oake is known and was not tried", [one["what"] for one in found.recheck])
    def test_words_that_may_limit_a_reading_leave_it_open(self):
        for scope in ("all pages except the last ten", "all pages but the last two", "all pages, only the first half was checked", "all pages except for pages 40 to 45", "all pages bar three", "ALL PAGES SAVE TWO",
                      "all pages. Half checked", "all pages from 10 to 90", "all pages 10-90", "all pages, 10 unread", "all pages, sampling", "all pages Except Annex", "pages 1-90 of 90, only the left column",
                      "the whole book without the appendix", "cover to cover, half asleep", "all pages; except 7", "all pages in a hurry"):
            with self.subTest(scope=scope):
                self.assertFalse(self.run_on(f"2026-01-01 | Births of Elmford | 1884, {scope}, spellings: Oak, Oake | nothing |").negative[0]["reliable"])
        self.assertIn("words that may limit what was read [L-1: only, first]", self.reasons("2026-01-01 | Births of Elmford | 1884, all pages, spellings: Oak, Oake only on the first page | nothing |"))
        for scope in ("all pages", "every page", "all 90 pages", "the whole book", "volume 2, all pages", "pages 1-40, 41-90 of 90", "all pages read twice"):
            with self.subTest(scope=scope):
                self.assertTrue(self.run_on(f"2026-01-01 | Births of Elmford | 1884, {scope}, spellings: Oak, Oake | nothing |").negative[0]["reliable"])

    def test_a_large_letter_does_not_hide_a_limit(self):
        for said in ("all pages OMITTING pages 40-45", "all pages EXCL pages 40-45", "all pages Visually", "all pages SKIM ONLY", "pages 1-90 of 90 HASTILY", "pages 1-90 of 90, pages 45-40 skipped",
                     "pages 1-50, 90-51 of 90", "all pages, no pages read", "scope: pages 1-50 of 50, not read 45-40, page by page", "scope: pages 50-1 of 50, page by page"):
            with self.subTest(said):
                self.assertEqual([False], [one["reliable"] for one in self.run_on(f"2026-01-01 | Births of Elmford | 1884, {said}, spellings: Oak, Oake | nothing |").negative])
        self.assertIn("45-40 runs backwards", self.reasons("2026-01-01 | Births of Elmford | 1884, scope: pages 1-50 of 50, not read 45-40, page by page, spellings: Oak, Oake | nothing |"))
        for said in ("all pages of Elmford", "the whole book of St Mary, Dublin", "all pages, Oak family", "pages 1-90 of 90 in Rome", "at GARO, all pages"):
            with self.subTest(said):
                self.assertEqual([True], [one["reliable"] for one in self.run_on(f"2026-01-01 | Births of Elmford | 1884, {said}, spellings: Oak, Oake | nothing |").negative])

    def test_a_stated_scope_has_one_form(self):
        line = "2026-01-01 | Births of Elmford | 1884, scope: {}, spellings: Oak, Oake | nothing |"
        self.assertEqual([], self.run_on(line.format("pages 1-120 of 120, page by page")).negative[0]["reasons"])
        for scope, why in (("pages 1-39, 46-120 of 120, not read 40-45, page by page", "skipped 40-45"), ("pages 1-119 of 120, illegible 120, page by page", "illegible 120"), ("pages 1-90 of 120, page by page", "gaps 91-120"),
                           ("pages 1-120 of 120, index", "an index or a machine search"), ("pages 1-120 of 120", "its form is another one"), ("pages 1-130 of 120, page by page", "outside 1-120"),
                           ("pages 1-120 of 120, not read 4, page by page", "called read and not read"), ("pages 1-120 of 120, page by page, but not the last", "words that may limit")):
            with self.subTest(scope=scope):
                self.assertIn(why, self.reasons(line.format(scope)))



if __name__ == "__main__":
    unittest.main()
