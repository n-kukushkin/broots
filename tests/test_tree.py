"""The tree and GEDCOM. Every family here is invented, and the files are broken on purpose the way real programs break them."""
import contextlib
import csv
import io
import os
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from broots import book, family, gedcom, impact, tree

OAK = """0 HEAD
1 SOUR TestTree
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 _UPD 1 JAN 2020
1 NAME Ada /Oak/
2 SOUR @S1@
3 PAGE leaf 4
1 SEX F
1 BIRT
2 DATE 12 MAY 1901
2 PLAC Little Bay
2 _WEIRD kept
1 DEAT Y
1 FAMC @F1@
0 @I2@ INDI
1 NAME Ben /Oak/
1 SEX M
1 DEAT
2 DATE 1950
1 FAMS @F1@
0 @I3@ INDI
1 NAME Cora /Reed/
1 SEX F
1 FAMS @F1@
0 @F1@ FAM
1 HUSB @I2@
1 WIFE @I3@
1 CHIL @I1@
1 MARR
2 PLAC Little Bay
2 DATE 1899
0 @S1@ SOUR
1 TITL Parish book
0 TRLR
"""


def packed(data, noise=()):
    return sorted((node.xref, node.tag, node.value, gedcom.Node("", "", [kid for kid in node.kids if kid.tag not in noise]).pack()) for node in gedcom.read(data)[0])


class Reading(unittest.TestCase):
    def test_there_and_back(self):
        self.assertEqual(gedcom.write(gedcom.read(OAK.encode())[0]).decode(), OAK)

    def test_a_letter_cut_in_two_and_lines_without_a_level(self):
        letter = "\u00e9".encode()
        note = b"0 HEAD\n0 @I1@ INDI\n1 NOTE caf" + letter[:1] + b"\n2 CONC " + letter[1:] + b" one<br>\nraw line caf" + letter[:1] + b"\n2 CONC " + letter[1:] + b"\n2 CONT end\n0 TRLR\n"
        records, healed = gedcom.read(note)
        self.assertEqual(records[1].get("NOTE"), "caf\u00e9 one<br>\nraw line caf\u00e9\nend")
        self.assertEqual(sum(healed.values()), 2)
        self.assertEqual(packed(gedcom.write(records)), packed(note))

    def test_long_lines_spaces_and_at_signs(self):
        for seed in range(60):
            chance = random.Random(seed)
            text = "".join(chance.choice(["a", " ", "  ", "@@", "\u0436", "\U0001f600", "\n", "1 NAME x"]) for _ in range(900))
            text = "x" + text.replace("\n\n", "\n") + "x"
            for number in ("5.5.1", "7.0"):
                head = gedcom.Node("HEAD", "", [gedcom.Node("GEDC", "", [gedcom.Node("VERS", number)])])
                data = gedcom.write([head, gedcom.Node("NOTE", text, xref="@N1@"), gedcom.Node("TRLR")])
                self.assertEqual(gedcom.read(data)[0][1].value, text)
                if number == "7.0":
                    self.assertNotIn(b"CONC", data)
                else:
                    self.assertTrue(all(len(line) < 256 for line in data.decode().split("\n")))

    def test_other_letters(self):
        text = OAK.replace("UTF-8", "UNICODE").replace("Ada", "\u0410\u0434\u0430").replace("\n", "\r\n")
        for name in ("utf-16", "utf-8-sig"):
            records, _ = gedcom.read(text.encode(name))
            self.assertEqual(records[1].get("NAME"), "\u0410\u0434\u0430 /Oak/")
            self.assertIn(b"1 CHAR UTF-8\n", gedcom.write(records))

    def test_what_is_refused_with_a_reason(self):
        for data, reason in ((OAK.replace("UTF-8", "ANSEL").encode(), "ANSEL"), (b"hello", "not a GEDCOM"), (b"", "not a GEDCOM"), (b"0 INDI\n", "not a GEDCOM"),
                             (OAK.replace("@I2@ INDI", "@I1@ INDI").encode(), "two records")):
            with self.assertRaisesRegex(ValueError, reason):
                gedcom.read(data)

    def test_any_bytes_end_in_records_or_a_reason(self):
        for seed in range(300):
            chance, data = random.Random(seed), bytearray(OAK.encode())
            for _ in range(chance.randint(1, 12)):
                at = chance.randrange(12, len(data))
                data[at:at + chance.randint(0, 4)] = chance.choice([b"\n", b"\r", b"\xff", b"0 ", b"9 ", b"@", b" CONC ", b"\0", b""])
            try:
                records, _ = gedcom.read(bytes(data))
            except ValueError:
                continue
            again, _ = gedcom.read(gedcom.write(records))
            first, second = ([(node.xref, node.pack()) for node in rows if node.tag != "HEAD"] for rows in (records, again))
            self.assertEqual(first, second, seed)


class TreeTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name).resolve()
        self.assertEqual(self.run_tree("import", self.file("one.ged", OAK))[0], 0)

    def file(self, name, text):
        (self.folder / name).write_bytes(text.encode())
        return str(self.folder / name)

    def run_tree(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = tree.main(["--tree", str(self.folder / "tree"), *args])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_tree(*args)
        self.assertEqual(code, 0, err)
        return out

    def rows(self, name):
        with open(self.folder / "tree" / f"{name}.csv", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def exported(self, name="out.ged"):
        self.ok("export", str(self.folder / name), "--plain")
        return (self.folder / name).read_bytes()

    def fact(self, kind, owner="@I1@"):
        return next(row for row in self.rows("facts") if row["owner"] == owner and row["kind"] == kind)

    def test_nothing_is_lost_and_nothing_is_believed(self):
        self.assertEqual(packed(self.exported()), packed(OAK.encode()))
        self.assertEqual({row["status"] for name in ("facts", "links") for row in self.rows(name)}, {"imported"})
        self.assertEqual([path.read_bytes() for path in (self.folder / "tree" / "imports").iterdir()], [OAK.encode()])
        self.assertEqual(len([row for row in self.rows("links") if row["type"] == "parent-of"]), 2)

    def test_each_parent_has_proof_of_their_own(self):
        self.ok("set", "P-2 P-1", "--status", "corroborated", "--source", "S-1;S-2", "--why", "two books")
        found = {row["parent_or_partner"]: row["status"] for row in self.rows("links") if row["type"] == "parent-of"}
        self.assertEqual(found, {"P-2": "corroborated", "P-3": "imported"})
        code, _, err = self.run_tree("set", "P-3 P-1", "--status", "corroborated", "--why", "I think so")
        self.assertEqual((code, "needs --source" in err), (2, True))

    def test_a_new_export_never_overwrites_our_work(self):
        self.ok("set", self.fact("BIRT")["fact_id"], "--date", "13 MAY 1901", "--why", "read the book")
        newer = OAK.replace("12 MAY 1901", "1902").replace("2 DATE 1950", "2 DATE 1951").replace("1 JAN 2020", "2 JAN 2020").replace("Parish book", "Parish book II")
        found = json.loads(self.ok("compare", self.file("two.ged", newer), "--json"))
        self.assertEqual([(one["about"], one["kind"], one["change"], one["conflict"]) for one in found],
                         [("@I1@", "BIRT", "changed", True), ("@I2@", "DEAT", "changed", False), ("@S1@", "SOUR", "changed", False)])
        self.assertIn("1 left", self.ok("take", str(self.folder / "two.ged"), "--all"))
        self.assertEqual((self.fact("BIRT")["date"], self.fact("DEAT", "@I2@")["date"]), ("13 MAY 1901", "1951"))
        self.assertIn(b"Parish book II", self.exported())

    def test_what_we_took_out_does_not_come_back(self):
        self.ok("set", self.fact("BIRT")["fact_id"], "--remove", "--why", "another Ada")
        self.assertIn("0 differences", self.ok("compare", str(self.folder / "one.ged")))
        self.assertNotIn(b"12 MAY 1901", self.exported())

    def test_a_person_comes_whole_or_not_at_all(self):
        newer = OAK.replace("1 CHIL @I1@\n", "1 CHIL @I1@\n1 CHIL @I4@\n").replace("0 @F1@", "0 @I4@ INDI\n1 NAME Dan /Oak/\n1 FAMC @F1@\n0 @F1@")
        path = self.file("two.ged", newer)
        found = json.loads(self.ok("compare", path, "--json"))
        self.assertEqual([one["change"] for one in found], ["new", "new"])
        code, _, err = self.run_tree("take", path, "--change", "1")
        self.assertEqual((code, "no longer fit" in err, len(self.rows("people"))), (2, True, 3))
        self.ok("take", path, "--change", "1-2")
        self.assertEqual(self.rows("people")[-1]["person_id"], "P-4")
        self.assertEqual(packed(self.exported()), packed(newer.encode()))
        back = self.file("three.ged", OAK)
        self.ok("take", back, "--all")
        self.assertEqual(packed(self.exported("again.ged")), packed(OAK.encode()))

    def test_a_picture_with_only_another_address_is_set_apart(self):
        def photo(address, title="At the gate"):
            return f"1 OBJE\n2 FORM jpg\n2 FILE https://pictures.example.org/{address}\n" + (f"2 TITL {title}\n" if title else "")

        def with_photos(*photos, record="e/AAA/9.jpg"):
            return OAK.replace("1 FAMC @F1@\n", "1 FAMC @F1@\n" + "".join(photos), 1).replace("0 TRLR", f"0 @M1@ OBJE\n1 FILE https://pictures.example.org/{record}\n1 TITL House\n0 TRLR")

        self.folder = self.folder / "photos"
        self.folder.mkdir()
        self.ok("import", self.file("p1.ged", with_photos(photo("e/AAA/1.jpg"), photo("e/AAA/2.jpg", ""), photo("e/AAA/3.jpg", ""), photo("e/AAA/4.jpg", "Boat"))))
        # the order is another one, one picture without words was replaced, one title was changed
        later = self.file("p2.ged", with_photos(photo("e/BBB/7.jpg", ""), photo("e/BBB/2.jpg?x=1", ""), photo("e/BBB/8.jpg"), photo("e/BBB/4.jpg", "Ship"), record="e/BBB/5.jpg"))
        found = json.loads(self.ok("compare", later, "--json"))
        self.assertEqual([(one["kind"], one["change"], one.get("address_only", False)) for one in found],
                         [("OBJE", "changed", True)] * 2 + [("OBJE", "changed", False)] * 2 + [("OBJE", "changed", True)])
        text = self.ok("compare", later)
        self.assertIn("only the web address is another one: 3. Numbers 1-2,5", text)
        self.assertIn("5 differences", text)
        self.assertEqual(text.count("picture:"), 2)
        self.ok("take", later, "--change", "1-2,5", "--why", "new addresses")
        self.assertEqual([one["change"] for one in json.loads(self.ok("compare", later, "--json"))], ["changed"] * 2)

    def test_what_many_pictures_share_does_not_tell_which_one_it_is(self):
        def changed(place, below, name):
            self.folder = Path(tempfile.mkdtemp(dir=self.folder))
            photo = lambda address: OAK.replace("1 FAMC @F1@\n", f"1 OBJE\n2 FILE https://example.org/{address}\n{below}1 FAMC @F1@\n", 1)
            self.ok("import", self.file("a.ged", photo("x/a.jpg")))
            return [one.get("address_only", False) for one in json.loads(self.ok("compare", self.file("b.ged", photo(f"{place}/{name}.jpg")), "--json"))]

        for below in ("", "3 FORM jpg\n4 TYPE photo\n", "2 FORM jpg\n2 _PRIM Y\n2 _POSITION 1 2 30 40\n", "3 FORM jpg\n4 MEDI photo\n"):
            with self.subTest(below):
                self.assertEqual(changed("x", below, "b"), [False])
                self.assertEqual(changed("y", below, "a"), [True])
        self.assertEqual(changed("x", "2 TITL At the gate\n", "b"), [True])

    def test_another_tree_is_not_compared(self):
        other = OAK.replace("@I1@", "@X1@").replace("@I2@", "@X2@").replace("@I3@", "@X3@")
        self.assertIn("another tree", self.run_tree("compare", self.file("two.ged", other))[2])
        self.assertIn("holds a tree already", self.run_tree("import", str(self.folder / "one.ged"))[2])

    def test_undo(self):
        before = self.exported("before.ged")
        self.ok("set", self.fact("BIRT")["fact_id"], "--date", "1900", "--why", "first")
        self.ok("set", self.fact("BIRT")["fact_id"], "--date", "1899", "--why", "second")
        self.assertIn("changed again later", self.run_tree("undo", "2")[2])
        self.ok("undo")
        self.assertEqual(self.fact("BIRT")["date"], "1900")
        self.ok("undo")
        self.assertEqual(self.exported("after.ged"), before)
        self.assertIn("first import", self.run_tree("undo", "1")[2])
        self.assertEqual(len(self.ok("log").splitlines()), 5)

    def test_people_of_our_own(self):
        self.ok("add", "Eli /Oak/", "--sex", "M", "--why", "told by Cora")
        self.ok("say", "P-4", "BIRT", "--date", "ABT 1870", "--why", "told by Cora")
        self.ok("link", "P-4", "parent-of", "P-2", "--why", "told by Cora")
        link = next(row for row in self.rows("links") if row["parent_or_partner"] == "P-4")
        self.assertEqual((link["person"], link["status"], link["why"]), ("P-2", "unassessed", "told by Cora"))
        self.assertIn("0 differences", self.ok("compare", str(self.folder / "one.ged")))
        records = {node.xref: node for node in gedcom.read(self.exported())[0]}
        self.assertEqual(records["@I2@"].get("FAMC"), records["@B1@"].get("FAMS"))
        self.assertIn("is a parent", self.run_tree("link", "P-4", "parent-of", "P-2", "--why", "again")[2])
        self.assertIn("own ancestor", self.run_tree("link", "P-1", "parent-of", "P-4", "--why", "wrong")[2])
        self.ok("check")
        for _ in range(3):
            self.ok("undo")
        self.assertEqual(packed(self.exported("back.ged")), packed(OAK.encode()))

    def test_a_save_that_was_cut_off(self):
        before = {path.name: path.read_bytes() for path in (self.folder / "tree").glob("*.*") if path.is_file()}
        real, times = os.replace, []

        def replace(*args):
            times.append(args)
            if len(times) == 3:
                raise KeyboardInterrupt
            real(*args)

        with mock.patch("os.replace", replace), self.assertRaises(KeyboardInterrupt):
            self.run_tree("add", "Eli /Oak/", "--why", "x")
        self.ok("check")
        self.assertEqual({name: (self.folder / "tree" / name).read_bytes() for name in before}, before)

    def test_the_book_and_impact_read_it(self):
        self.ok("set", "P-2 P-1", "--status", "single-source", "--source", "S-1", "--why", "parish book")
        self.ok("case", str(self.folder / "case"))
        case = book.Case(self.folder / "case")
        self.assertEqual(sorted(case.people), ["P-1", "P-2"])  # nobody says that Cora has died
        self.assertNotIn("Cora", book.Book(case).html())
        links, _ = impact.load_links(self.folder / "case")
        self.assertEqual({row["parent"]: row["standing"] for row in impact.review_queue(links, "P-1")}, {"P-3": "open"})

    def test_the_line_of_ancestors(self):
        out = self.ok("line", "Ada")
        self.assertIn("  1  P-2 Ben Oak, parent of P-1  [imported]  born ?; died 1950", out)
        self.assertIn("2 links to ancestors, 0 of them", out)
        self.ok("set", "P-3 P-1", "--status", "single-source", "--source", "S-1", "--why", "read")
        out = self.ok("line", "Ada", "--side", "mother")
        self.assertNotIn("Ben", out)
        self.assertIn("1 links to ancestors, 1 of them", out)

    def test_lines_for_the_record(self):
        lines = self.ok("show", "Ada", "--record")
        path = self.folder / "family.md"
        path.write_text("# Family record\n\n## People\n" + lines, encoding="utf-8")
        record = family.Record(path)
        self.assertEqual((record.errors, list(record.people)), ([], ["P-1", "P-2", "P-3"]))
        self.assertIn("- born: 12 May 1901, Little Bay\n- parent: P-2 possibly", lines)
        self.assertEqual({row["status"] for row in record.tables()["relationship-register.csv"]}, {"hypothesis"})

    def test_a_table_opened_in_a_spreadsheet_and_other_ends_of_lines(self):
        for path in (self.folder / "tree").glob("*.csv"):
            path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(packed(self.exported()), packed(OAK.encode()))


if __name__ == "__main__":
    unittest.main()
