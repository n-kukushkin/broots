import contextlib
import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from broots import revisit
from letters import cyr

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "old-archive"


class RevisitTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, name, text, encoding="utf-8"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode(encoding))

    def places(self, *words, **options):
        report = revisit.revisit(str(self.root), words, **options)
        return [(hit["file"], hit["line"]) for hit in report["found"]]

    def test_stem_matches_endings_but_not_the_middle_of_a_word(self):
        self.put("a.txt", cyr("~Vetrova zhila tut~\n~Povetrov ne tot~\n"))
        self.assertEqual(self.places(cyr("~Vetrov~")), [("a.txt", 1)])

    def test_old_spelling_yo_and_other_encodings(self):
        self.put("old.txt", cyr("~derevnya Bieloozerka~, ~krest^yanin# Semyonov#~\n"))
        self.put("win.txt", cyr("~iz Beloozerki~\n"), "cp1251")
        self.assertEqual(self.places(cyr("~Beloozerk~")), [("old.txt", 1), ("win.txt", 1)])
        self.assertEqual(self.places(cyr("~Semenov~")), [("old.txt", 1)])

    def test_a_file_that_cannot_be_read_is_named_and_the_search_goes_on(self):
        path = self.root / "a.docx"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as packed:
            packed.writestr("word/document.xml", cyr("<w:p>~Vetrova~</w:p>") * 500)
        data = bytearray(path.read_bytes())
        data[50:60] = b"\xff" * 10
        path.write_bytes(data)
        self.put("b.rtf", "{\\rtf1 \\'c2\\'e5}")
        self.put("c.txt", cyr("~Vetrov~"))
        report = revisit.revisit(str(self.root), [cyr("~Vetrov~")])
        self.assertEqual([hit["file"] for hit in report["found"]], ["c.txt"])
        self.assertEqual([one["file"] for one in report["not_searched"]], ["a.docx", "b.rtf"])

    def test_words_divided_by_the_file_format(self):
        self.put("a.ged", cyr("0 HEAD\n1 CHAR UTF-8\n0 @I1@ INDI\n1 NAME ~Anna~ /~Vetrova~/\n1 NOTE ~sem^ya Vet~\n2 CONC ~rovykh~\n0 TRLR\n"))
        self.put("b.html", cyr("<p>~Vet~<b>~rov~</b> ~i~ &#1042;~etrov~</p>"))
        self.put("c.json", cyr('"\\u0412~etrov~"'))
        self.assertEqual(self.places(cyr("~Vetrov~")), [("a.ged", 4), ("a.ged", 5), ("b.html", 1), ("c.json", 1)])
        self.assertEqual(self.places(cyr("~Anna Vetrova~")), [("a.ged", 4)])

    def test_word_and_phrase_carried_over_a_line(self):
        self.put("a.txt", cyr("~rodom iz Beloozer~-\n~ki~\n~selo Malye~\n~Klyuchi~\n"))
        self.assertEqual(self.places(cyr("~Beloozerki~")), [("a.txt", 1)])
        self.assertEqual(self.places(cyr("~Malye Klyuchi~")), [("a.txt", 3)])

    def test_long_line_keeps_the_match_visible(self):
        self.put("a.txt", "word " * 100 + "Lipki " + "word " * 100)
        text = revisit.revisit(str(self.root), ["Lipki"])["found"][0]["text"]
        self.assertIn("Lipki", text)
        self.assertLessEqual(len(text), 160)

    def test_tables_and_trees_name_the_record(self):
        self.put("case/people.csv", 'person_id,places\nP-7,"Orlovo\nand Lipki"\n')
        self.put("tree.ged", "0 HEAD\n0 @I3@ INDI\n1 BIRT\n2 PLAC Lipki\n0 TRLR\n")
        report = revisit.revisit(str(self.root), ["Lipki"])
        self.assertEqual([hit["place"] for hit in report["found"]], ["P-7 places", "@I3@"])

    def test_documents_and_markup(self):
        with zipfile.ZipFile(self.root / "letter.docx", "w") as packed:
            packed.writestr("word/document.xml", "<w:p><w:t>Lip</w:t><w:t>ki</w:t></w:p>")
        self.put("page.html", "<p class='Orlovo'>\n<b>Lipki</b></p>\n")
        self.assertEqual(self.places("Lipki"), [("letter.docx", 1), ("page.html", 2)])
        self.assertEqual(self.places("Orlovo"), [])

    def test_withdrawn_value_is_matched_whole_and_marked_lines_are_apart(self):
        self.put("notes.txt", "born 1898\nsince 18980 roubles\n1898 was withdrawn\n")
        self.put("claims.csv", "claim_id,claim_text,status\nC-1,born 1898,contradicted\n")
        report = revisit.revisit(str(self.root), ["1898"], withdrawn=True)
        self.assertEqual([(h["file"], h["line"]) for h in report["found"]], [("notes.txt", 1)])
        self.assertEqual(len(report["already_marked"]), 2)

    def test_two_rows_of_a_table_are_never_one_phrase(self):
        self.put("one.csv", "name\nMary\nStone\n")
        self.put("two.csv", 'id,name,note\nP-1,Mary,\nP-1,Stone,\nP-2,"Mary\nStone",a widow\n')
        for near in ((), ["Mary"]):
            with self.subTest(near):
                self.assertEqual(self.places("Mary Stone", near=near), [("two.csv", 4)])
        self.assertEqual(self.places("Mary Stone", near=["widow"]), [("two.csv", 4)])

    def test_only_near_other_words_and_the_rest_is_counted(self):
        self.put("notes.txt", "Mary Stone, a widow\n\na stone house\n\nStone\nof the mill,\nborn 1835\n\nStone\n1\n2\n3\nMary\n\nStone\n\nMary\n\nStone and Ma-\nry\n\nStone 18351\n")
        self.put("people.csv", "id,name,note\nP-1,Stone,Mary\nP-2,Stone,Ann\nP-3,Mary,\n")
        self.put("one.csv", "name\nStone\nMary\n")
        self.put("tree.ged", "0 HEAD\n0 @I1@ INDI\n1 NAME Ann /Stone/\n1 BIRT\n2 DATE 1835\n0 @I2@ INDI\n1 NAME Eve /Stone/\n0 @I3@ INDI\n1 NAME Mary /Reed/\n0 TRLR\n")
        report = revisit.revisit(str(self.root), ["Stone"], withdrawn=True, near=["Mary", "1835"])
        self.assertEqual([(hit["file"], hit["line"]) for hit in report["found"]], [("notes.txt", 1), ("notes.txt", 5), ("notes.txt", 19), ("people.csv", 2), ("tree.ged", 3)])
        self.assertEqual([(hit["file"], hit["line"]) for hit in report["none_near"]],
                         [("notes.txt", 3), ("notes.txt", 9), ("notes.txt", 15), ("notes.txt", 22), ("one.csv", 2), ("people.csv", 3), ("tree.ged", 7)])
        self.assertIn("none of these stands near: Mary, 1835: 7 in 4 texts", revisit.render(report))
        self.assertEqual(revisit.revisit(str(self.root), ["Stone"], withdrawn=True)["none_near"], [])

    def test_what_was_not_read_is_reported_and_nothing_changes(self):
        self.put("scan.jpg", "Lipki")
        self.put("broken.docx", "not a zip")
        self.put(".claude/skill.md", "Lipki")
        before = sorted((p, os.stat(p).st_mtime_ns) for p in self.root.rglob("*"))
        report = revisit.revisit(str(self.root), ["Lipki"])
        self.assertEqual(report["found"], [])
        self.assertEqual([one["file"] for one in report["not_searched"]], ["broken.docx", "scan.jpg"])
        self.assertEqual(before, sorted((p, os.stat(p).st_mtime_ns) for p in self.root.rglob("*")))

    def test_example_archive(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(revisit.main([str(EXAMPLE), "Prokof"]), 0)
        for name in ("tree.ged", "notes.txt", "aunt Vera 1998.txt"):
            self.assertIn(name, out.getvalue())

    def test_bad_input(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(revisit.main([str(self.root), "a"]), 2)
            self.assertEqual(revisit.main([str(self.root / "none"), "Lipki"]), 2)


if __name__ == "__main__":
    unittest.main()
