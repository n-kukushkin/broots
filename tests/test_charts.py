import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from broots import book, charts, family

ROOT = Path(__file__).resolve().parent.parent
RECORD = """## People
### P-1 Ada Alder
- living: no
- born: 1 May 1920, New Haven [S-1]
- lived: 1940-1960, Harbour Town [S-1]
- died: 1990 [S-1]
- parent: P-2 [S-1]
- parent: P-3 [S-1]
### P-2 Bruno Alder
- living: no
- born: about 1890, Old Haven [S-1]
- parent: P-4 possibly [S-2]
- because: The list names a son and no mother.
- spouse: P-3 [S-1]
### P-3 Cora Birch
- living: no
- born: 1895, Old Haven [S-1; against S-2]
- because: The certificate was written by the registrar.
### P-4 Dov Alder
- living: no
### P-5 Lily Living
- living: yes
- born: 1950, Secret Town [S-3]
- parent: P-1 [S-3]
## Places
- Old Haven; Vieux Port | 50.1, 1.8
- New Haven | -35.0, -58.0
- Harbour Town | -34.0, 151.0
- Secret Town | 10.0, 10.0
## Sources
### S-1 Certificate
- kind: document
- date: 1920
- says: a paper
### S-2 List
- kind: document
- says: a list
### S-3 Private paper
- kind: document
"""


class ChartsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "stories").mkdir()

    def case(self, text=RECORD, **options):
        (self.dir / "family.md").write_text(text, encoding="utf-8")
        record = family.Record(self.dir / "family.md")
        with tempfile.TemporaryDirectory() as folder:
            record.write_case(folder)
            return book.Case(folder, **options)

    def test_nobody_living_and_no_place_of_theirs_is_drawn(self):
        text = book.Book(self.case()).html()
        for word in ("Lily", "Secret", "Private paper", "P-5"):
            self.assertNotIn(word, text)

    def test_what_is_not_proven_is_dashed(self):
        case = self.case()
        shown = book.Book(case)
        self.assertRegex(charts.tree(case, shown.w, shown.short), r'class="ln open" data-a="P-4" data-b="P-2"')
        fan = charts.fans(case, shown.w, shown.short)
        self.assertRegex(fan, r'href="#p-P-4" class="part open"')
        self.assertRegex(fan, r'href="#p-P-2" class="part"')
        self.assertIn("The list names a son and no mother.", shown.html())

    def test_a_contradiction_shows_both_sides_and_the_reason(self):
        text = book.Book(self.case()).html()
        self.assertRegex(text, r'class="clash"(.|\n)*a paper(.|\n)*a list(.|\n)*written by the registrar')

    def test_a_reason_that_names_a_living_person_is_not_printed(self):
        text = book.Book(self.case(RECORD.replace("no mother.", "Lily Living.").replace("the registrar", "Lily Living"))).html()
        self.assertNotIn("Lily", text)

    def test_moves_follow_the_record(self):
        case = self.case()
        self.assertEqual([step[:2] for step in charts.moves(case)["P-1"]], [(1920, "New Haven"), (1940, "Harbour Town")])
        text = charts.world_map(case, book.WORDS)
        self.assertEqual(text.count('class="move"'), 1)
        self.assertIn('data-year="1940"', text)

    def test_a_move_over_the_pacific_does_not_run_around_the_world(self):
        case = self.case(RECORD.replace("50.1, 1.8", "38.0, -122.0").replace("-35.0, -58.0", "38.0, -121.0"))
        places = [float(x) for x in re.findall(r'<circle cx="(\d+)"', charts.world_map(case, book.WORDS))]
        self.assertEqual(len(places), 3)
        self.assertLess(min(places), max(places) - 300)
        self.assertGreater(max(places), 700)  # California stands to the right of Australia

    def test_the_first_name_of_a_place_is_used_and_the_longest_name_wins(self):
        (self.dir / "family.md").write_text(RECORD.replace("1895, Old Haven", "1895, Vieux Port"), encoding="utf-8")
        record = family.Record(self.dir / "family.md")
        self.assertEqual(record.where("in vieux port, near the church"), "Old Haven")
        record.places["Haven"] = ("Haven", 0.0, 0.0)
        self.assertEqual(record.where("Old Haven"), "Old Haven")
        self.assertEqual(record.where("Old Havens"), "")

    def test_a_wrong_place_is_reported(self):
        for line in ("- Nowhere", "- Nowhere | north, west", "- Nowhere | 95, 10", "- | 5, 10"):
            (self.dir / "family.md").write_text(RECORD.replace("## Sources", line + "\n## Sources"), encoding="utf-8")
            self.assertEqual(len(family.Record(self.dir / "family.md").errors), 1, line)

    def test_cards_never_overlap(self):
        record = family.Record(ROOT / "examples" / "ancona-rosario" / "family.md")
        with tempfile.TemporaryDirectory() as folder:
            record.write_case(folder)
            case = book.Case(folder)
        rows = {}
        for x, level in charts.layout(case).values():
            rows.setdefault(level, []).append(x)
        self.assertEqual(sorted(rows), [0, 1, 2, 3, 4])
        for row in rows.values():
            row.sort()
            self.assertTrue(all(b - a >= charts.CARD for a, b in zip(row, row[1:])), row)

    def test_strange_families_can_be_drawn(self):
        ring = RECORD.replace("### P-4 Dov Alder\n- living: no", "### P-4 Dov Alder\n- living: no\n- parent: P-1 [S-1]")  # his own great-grandson
        two = RECORD.replace("### P-4 Dov Alder\n- living: no", "### P-4 Dov Alder\n- living: no\n- spouse: P-3 [S-1]\n- spouse: P-1 [S-1]")
        for text in (ring, two):
            self.assertIn('class="tree"', book.Book(self.case(text)).html())

    def test_a_large_family_is_drawn_quickly(self):
        people = "".join(f"### P-{n} Person Number{n}\n- living: no\n- born: {1700 + n // 4}\n" + (f"- parent: P-{n // 2} [S-1]\n" if n > 1 else "") for n in range(1, 400))
        spots = charts.layout(self.case("## People\n" + people + "## Sources\n### S-1 Paper\n- kind: document\n"))
        self.assertEqual(len(spots), 399)

    def test_figures_count_only_what_is_known(self):
        case = self.case()
        found = dict((text, number) for number, text in charts.facts(case, book.WORDS))
        self.assertEqual(found[book.WORDS["f_links"]], "2 / 3")
        self.assertIsNone(charts.exact("about 1890"))
        for text in ("1890?", "c1890", "abt 1890", "bef. 1890", "by 1890", "1890s", "1890/10", "1890-1895", "around 1890"):
            self.assertIsNone(charts.exact(text), text)
        for text in ("1890", "1890-05-01", "1 May 1890", "May 1, 1890", "May 1890", "01.05.1890"):
            self.assertEqual(charts.exact(text), 1890, text)
        self.assertEqual(charts.exact("1 May 1920"), 1920)
        self.assertAlmostEqual(charts.distance((0, 0), (0, 180)), 20015, delta=1)

    def test_spread_keeps_the_order_and_the_distance(self):
        self.assertEqual(charts.spread([50, 50, 400], [100, 100, 100]), [0, 100, 400])

    def test_opening_story(self):
        (self.dir / "stories" / "opening.md").write_text("# How it began\n\nWith [Ada](P-1).", encoding="utf-8")
        text = book.Book(self.case()).html()
        self.assertIn('<div class="opening"><h3>How it began</h3>', text)
        (self.dir / "stories" / "opening.md").write_text("For Lily Living.", encoding="utf-8")
        self.assertNotIn("Lily", book.Book(self.case()).html())

    def test_a_copy_for_one_reader(self):
        self.case()
        out = self.dir / "book.html"
        arguments = ["--family", str(self.dir / "family.md"), "--out", str(out)]
        run = lambda *more: subprocess.run([sys.executable, "-B", "-m", "broots", "book", *arguments, *more], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run("--for", "P-1", "--as", "grandchild").returncode, 0)
        text = out.read_text(encoding="utf-8")
        self.assertIn('<option value="P-1" selected>', text)
        self.assertIn('<option value="2" selected>', text)
        self.assertEqual(run("--for", "P-5").returncode, 2)


    def test_a_year_beside_doubt_is_not_a_death(self):
        for text in ("unknown, still alive in 2019", "not known, letter of 1995", "last seen 2001", "alive in 2019"):
            self.assertFalse(family.known_death(text), text)
            self.assertNotIn("Dov", book.Book(self.case(RECORD.replace("### P-4 Dov Alder\n- living: no", f"### P-4 Dov Alder\n- died: {text} [S-1]"))).html())
        for text in ("1943", "about 1920, Old Haven", "yes", "March 1943"):
            self.assertTrue(family.known_death(text), text)

    def test_two_answers_about_living_are_a_mistake(self):
        with self.assertRaisesRegex(ValueError, "two different lines"):
            self.case(RECORD.replace("- living: yes", "- living: no\n- living: yes"))

    def test_a_story_that_points_to_a_hidden_person_is_left_out(self):
        for name in ("opening", "P-1"):
            (self.dir / "stories" / f"{name}.md").write_text("[Lily](P-5), born in Boston.", encoding="utf-8")
        case = self.case()
        self.assertEqual(case.stories, {})
        self.assertNotIn("Boston", book.Book(case).html())

    def test_dates_from_a_tree_are_not_shown_as_proven(self):
        case = self.case(RECORD.replace("### P-4 Dov Alder\n- living: no", "### P-4 Dov Alder\n- living: no\n- born: 1800 [S-4]\n- died: 1899 [S-4]") + "### S-4 Tree\n- kind: online tree\n")
        shown = book.Book(case)
        self.assertEqual(shown.short("P-4"), "1800? – 1899?")
        self.assertRegex(shown.timeline(), r"Born: [^\n]*Dov Alder</a> <span class=\"word\">\(possibly\)")
        self.assertFalse(any("Dov" in text for _, text in charts.facts(case, shown.w)))

    def test_the_map_keeps_the_words_of_the_record(self):
        self.assertIn('<span class="soft">before 1920</span>', charts.world_map(self.case(RECORD.replace("1 May 1920", "before 1920")), book.WORDS))

    def test_two_short_lives_in_one_year(self):
        text = RECORD.replace("1 May 1920", "1900").replace("1990 [S-1]", "1900 [S-1]").replace("about 1890", "").replace("1895", "1900")
        self.assertIn('class="lives"', book.Book(self.case(text)).html())

    def test_only_web_addresses_become_links(self):
        self.assertEqual(book.Book.web({"public_link": "javascript:alert(1)"}), "")


class DemonstrationTest(unittest.TestCase):
    def test_the_public_demonstration_is_what_the_program_makes_now(self):
        sys.path.insert(0, str(ROOT / "ci"))
        self.addCleanup(sys.path.remove, str(ROOT / "ci"))
        import demo
        self.assertEqual((ROOT / "docs" / "demo" / "index.html").read_text(encoding="utf-8"), demo.page(), "run python3 ci/demo.py --pdf CHROME")
        self.assertNotIn("Whitcomb", demo.page())


if __name__ == "__main__":
    unittest.main()
