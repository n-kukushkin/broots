"""One family in several places: nothing is passed over in silence, no writer is lost, no book hides a contradiction."""
import contextlib
import io
import multiprocessing
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from broots import book, family, textio, together, tree

FAMILY = """# Family record

## People
### P-1 Ada Oak
- living: no
- born: 1901 [S-1]
- parent: P-2 [S-1]
### P-2 Leon Oak
- living: no
- born: 1860 [S-1]
## Sources
### S-1 Local note
- kind: document
"""
GED = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Ada /Oak/
1 BIRT
2 DATE 1901
1 DEAT Y
1 FAMC @F1@
0 @I2@ INDI
1 NAME Leon /Oak/
1 BIRT
2 DATE 1860
1 DEAT Y
1 FAMS @F1@
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
0 TRLR
"""


def add_person(folder, name, gate, answers):
    """One of two editors who both read the tables before either writes."""
    one = tree.Tree.load(folder)
    before = one.snapshot()
    one.new_person(name)
    gate.wait()
    try:
        one.save(name, before)
        answers.put("saved")
    except ValueError as error:
        answers.put(str(error))


class Place(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)
        (self.folder / "family.md").write_text(FAMILY, encoding="utf-8")
        (self.folder / "one.ged").write_text(GED, encoding="utf-8")
        self.run_on(tree.main, "--tree", self.folder / "tree", "import", self.folder / "one.ged")

    def run_on(self, program, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = program(list(map(str, args)))
        return code, out.getvalue()

    def reject(self):
        self.assertEqual(0, self.run_on(tree.main, "--tree", self.folder / "tree", "set", "P-2 P-1", "--status", "contradicted", "--why", "two namesakes")[0])

    def check(self):
        return self.run_on(family.main, self.folder / "family.md")

    def book(self, *more, registers=False):
        return self.run_on(book.main, *(["--case-dir", self.folder] if registers else ["--family", self.folder / "family.md"]), "--out", self.folder / "book.html", *more)


class BookTest(Place):
    def test_a_book_is_not_built_from_a_folder_that_contradicts_itself(self):
        self.assertEqual(0, self.book()[0])
        first = (self.folder / "book.html").read_text(encoding="utf-8")
        self.reject()
        code, said = self.book()
        self.assertEqual(2, code)
        self.assertIn("P-2 Leon Oak as a parent of P-1 Ada Oak was rejected in the tree and still stands in family.md", said)
        self.assertEqual(first, (self.folder / "book.html").read_text(encoding="utf-8"))
        self.assertEqual(0, self.book("--draft")[0])
        self.assertIn("Draft, not for sharing", (self.folder / "book.html").read_text(encoding="utf-8"))
        text = (self.folder / "family.md").read_text(encoding="utf-8")
        (self.folder / "family.md").write_text(text.replace("- parent: P-2 [S-1]\n", ""), encoding="utf-8")
        self.assertEqual(0, self.book()[0])
        page = (self.folder / "book.html").read_text(encoding="utf-8")
        self.assertNotIn("Draft, not for sharing", page)
        self.assertNotIn("<dt>Parents</dt>", page)

    def test_the_same_for_a_book_from_registers(self):
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,deceased\nP-2,Leon Oak,deceased\n", encoding="utf-8")
        (self.folder / "relationship-register.csv").write_text("relationship_id,person_a_id,relationship_type,person_b_id,status,supporting_artifact_ids\nR-1,P-2,parent-of,P-1,single-source,S-1\n", encoding="utf-8")
        self.assertEqual(0, self.book(registers=True)[0])
        self.reject()
        self.assertIn("still stands in the registers", self.book(registers=True)[1])

    def test_nobody_who_may_live_gets_into_a_draft(self):
        path = self.folder / "tree" / "facts.csv"
        path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,living\n", encoding="utf-8")
        self.assertIn("P-1 are living in one place and dead in the other", self.book("--draft")[1])
        self.assertFalse((self.folder / "book.html").exists())

    def test_somebody_who_lives_only_in_another_place_is_not_named(self):
        (self.folder / "stories").mkdir()
        (self.folder / "stories" / "n.md").write_text("# Our home\n- kind: story\n---\nNora Pine lives here.\n", encoding="utf-8")
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-3,Nora Pine,living\n", encoding="utf-8")
        for more in ((), ("--draft",)):
            self.book(*more)
            page = self.folder / "book.html"
            self.assertNotIn("Nora", page.read_text(encoding="utf-8") if page.exists() else "")
        text = (self.folder / "family.md").read_text(encoding="utf-8")  # hidden here under another surname
        (self.folder / "family.md").write_text(text.replace("## Sources", "### P-3 Nora Oak\n- living: yes\n## Sources"), encoding="utf-8")
        for more in ((), ("--draft",)):
            self.book(*more)
            self.assertNotIn("Pine", page.read_text(encoding="utf-8") if page.exists() else "")
        (self.folder / "family.md").write_text(text, encoding="utf-8")
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status,normalized_name_variants\nP-3,Nora Oak,living,Nora Pine\n", encoding="utf-8")
        self.book()
        self.assertNotIn("Pine", page.read_text(encoding="utf-8") if page.exists() else "")

    def test_neither_private_copy_nor_another_name_gets_around_it(self):
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,living\n", encoding="utf-8")
        self.assertIn("a draft never shows", self.book("--draft", "--include-living")[1])
        copy = self.folder / "copy.md"
        copy.write_bytes((self.folder / "family.md").read_bytes())
        code, said = self.run_on(book.main, "--family", copy, "--out", self.folder / "book.html")
        self.assertEqual(2, code)
        self.assertIn("contradicts itself", said)
        self.assertFalse((self.folder / "book.html").exists())
        (self.folder / "person-register.csv").unlink()
        self.assertEqual(0, self.run_on(book.main, "--family", copy, "--out", self.folder / "book.html")[0])
        self.assertIn("broots-revision", (self.folder / "book.html").read_text(encoding="utf-8"))

    def test_an_old_book_is_known_by_its_revision(self):
        self.book()
        self.assertNotIn("earlier state", self.check()[1])
        self.run_on(tree.main, "--tree", self.folder / "tree", "set", "P-2 P-1", "--status", "hypothesis", "--why", "to be looked at")
        self.assertIn("book.html was built from an earlier state of the family", self.check()[1])


class PlacesTest(Place):
    def test_three_places_are_all_compared(self):
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Colette River,deceased\n", encoding="utf-8")
        code, said = self.check()
        self.assertEqual(1, code)
        self.assertIn("P-1 is Ada Oak in family.md and Colette River in the registers", said)
        self.assertIn("P-1 is Ada Oak in the tree and Colette River in the registers", said)
        self.assertIn("compared: family.md, the tree, the registers", said)

    def test_a_place_that_cannot_be_read_is_no_agreement(self):
        cases = (("person-register.csv", "person_id,preferred_label\nP-1,Ada Oak\nP-1,Ada Oak\n", "P-1 is repeated"), ("relationship-register.csv", "relationship_id\nR-1\n", "person-register.csv not found"))
        for name, text, why in cases:
            with self.subTest(name):
                (self.folder / name).write_text(text, encoding="utf-8")
                seen = together.view(self.folder)
                self.assertIn(why, seen.invalid["the registers"])
                self.assertEqual(["family.md", "the tree"], list(seen.places))
                self.assertEqual(1, self.check()[0])
                (self.folder / name).unlink()
        self.assertEqual((["the registers"], {}), (together.view(self.folder).missing, together.view(self.folder).invalid))
        (self.folder / "tree" / "people.csv").unlink()
        self.assertIn("the tree", together.view(self.folder).invalid)

    def test_a_common_family_name_does_not_make_one_person(self):
        for name, asked in (("Nora Oak", True), ("Ada Oak", False), ("Adah Oak", False), ("A. Oak", False), ("Ada Reed", False), ("? Mother of Leon", False), ("\u0410\u0434\u0430 \u041e\u0443\u043a", True)):
            with self.subTest(name):
                (self.folder / "family.md").write_text(FAMILY.replace("Ada Oak", name), encoding="utf-8")
                code, said = self.check()
                self.assertEqual((0, asked), (code, "Is it one person?" in said), said)
        (self.folder / "family.md").write_text(FAMILY.replace("### P-1 Ada Oak\n", "### P-1 Nora Oak\n- written as: Ada Oak\n"), encoding="utf-8")
        self.assertNotIn("Is it one person?", self.check()[1])

    def test_a_rejected_adoption_is_not_a_rejected_birth(self):
        rows = "relationship_id,person_a_id,relationship_type,person_b_id,status,biological_legal_household\nR-1,P-2,parent-of,P-1,contradicted,{}\n"
        (self.folder / "person-register.csv").write_text("person_id,preferred_label,living_status\nP-1,Ada Oak,deceased\nP-2,Leon Oak,deceased\n", encoding="utf-8")
        for role, conflict in (("adoptive", False), ("biological", True), ("", True)):
            with self.subTest(role):
                (self.folder / "relationship-register.csv").write_text(rows.format(role), encoding="utf-8")
                self.assertEqual(conflict, any("rejected in the registers" in one for one in together.look(self.folder)[0]))

    def test_the_revision_is_of_what_is_written(self):
        first = together.revision(self.folder)
        os.utime(self.folder / "family.md", (1, 1))
        self.assertEqual(first, together.revision(self.folder))
        self.reject()
        self.assertNotEqual(first, together.revision(self.folder))


class WritersTest(Place):
    def test_the_second_of_two_writers_is_refused(self):
        folder = self.folder / "tree"
        first, second = tree.Tree.load(folder), tree.Tree.load(folder)
        before, late = first.snapshot(), second.snapshot()
        first.new_person("Toni /Dale/")
        second.new_person("Luca /Elm/")
        first.save("first", before)
        there = {path.name: path.read_bytes() for path in folder.iterdir() if path.is_file()}
        with self.assertRaisesRegex(ValueError, "changed by somebody else"):
            second.save("second", late)
        self.assertEqual(there, {path.name: path.read_bytes() for path in folder.iterdir() if path.is_file()})
        self.assertEqual(3, len(tree.Tree.load(folder).people))
        before = first.snapshot()  # who wrote last may go on
        first.new_person("Luca /Elm/")
        first.save("again", before)
        self.assertEqual(0, self.run_on(tree.main, "--tree", folder, "undo")[0])
        self.assertEqual(3, len(tree.Tree.load(folder).people))

    def test_many_processes_at_once(self):
        context = multiprocessing.get_context("spawn")
        gate, answers = context.Barrier(4), context.Queue()
        crowd = [context.Process(target=add_person, args=(str(self.folder / "tree"), f"Guest{n} /Elm/", gate, answers)) for n in range(4)]
        for one in crowd:
            one.start()
        said = [answers.get(timeout=30) for _ in crowd]
        for one in crowd:
            one.join()
        self.assertEqual(1, said.count("saved"), said)
        self.assertEqual(3, len(tree.Tree.load(self.folder / "tree").people))

    def test_a_write_that_fails_half_way(self):
        folder = self.folder / "tree"
        one = tree.Tree.load(folder)
        before = one.snapshot()
        one.new_person("Toni /Dale/")
        real, calls = os.replace, []

        def broken(*args):
            calls.append(args)
            if len(calls) == 3:
                raise OSError("the disk is full")
            return real(*args)
        with mock.patch("os.replace", broken), self.assertRaises(OSError):
            one.save("first", before)
        self.assertEqual(2, len(tree.Tree.load(folder).people))
        one.save("second try", before)
        self.assertEqual(3, len(tree.Tree.load(folder).people))

    def test_a_lock_that_nobody_lets_go(self):
        said = []

        def other():
            try:
                with textio.alone(self.folder, seconds=0.1):
                    said.append("in")
            except ValueError as error:
                said.append(str(error))
        with textio.alone(self.folder), textio.alone(self.folder):  # a program does not wait for itself
            one = threading.Thread(target=other)
            one.start()
            one.join()
        self.assertIn("another program is writing", said[0])
        with textio.alone(self.folder, seconds=0.1):
            pass


if __name__ == "__main__":
    unittest.main()
