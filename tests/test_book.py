import contextlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from broots import book, names
from broots.case import bare
from letters import cyr

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "gavrilov"
PEOPLE = "person_id,preferred_label,living_status,birth_estimate\n"
LINKS = "relationship_id,person_a_id,relationship_type,person_b_id,biological_legal_household,status\n"
PAPERS = "artifact_id,source_title,source_url_or_path,source_type,record_date,person_ids,summary\n"
CLAIMS = "claim_id,claim_text,subject_person_ids,artifact_ids,status\n"


class BookTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "stories").mkdir()

    def case(self, people, links="", papers="", claims="", **options):
        for name, head, rows in (("person", PEOPLE, people), ("relationship", LINKS, links),
                                 ("artifact", PAPERS, papers), ("claims", CLAIMS, claims)):
            (self.dir / f"{name}-register.csv").write_text(head + rows, encoding="utf-8")
        return book.Case(self.dir, **options)

    def page(self, *args, **options):
        return book.Book(self.case(*args, **options)).html()

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = book.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def test_example_builds(self):
        out = self.dir / "book.html"
        code, said = self.run_main("--case-dir", str(EXAMPLE), "--out", str(out))
        text = out.read_text(encoding="utf-8")
        self.assertEqual(code, 0, said)
        self.assertIn('<span class="word">possibly</span> <a href="#p-P-0006">Ignat Gavrilov</a>', text)
        self.assertIn("Family memories", text)
        self.assertIn("Stepan, who did not come back", text)

    def test_every_local_link_has_a_target_and_nothing_is_loaded(self):
        text = book.Book(book.Case(EXAMPLE)).html()
        ids = re.findall(r'\bid="([^"]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLessEqual(set(re.findall(r'href="#([^"]+)"', text)), set(ids))
        self.assertEqual(text.count('src="data:image/svg+xml;base64,'), 3)
        text = text.replace("'url(\"'+s+'\")'", "")  # the script borrows a picture of this same page
        self.assertNotRegex(text, r'https?://|\bsrc="(?!data:image/)|href="[^#]|url\(|@import')

    def test_only_people_marked_deceased_are_shown(self):
        people = "P-1,Old Oak,deceased,1900\nP-2,Lily Living,living,1990\nP-3,Una Unknown,unknown,1950\nP-4,Bea Blank,,1960\n"
        text = self.page(people, "R-1,P-1,parent-of,P-2,,corroborated\n")
        self.assertIn("Old Oak", text)
        for name in ("Lily", "Una", "Bea", "P-2", "P-3", "P-4", "1990"):
            self.assertNotIn(name, text)

    def test_records_about_or_naming_the_living_are_left_out(self):
        (self.dir / "stories" / "P-1.md").write_text("He raised Lily\nLiving.", encoding="utf-8")
        (self.dir / "stories" / "P-2.md").write_text("Secret story", encoding="utf-8")
        case = self.case("P-1,Old Oak,deceased,1900\nP-2,Lily Living,living,1990\n", "",
                         "A-1,Shared paper,,letter,1995,P-1;P-2,One\nA-2,Letter,,letter,1996,P-1,From lily living\n"
                         "A-3,Nobody named,,letter,1997,,Three\nA-4,Kept paper,,letter,1950,P-1,Four\n",
                         "C-1,About both,P-1;P-2,A-1,corroborated\nC-2,Kept claim,P-1,A-1,single-source\n")
        text = book.Book(case).html()
        for secret in ("Shared paper", "From lily", "Nobody named", "About both", "He raised", "Secret story"):
            self.assertNotIn(secret, text)
        self.assertIn("Kept paper", text)
        self.assertIn("Some sources are left out", text)
        self.assertEqual(case.left_out, 5)

    def hidden(self, name, text, variants=""):
        """True when a mention is recognised in a story, a document and a statement."""
        (self.dir / "stories" / "P-1.md").write_text(text, encoding="utf-8")
        line = " ".join(text.split())
        case = self.case(f"P-1,Old Oak,deceased,1900\nP-2,{name},living,1990\n", "",
                         f'A-1,Paper,,letter,1950,P-1,"{line}"\n', f'C-1,"{line}",P-1,A-1,single-source\n')
        if variants:
            path = self.dir / "person-register.csv"
            head, first, second = path.read_text(encoding="utf-8").splitlines()
            path.write_text(f"{head},names_as_written,normalized_name_variants\n{first},,\n{second},{variants}\n", encoding="utf-8")
            case = book.Case(self.dir)
        found = [not case.stories, not case.artifacts, not case.claims]
        self.assertEqual(len(set(found)), 1, (text, found))
        book.Book(case).html()
        return found[0]

    def test_forms_of_a_hidden_name(self):
        for text in (cyr("~Ostavil dom vnuchke Anne Petrovne Lesnoj~."), cyr("~Lesnaya Anna Petrovna~"), cyr("~Anna Lesnaya~"), cyr("~s Annoj Lesnoyu~"),
                     cyr("~pis^mo Anny~ (~urozhd~. ~Lesnoj~)"), cyr("~Anna i Petr Lesnye~"), cyr("~vnuchke Anne Petrovne~"), cyr("~ANNA LESNAYa~"), cyr("~An~\u00ad~na Les~\u00ad~naya~"),
                     cyr("~Anna Les~-\n~naya~"), cyr("~Anna~\n~Lesnaya~"), cyr("~Anna~ (~po muzhu Lesnaya~)"), cyr("~Anna~, ~v zamuzhestve Lesnaya~"),
                     cyr("~Anna Dubova~, ~po vtoromu muzhu Lesnaya~"), cyr("~Anna vyshla zamuzh za Lesnogo~"), cyr("~Lesnaya~ (~urozhdennaya Dubova~) ~Anna~"),
                     cyr("~Anna~&nbsp;~Lesnaya~"), cyr("~Familiya Lesnaya~, ~imya Anna~"), cyr("~Lesnaya~ (~Dubova~) ~Anna~"), cyr("~Lesnaya po imeni Anna~"),
                     cyr("~Anna~, ~ona zhe Lesnaya~")):
            self.assertTrue(self.hidden(cyr("~Anna Petrovna Lesnaya~"), text), text)
        for text in (cyr("~Anna Dubova~"), cyr("~Dubovoj Anne~")):
            self.assertTrue(self.hidden(cyr("~Anna Petrovna Lesnaya~"), text, cyr("~Anna Dubova~,")), text)
            self.assertTrue(self.hidden(cyr("~Anna Petrovna Lesnaya~"), text, cyr(",~Anna Lesnaya~; ~Anna Dubova~")), text)
        for name, text in ((cyr("~Anna Petrovna Zelyonaya~"), cyr("~Anna Petrovna Zelenaya~")), (cyr("~Anna Zelenaya~"), cyr("~Anny Zelyonoj~")),
                           (cyr("~Pavel Zayats~"), cyr("~Pavlu Zajtsu~")), (cyr("~Lev Il^ich Dub~"), cyr("~L^va Duba~")), (cyr("~Lyubov^ Lesnaya~"), cyr("~Lyubvi Lesnoj~")),
                           (cyr("~Lesnoj Il^ya Petrovich~"), cyr("~Il^yoj Lesnym~")), ("Lily Living", "**Lily** Living"), ("Lily Living", "> to Lily\n> Living"),
                           ("Lily Living", "Li\u00adly Living"), ("Lily Living", "Living, Lily"), ("Lily Living", "Lily Rose Living's house"), ("Lily Living", "Lily Mary Jane Living"),
                           ("Lily Living", "Lily's and Living"), ("Lily Living", "Lily, who is now called Living"),
                           ("Rose O'Neil", "Rose ONeil"), ("Rose ONeil", "Rose O’Neil's")):
            self.assertTrue(self.hidden(name, text), (name, text))

    def test_somebody_without_a_name_hides_no_words(self):
        """Found in the first trial with Claude Cowork: the card of the one who tells made every "the" a hidden name."""
        for label in ("The person who tells", "? The one who tells", "La persona que cuenta", "Mother of Olga (name not told)"):
            self.assertEqual(set(), names.name_pairs(label), label)
            text = self.page(f"P-1,{label},living,\nP-2,Walter Oak,deceased,1901\n", claims="C-1,fact: he was the best miner of la mina,P-2,,unresolved\n")
            self.assertIn("he was the best miner of la mina", text)
        self.assertEqual({("anna", "")}, names.name_pairs("Anna"))

    def test_a_hidden_name_in_an_address_a_register_or_another_order(self):
        for name, text in (("Gertrude Anne Abramovich", "Gertrude Abramovich"), ("Gertrude Anne Abramovich", "Abramovich Gertrude Anne"),
                           (cyr("~Mariya Anna Yankovich~"), cyr("~Mariya Yankovich~")), ("Gertrude Vance", "write to vance.gertrude@example.com"),
                           ("Gertrude Vance", "see example.com/u/vance.gertrude"), ("Gertrude Vance", "gertrudevance@example.com"),
                           ("Gertrude Vance", "by @GertrudeVance"), ("Gertrude Anne Vance", "gertrudeannevance90@example.com"),
                           ("Gertrude Vance", "Gertrude; Vance"), ("Gertrude Vance", "Gertrude! Vance"), ("Gertrude Vance", "Ger**trude** Van*ce*"),
                           ("Gertrude Vance", "Vance, Mrs Gertrude"), ("Una O'Brien", "Una O\u2018Brien"), (cyr("~Lesnaya Anna~"), cyr("~Anna Mariya Lesnaya~")),
                           ("Gertrude Vance", "see person P 2"), ("Gertrude Vance", "see P.2"), ("Gertrude Vance", "see P 0002"), ("Gertrude Vance", "see P0002")):
            self.assertTrue(self.hidden(name, text), (name, text))
        self.assertTrue(self.hidden("X1", "Gertrude Anne Vance", '"Vance, Gertrude"'))

    def test_a_photograph_says_nothing_but_the_picture(self):
        exif = b"Exif\0\0II*\0\x08\0\0\0\x01\0\x12\x01\x03\0\x01\0\0\0\x06\0\0\0\0\0\0\0" + b"Gertrude Vance"
        part = lambda kind, body: b"\xff" + kind + (len(body) + 2).to_bytes(2, "big") + body
        rest = part(b"\xdb", b"table") + b"\xff\xda\0\x02scan\xff\xd9"
        clean = bare(b"\xff\xd8" + part(b"\xe0", b"JFIF") + part(b"\xe1", exif) + part(b"\xfe", b"by Gertrude Vance") + rest + b"trailer Gertrude Vance")
        self.assertNotIn(b"Gertrude", clean)
        self.assertTrue(clean.endswith(rest) and b"JFIF" in clean and b"\x01\x12\0\x03\0\0\0\x01\0\x06" in clean)
        chunk = lambda kind, body: len(body).to_bytes(4, "big") + kind + body + b"csum"
        png = [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", b"x"), chunk(b"tEXt", b"Gertrude Vance"), chunk(b"IEND", b"")]
        self.assertEqual(bare(b"".join(png)), png[0] + png[1] + png[3])

    def test_what_only_resembles_a_hidden_name_stays(self):
        for name, text, variants in ((cyr("~Lesnoj Pyotr Ivanovich~"), cyr("~Lesnoj Sergej Ivanovich~"), ""), (cyr("~Pyotr Ivanovich Lesnoj~"), cyr("~Sergej Ivanovich Lesnoj~"), ""),
                                     ("Gertrude Vance", "Arthur Stone and Mabel Stone", "nee Stone"), ("Ann Lee", "planned sleeves", ""),
                                     ("Gertrude Vance", "see p. 2 of the book", ""), ("Gertrude Vance", "George Vance. Gertrude Stone", "")):
            self.assertFalse(self.hidden(name, text, variants), (name, text))

    def test_other_people_are_not_taken_for_the_hidden_one(self):
        for text in (cyr("~Anton Lesnoj~"), cyr("~Mariya Petrovna Lesnaya~"), cyr("~Anna Petrova~"), cyr("~Anna zhila u reki~. ~Lesnaya doroga vela v selo~"),
                     cyr("~Pyotr Lesnoj~. ~Anna Dubova~"), cyr("~Petr Lesnoj i Anna Dubova~"), cyr("~Anna Dubova~, ~Pyotr Lesnoj~"), cyr("~Anna Dubova~, ~Mariya i Pyotr Lesnoj~")):
            self.assertFalse(self.hidden(cyr("~Anna Petrovna Lesnaya~"), text), text)
        self.assertFalse(self.hidden(cyr("~Nikolaj Ivanov~"), cyr("~Nikolaj Ivanovich Dub~")))

    def test_split_link_and_word_inside_a_story(self):
        for text in ("[Lily](https://example.org/a/very/long/address) Living", "Li**ly** Living", "Anna<!-- x --> is Lily<!-- y --> Living"):
            (self.dir / "stories" / "P-1.md").write_text(text, encoding="utf-8")
            self.assertEqual(self.case("P-1,Old Oak,deceased,1900\nP-2,Lily Living,living,\n").stories, {}, text)

    def test_finished_page_is_checked_and_not_written(self):
        living = "P-2,Lily Living,living,1990\n"
        for people in ("P-1,Old Oak father of Lily Living,deceased,1900\n", "P-1,Old Oak,deceased,before Lily Living\n",
                       "Lily-Living,Old Oak,deceased,1900\n", "Lily_Living,Old Oak,deceased,1900\n"):
            with self.assertRaisesRegex(ValueError, r"nothing was written: \d+ places(.|\n)*#p-"):
                self.page(people + living)
            out = self.dir / "refused.html"
            code, said = self.run_main("--case-dir", str(self.dir), "--out", str(out))
            self.assertEqual((code, out.exists()), (2, False), said)
        with self.assertRaisesRegex(ValueError, "#title"):
            book.Book(self.case("P-1,Old Oak,deceased,1900\n" + living), title="For Lily Living").html()
        text = self.page("P-1,Old Oak,deceased,1900\n" + living, "", "Lily-Living,Paper,,letter,1950,P-1,x\n",
                         "C-1,Words,P-1,,by Lily Living\n")
        self.assertNotIn("Lily", text)

    def test_deceased_namesake_needs_an_explicit_option(self):
        people = cyr("P-1,~Anna Lesnaya~,deceased,1900\nP-2,~Anna Lesnaya~,living,1990\nP-3,~Pyotr Dub~,living,1980\n")
        papers = cyr("A-1,~Pis^mo~,,letter,1950,P-1,~Pis^mo Anny Lesnoj~\nA-2,~Zapiska~,,letter,1950,P-1,~Ot Petra Duba~\n")
        with self.assertRaisesRegex(ValueError, cyr("#p-P-1: ~Anna Lesnaya~(.|\n)*--namesake")):
            self.page(people, "", papers)
        case = self.case(people, "", papers, namesakes=["P-1"])
        text = book.Book(case).html()
        self.assertIn(cyr("~Pis^mo Anny Lesnoj~"), text)
        self.assertNotIn(cyr("~Duba~"), text)
        self.assertTrue(any("allowed" in note for note in case.notes))
        with self.assertRaisesRegex(ValueError, "no such person"):
            self.case(people, namesakes=["P-2"])

    def test_living_people_need_an_explicit_option_and_a_warning(self):
        text = self.page("P-2,Lily Living,living,1990\n", include_living=True)
        self.assertIn("Lily Living", text)
        self.assertIn("Private copy", text)
        with self.assertRaisesRegex(ValueError, "nobody to show"):
            self.case("P-2,Lily Living,living,1990\n")

    def test_text_from_tables_and_stories_cannot_become_code(self):
        bad = "<img src=x onerror=alert(1)></script><script>alert(2)</script>"
        (self.dir / "stories" / "P-1.md").write_text(
            f"# {bad}\n\n{bad} [go](javascript:alert(3)) [me](P-1)\n\n<!-- private remark -->\n\n- *one*", encoding="utf-8")
        text = self.page(f"P-1,{bad},deceased,{bad}\n", "", f"A-1,{bad},,{bad},{bad},P-1,{bad}\n", f"C-1,{bad},P-1,A-1,{bad}\n")
        self.assertNotIn("<img", text)
        self.assertEqual(text.count("<script"), 2)
        self.assertNotIn("javascript:", text)
        self.assertNotIn("private remark", text)
        self.assertIn('<a href="#p-P-1">me</a>', text)
        self.assertIn("<em>one</em>", text)

    def test_pictures_follow_their_documents(self):
        folder = self.dir / "documents"
        folder.mkdir()
        svg = '<svg xmlns="http://www.w3.org/2000/svg"><text>{}</text></svg>'
        for name, text in (("A-1", "Plain"), ("A-2", "Hidden record"), ("A-3", "<tspan>Lily</tspan> <tspan>Living</tspan>"),
                           ("A-4", '<title lang="Lily Living"/>'), ("A-9", "Nobody knows")):
            (folder / f"{name}.svg").write_text(svg.format(text), encoding="utf-8")
        (folder / "A-5.png").write_bytes(b"\x89PNG picture")
        (folder / "A-6.jpg").write_bytes(b"<script>")
        (folder / "notes.txt").write_text("private", encoding="utf-8")
        papers = "".join(f"A-{n},Paper {n},,letter,1950,{'P-2' if n == 2 else 'P-1'},x\n" for n in range(1, 7))
        case = self.case("P-1,Old Oak,deceased,1900\nP-2,Lily Living,living,1990\n", "", papers)
        self.assertEqual(sorted(case.pictures), ["A-1", "A-5"])
        text = book.Book(case).html()
        self.assertEqual(text.count("<img "), 2)
        self.assertIn('alt="Paper 5"', text)

    def test_drawings_that_hide_a_name(self):
        folder = self.dir / "documents"
        folder.mkdir()
        svg = '<svg xmlns="http://www.w3.org/2000/svg">{}</svg>'
        for n, text in enumerate((cyr("<text>~Familiya~: ~Lesnaya~</text>\n<text>~Imya~: ~Anna~</text>"), cyr("<text>~An~<tspan>~na~</tspan> ~Lesnaya~</text>"),
                                  cyr("<text>~A~</text><text>~n~</text><text>~n~</text><text>~a~</text> <text>~Lesnaya~</text>"),
                                  cyr("<text>~An~<tspan>~na~</tspan></text><text>~Les~<tspan>~naya~</tspan></text>")), 1):
            (folder / f"A-{n}.svg").write_text(svg.format(text), encoding="utf-8")
        (folder / "A-7.svg").write_bytes(svg.format(cyr("<text>~Anna Lesnaya~</text>")).encode("cp1251"))
        (folder / "A-5.svg").write_text(cyr('<!DOCTYPE svg [<!ENTITY x "~Anna~">]>') + svg.format(cyr("<text>&x; ~Lesnaya~</text>")), encoding="utf-8")
        (folder / "A-6.svg").write_text(svg.format(cyr("<text>~Pyotr Dub~</text>")), encoding="utf-8")
        papers = "".join(f"A-{n},Paper {n},,letter,1950,P-1,x\n" for n in range(1, 8))
        case = self.case(cyr("P-1,~Pyotr Dub~,deceased,1900\nP-2,~Anna Petrovna Lesnaya~,living,1990\n"), "", papers)
        self.assertEqual(sorted(case.pictures), ["A-6"])

    def test_a_name_is_found_however_the_drawing_divides_it(self):
        for text in (cyr("<text><tspan>~Anna~</tspan><tspan>~Les~</tspan><tspan>~naya~</tspan></text>"),
                     cyr("<text>~Anna~</text><text>~Les~</text><text>~naya~</text>"),
                     "".join(f"<text>{letter}</text>" for letter in cyr("~AnnaLesnaya~")),
                     cyr("<text>~Anna~</text ><text>~Les~\n~naya~</text>"), cyr("<text>~An~<!-- x -->~na Les~<!-- > -->~naya~</text>"),
                     cyr("<text><![CDATA[~Anna~]]></text><text><![CDATA[~Lesnaya~]]></text>")):
            with self.subTest(text):
                self.assertTrue(names.spelled_out(text, names.name_pairs(cyr("~Anna Petrovna Lesnaya~"))))
        self.assertFalse(names.spelled_out(cyr("<text>~Pyotr Dub~</text>"), names.name_pairs(cyr("~Anna Petrovna Lesnaya~"))))

    def test_file_paths_are_not_printed(self):
        text = self.page("P-1,Old Oak,deceased,1900\n", "", "A-1,Paper,private-scans/scan.jpg,letter,1950,P-1,Text\n")
        self.assertNotIn("private-scans", text)

    def test_link_words(self):
        people = "".join(f"P-{n},Person {n},deceased,19{n}0\n" for n in range(1, 6))
        case = self.case(people, "R-1,P-1,parent-of,P-2,,corroborated\nR-2,P-1,parent-of,P-2,,contradicted\n"
                                 "R-3,P-3,parent-of,P-2,adoptive,corroborated\nR-4,P-4,parent-of,P-2,,contradicted\n"
                                 "R-5,P-2,spouse,P-5,,surely\nR-6,P-1,son-of,P-5,,corroborated\n")
        self.assertTrue(case.links["parent-of", "P-1", "P-2"]["open"])
        link = case.links["parent-of", "P-3", "P-2"]
        self.assertEqual((link["open"], link["role"]), (False, "adoptive"))
        self.assertTrue(case.links["spouse-of", "P-2", "P-5"]["open"])
        self.assertEqual(len(case.links), 3)
        self.assertIn("(adoptive)", book.Book(case).html())

    def test_timeline_is_ordered_and_keeps_undated_records(self):
        book_ = book.Book(self.case("P-1,Old Oak,deceased,about 1900\n", "",
                                    "A-1,Late,,letter,1950-02-01,P-1,x\nA-2,Early,,letter,1950-01-05,P-1,x\nA-3,Undated,,letter,,P-1,x\n"))
        self.assertEqual([year for year, _, _ in book_.events()], [1900, 1950, 1950, None])
        self.assertLess(book_.timeline().index("Early"), book_.timeline().index("Late"))
        self.assertIn("Without a year", book_.timeline())

    def test_bad_input_and_other_files_are_refused(self):
        with self.assertRaisesRegex(ValueError, "repeated"):
            self.case("P-1,A,deceased,\nP-1,B,deceased,\n")
        with self.assertRaisesRegex(ValueError, "may hold only"):
            self.case("../x,A,deceased,\n")
        other = self.dir / "mine.html"
        other.write_text("my own page", encoding="utf-8")
        code, _ = self.run_main("--case-dir", str(EXAMPLE), "--out", str(other))
        self.assertEqual((code, other.read_text(encoding="utf-8")), (2, "my own page"))
        self.assertEqual(self.run_main("--case-dir", str(self.dir / "none"), "--out", str(self.dir / "b.html"))[0], 2)

    @unittest.skipUnless(shutil.which("node") and not subprocess.run(["node", "--version"], capture_output=True).returncode, "a working node is needed to run the reader's path")
    def test_path_from_the_reader(self):
        # G is a parent of A and B; X is possibly a parent of G; S is the spouse of B; Z stands alone.
        edges = {"A": [["G", "u", 0]], "B": [["G", "u", 0], ["S", "s", 0]], "G": [["A", "d", 0], ["B", "d", 0], ["X", "u", 1]],
                 "S": [["B", "s", 0]], "X": [["G", "d", 1]], "Z": []}
        asks = [("A", 0, "A"), ("A", 1, "A"), ("A", 1, "X"), ("G", 0, "A"), ("A", 1, "B"), ("A", 0, "S"), ("A", 0, "Z")]
        code = book.SCRIPT + f"console.log(JSON.stringify({json.dumps(asks)}.map(a=>relate({json.dumps(edges)},...a))))"
        got = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)
        self.assertIsNone(got.pop())
        self.assertEqual([(r["kind"], r["steps"], r["unsure"]) for r in got],
                         [("self", 0, False), ("anc", 1, False), ("anc", 3, True), ("desc", 1, False),
                          ("common", 3, False), ("family", 3, False)])
        self.assertEqual(got[4]["turn"], "G")


if __name__ == "__main__":
    unittest.main()
