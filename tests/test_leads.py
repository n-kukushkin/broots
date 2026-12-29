import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from broots import leads, tree

FILE = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Nora /Oak/
1 SEX F
1 BIRT
2 DATE 1950
1 FAMC @F1@
0 @I2@ INDI
1 NAME Ben /Oak/
1 SEX M
1 BIRT
2 DATE 2 MAY 1920
2 PLAC Harwell Bay
2 NOTE Entry copied by hand. Port archive, fond 37 opis 3 delo 1309, sheet 67
2 SOUR @S1@
1 DEAT
2 DATE 1990
1 FAMC @F2@
1 FAMS @F1@
0 @I3@ INDI
1 NAME Karl /Oak/
1 SEX M
1 BIRT
2 DATE 1890
2 PLAC Merrin
1 DEAT Y
1 SOUR @S2@
2 PAGE RG 11/1234/56
1 FAMS @F2@
0 @I4@ INDI
1 NAME Olga /Vance/
1 SEX F
1 DEAT
2 DATE 1960
2 NOTE &lt;p&gt;She told this &lt;a href="https://example.org/olga"&gt;here&lt;/a&gt;&lt;/p&gt;
1 OBJE
2 FILE https://example.org/olga.jpg
1 FAMS @F2@
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
0 @F2@ FAM
1 HUSB @I3@
1 WIFE @I4@
1 CHIL @I2@
0 @S1@ SOUR
1 TITL Vance Web Site
1 _TYPE Smart Matching
0 @S2@ SOUR
1 TITL Census of England
0 TRLR
"""


class ReferencesTest(unittest.TestCase):
    def test_archives_of_different_countries(self):
        # The first three are written as in Russian archives: fond, inventory, file, sheet.
        for text, archive, unit in [
                ("\u0413\u0410\u041f\u041e \u0444. 60 \u043e\u043f. 4 \u0434. 179 \u043b. 355 \u043e\u0431.\u2013357; \u0434. 227 \u043b. 550", "\u0413\u0410\u041f\u041e", "60-4-179"),
                ("\u0413\u0410\u0412\u041e \u0444. \u0420-924 \u043e\u043f. 1 \u0434. 80 \u043b. 47 \u043e\u0431.\u201348", "\u0413\u0410\u0412\u041e", "\u0420-924-1-80"),
                ("\u0413\u0410\u0412\u041e 496-47-2", "\u0413\u0410\u0412\u041e", "496-47-2"), ("fond 37, opis 3, delo 1309, sheet 67", "", "37-3-1309"),
                ("RG 11/1234/56", "The National Archives, UK", "RG 11/1234/56"), ("NARA T624 roll 45", "National Archives, USA", "NARA T624 roll 45"),
                ("ark:/61903/1:1:ABCD-123", "FamilySearch", "ark:/61903/1:1:ABCD-123"), ("Libro 3, folio 22, partida 45", "", ""), ("sygn. 123, akt nr 45", "", ""),
                ("Atto n. 45, registro 1888", "", "")]:
            with self.subTest(text):
                found = leads.references(f"Seen by an aunt. {text}")
                self.assertEqual([(one[0], one[1], one[2]) for one in found], [(text, archive, unit)])

    def test_dates_and_plain_words_are_no_references(self):
        for text in ("born 12/05/1890", "He had 3 books", "page 7", "1890-05-12", "Room 12, Port Street 5", "https://example.org/fond/37/op/3"):
            self.assertEqual(leads.references(text), [], text)

    def test_doubt_is_kept(self):
        self.assertTrue(leads.references("possibly f. 3 op. 4 d. 5")[0][3])
        self.assertFalse(leads.references("Possibly the uncle. The entry is f. 3 op. 4 d. 5")[0][3])


class SurveyTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)
        (self.folder / "a.ged").write_text(FILE, encoding="utf-8")
        self.run_main("import", str(self.folder / "a.ged"))

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(tree.main(["--tree", str(self.folder / "tree"), *args]), 0)
        return out.getvalue()

    def survey(self, root=None):
        return leads.Survey(tree.Tree.load(self.folder / "tree"), root)

    def test_the_ground_of_each_person(self):
        self.assertEqual(self.survey().ground, {"P-1": "nothing", "P-2": "reference", "P-3": "reference", "P-4": "web"})
        self.assertIn("tree", {lead.kind for lead in self.survey().of["P-2"]})  # the match with another tree is seen, and is not the best ground

    def test_the_first_steps(self):
        steps = " ".join(f"{do}. {why}" for do, why in self.survey().steps())
        self.assertIn("Read the record named at P-2 Ben Oak: fond 37 opis 3 delo 1309, sheet 67", steps)
        self.assertIn("P-3 Karl Oak and P-4 Olga Vance. 2 ancestors stand on that", steps)
        self.assertIn("Look at home for a birth or marriage certificate of P-1 Nora Oak", steps)
        self.assertIn("Go further back from P-3 Karl Oak, born 1890, Merrin", steps)

    def test_a_proven_link_asks_for_nothing(self):
        for link in ("P-3 P-2", "P-4 P-2"):
            self.run_main("set", link, "--status", "corroborated", "--source", "S-4;S-7", "--why", "both records name them")
        self.assertNotIn("Read the record named at P-2", self.survey().report())

    def test_nothing_is_raised_or_changed(self):
        before = {path: path.read_bytes() for path in self.folder.rglob("*") if path.is_file()}
        text = self.run_main("survey")
        self.assertIn("counts as a source only after the record was read", text)
        self.assertEqual(json.loads(self.run_main("survey", "P-2", "--json"))["root"], "P-2")
        self.assertIn("RG 11/1234/56", self.run_main("survey", "--references"))
        self.assertEqual(before, {path: path.read_bytes() for path in self.folder.rglob("*") if path.is_file()})

    def test_a_circle_in_the_file_does_not_stop_it(self):
        (self.folder / "b.ged").write_text(FILE.replace("1 FAMS @F2@\n0 @I4@", "1 FAMS @F2@\n1 FAMC @F1@\n0 @I4@").replace("1 CHIL @I1@", "1 CHIL @I1@\n1 CHIL @I3@"), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            tree.main(["--tree", str(self.folder / "b"), "import", str(self.folder / "b.ged")])
        self.assertIn("own ancestor", leads.Survey(tree.Tree.load(self.folder / "b")).report())


if __name__ == "__main__":
    unittest.main()
