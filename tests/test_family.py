import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from broots import book, family, start
from letters import cyr

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
RECORD = """# Family record
## People
### P-1 Anna Lesnaya
- living: no
- born: 1931, Zarechye [S-1]
- parent: P-2 [S-1]
### P-2 Stepan Lesnoy
- living: no
- born: 1901 [S-2; against S-3]
- fact: Played the accordion [S-3]
- guess: May have been a smith
- parent: P-3 [S-3]
### P-3 Pyotr Lesnoy
- died: yes
### P-4 Igor Zhivoy
- parent: P-1
## Sources
### S-1 Birth certificate
- kind: document
- link: https://example.org/book/5
### S-2 Notice
- kind: document
- says: "born 1901"
### S-3 What aunt Vera said
- kind: memory
- says: born 1898
### S-4 Index entry
- kind: index
- same as: S-2
## Corrections
"""


class FamilyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name).resolve()

    def record(self, text=RECORD, story=None):
        (self.folder / "family.md").write_text(text, encoding="utf-8")
        if story:
            (self.folder / "stories").mkdir(exist_ok=True)
            (self.folder / "stories" / "P-2.md").write_text(story, encoding="utf-8")
        return family.Record(self.folder / "family.md")

    def quietly(self, call, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            return call(list(map(str, args))), out.getvalue()

    def build(self, *more):
        out = self.folder / "book.html"
        code, said = self.quietly(book.main, "--family", self.folder / "family.md", "--out", out, *more)
        return code, said, out.read_text(encoding="utf-8") if out.exists() else ""

    def test_book_from_the_record_without_tables(self):
        self.record(story="He played [the accordion](S-3) for [Anna](P-1).")
        code, said, page = self.build()
        self.assertEqual(code, 0, said)
        for part in ("Born: 1901", 'href="#d-S-3"', 'href="#p-P-1"', "https://example.org/book/5", "known only from family memory"):
            self.assertIn(part, page)
        self.assertNotIn("Zhivoy", page)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["book.html", "family.md", "stories"])

    def test_what_counts_as_proof(self):
        tables = self.record().tables()
        status = {r["claim_text"]: r["status"] for r in tables["claims-register.csv"]}
        self.assertEqual(status["Born: 1901"], "single-source")
        self.assertEqual(status["Played the accordion"], "family-memory")
        self.assertEqual(status["May have been a smith"], "hypothesis")
        links = {(r["person_b_id"], r["person_a_id"]): r["status"] for r in tables["relationship-register.csv"]}
        self.assertEqual(links["P-2", "P-3"], "unresolved")
        living = {r["person_id"]: r["living_status"] for r in tables["person-register.csv"]}
        self.assertEqual((living["P-3"], living["P-4"]), ("deceased", "unknown"))

    def test_a_copy_is_not_a_second_witness(self):
        record = self.record(RECORD.replace("born: 1901 [S-2;", "born: 1901 [S-2, S-4;"))
        self.assertEqual(record.status(["S-2", "S-4"]), "single-source")
        self.assertEqual(record.status(["S-1", "S-2"]), "corroborated")
        looped = self.record(RECORD.replace("- says: \"born 1901\"", "- same as: S-4"))
        self.assertEqual(looped.origin("S-2"), looped.origin("S-4"))

    def test_first_hand_memory_and_unopened_source(self):
        record = self.record(RECORD.replace("kind: memory", "kind: first-hand memory").replace("kind: index", "kind: index\n- opened: no"))
        self.assertEqual(record.status(["S-3"]), "single-source")
        self.assertEqual(record.status(["S-4"]), "unresolved")

    def test_mistakes_stop_the_book_and_are_listed(self):
        self.record(RECORD.replace("parent: P-3 [S-3]", "parent: P-9 [S-8]"))
        code, said, page = self.build()
        self.assertEqual((code, page), (2, ""))
        self.assertIn("no source S-8", said)
        self.assertIn("must begin with the number of a person", said)

    def test_a_corrected_mistake_is_found_where_it_is_repeated(self):
        self.record(RECORD + "- Podgorye -> Zarechye | the certificate [S-1]\n", story="He was born in Podgorye.")
        code, said = self.quietly(family.main, self.folder / "family.md")
        self.assertEqual(code, 1)
        self.assertIn("stories/P-2.md:1", said)
        self.record(RECORD + "- Podgorye -> Zarechye | the certificate [S-1]\n", story="He was born in Zarechye.")
        self.assertEqual(self.quietly(family.main, self.folder / "family.md")[0], 0)

    def test_the_words_of_a_source_are_not_a_repeated_mistake(self):
        record = self.record(RECORD + "- 1898 -> 1901 | the notice [S-2]\n## Decisions of the person\n- 1898 is a mistake\n")
        self.assertEqual(record.repeated(), [])

    def test_an_old_book_is_noticed(self):
        self.record()
        self.build()
        os.utime(self.folder / "book.html", (1, 1))
        self.assertIn("older than the record", self.quietly(family.main, self.folder / "family.md")[1])

    def test_a_living_name_in_a_web_address_keeps_the_source_out(self):
        self.record(RECORD.replace("book/5", "Igor%20Zhivoy"))
        self.assertNotIn("Igor", self.build()[2])

    def test_photograph_on_the_page_of_the_person(self):
        (self.folder / "face.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        self.record(RECORD.replace("## Corrections", "### S-5 Portrait\n- kind: photograph\n- people: P-2\n- picture: face.png\n"))
        page = self.build()[2]
        self.assertEqual(page.count("data:image/png"), 1)  # stored once, the page of the person borrows it
        self.assertIn('<a class="portrait" href="#d-S-5" data-bg="S-5"', page)

    def test_case_tables_filled_from_the_record(self):
        self.record(story="A story.")
        code, said = self.quietly(start.case, self.folder / "case", "--from", self.folder / "family.md")
        self.assertEqual(code, 0, said)
        with open(self.folder / "case" / "person-register.csv", encoding="utf-8") as handle:
            self.assertEqual(len(list(csv.DictReader(handle))), 4)
        code, said = self.quietly(book.main, "--case-dir", self.folder / "case", "--out", self.folder / "b.html")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.quietly(start.case, self.folder / "case", "--from", self.folder / "family.md")[0], 2)

    def test_a_date_keeps_its_place_and_its_calendar(self):
        self.assertEqual(family.date_of("May 14, 1931, Zarechye"), "May 14, 1931")
        self.assertEqual(family.date_of("about 1889"), "about 1889")
        record = self.record(RECORD.replace("born: 1931, Zarechye", "born: \u06f1\u06f3\u06f1\u06f1"))
        self.assertTrue(any("common date" in note for note in record.notes))

    def test_an_unclear_death_keeps_the_person_out(self):
        for value in ("", " no", " unknown", cyr(" ~neizvestno~"), " -"):
            record = self.record(RECORD.replace("- died: yes", "- died:" + value))
            living = {r["person_id"]: r["living_status"] for r in record.tables()["person-register.csv"]}
            self.assertEqual(living["P-3"], "unknown", value)
        record = self.record(RECORD.replace("- died: yes", "- died: 1950, Tula"))
        self.assertEqual({r["person_id"]: r["living_status"] for r in record.tables()["person-register.csv"]}["P-3"], "deceased")

    def test_an_unknown_word_never_passes_for_proof(self):
        for old, new in (("parent: P-2 [S-1]", cyr("parent: P-2 ~vozmozhno~ [S-1]")), ("parent: P-2 [S-1]", cyr("parent: P-2 ~pri_emnyj otets~ [S-1]")),
                         ("kind: memory", cyr("kind: ~vospominani_e~")), ("kind: index", cyr("kind: index\n- opened: ~net~")),
                         ("- died: yes", cyr("- living: ~net~"))):
            self.record(RECORD.replace(old, new))
            code, said, page = self.build()
            self.assertEqual((code, page), (2, ""), new)
            self.assertIn("English", said)
        self.assertEqual(self.record(RECORD.replace("kind: index", "kind: index (a museum list)")).errors, [])
        self.assertTrue(self.record(RECORD.replace("kind: index", "kind: index (a list), opened: no (refused)")).errors)
        for note in (cyr("~rasskaz babushki~"), cyr("~semejnyj rasskaz~"), cyr("~derevo na~ MyHeritage"), cyr("~semejnoe derevo~")):
            self.assertTrue(self.record(RECORD.replace("kind: index", f"kind: index ({note})")).errors, note)
        for note in ("family papers", cyr("~spravka iz derevni~"), cyr("~pamyatnaya knizhka gubernii~")):
            self.assertEqual(self.record(RECORD.replace("kind: index", f"kind: index ({note})")).errors, [], note)
        for word in ("possibly", "adoptive", "possibly adoptive", "Stepan Lesnoy", "(possibly)"):
            self.assertEqual(self.record(RECORD.replace("parent: P-2 [S-1]", f"parent: P-2 {word} [S-1]")).errors, [], word)

    def test_a_corrected_russian_name_is_found_in_other_forms(self):
        line = cyr("- ~Podgor^e~ -> ~Zarech^e~ | the certificate [S-1]\n")
        for story in (cyr("~On rodom iz Podgor^ya~."), cyr("~Zhil pod Podgor^em~.")):
            self.assertEqual(len(self.record(RECORD + line, story=story).repeated()), 1, story)
        self.assertEqual(self.record(RECORD + line, story=cyr("~Podgornyj pereulok v Zarech^e~.")).repeated(), [])

    def test_files_outside_the_family_folder_stay_out(self):
        home = self.folder / "family"
        (home / "stories").mkdir(parents=True)
        (self.folder / "secret.png").write_bytes(b"\x89PNG secret")
        (self.folder / "secret.md").write_text("A secret letter", encoding="utf-8")
        text = "# Family record\n\n## People\n### P-1 Anna\n- living: no\n\n## Sources\n"
        for number, place in enumerate(("../secret.png", str(self.folder / "secret.png"), "link.png"), 1):
            text += f"### S-{number} Paper\n- kind: document\n- picture: {place}\n\n"
        (home / "family.md").write_text(text, encoding="utf-8")
        try:
            (home / "link.png").symlink_to(self.folder / "secret.png")
            (home / "stories" / "P-1.md").symlink_to(self.folder / "secret.md")
        except OSError:
            self.skipTest("links are not allowed here")
        record = family.Record(home / "family.md")
        self.assertEqual(record.errors, [])
        record.write_case(self.folder / "case")
        self.assertFalse([p for p in (self.folder / "case").rglob("*") if p.is_file() and p.suffix in (".png", ".md")])
        self.assertEqual(sum("outside the family folder" in note for note in record.notes), 4)

    def test_a_book_written_into_git_is_mentioned(self):
        self.record()
        (self.folder / "site" / ".git").mkdir(parents=True)
        said = self.quietly(book.main, "--family", self.folder / "family.md", "--out", self.folder / "site" / "b.html")[1]
        self.assertIn("git repository", said)


class FamilyFolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.folder = self.base / "fam"

    def test_the_home_folder_is_refused(self):
        with mock.patch.object(Path, "home", return_value=self.base):
            for place in (self.base, self.base.parent):
                with self.assertRaises(ValueError):
                    start.write_new(place, start.family_files())
        self.assertEqual(list(self.base.iterdir()), [])

    def test_a_file_of_the_family_does_not_replace_python(self):
        start.write_new(self.folder, start.family_files())
        (self.folder / "family.md").write_text(RECORD, encoding="utf-8")
        for name in ("csv.py", "json.py", "html.py", "pathlib.py"):
            (self.folder / name).write_text("raise SystemExit('taken over')", encoding="utf-8")
        done = subprocess.run([sys.executable, "run.py", "check"], cwd=self.folder, capture_output=True, text=True)
        self.assertNotIn("taken over", done.stdout + done.stderr)
        self.assertIn("4 people", done.stdout)

    def test_update_never_reaches_outside_the_folder(self):
        start.write_new(self.folder, start.family_files())
        other = self.base / "other.txt"
        other.write_text("mine", encoding="utf-8")
        listed = self.folder / start.INSTALLED
        data = json.loads(listed.read_text(encoding="utf-8"))
        for name in (str(other), "../other.txt"):
            data["files"][name] = start.digest("mine")
        listed.write_text(json.dumps(data), encoding="utf-8")
        start.bring_up_to_date(self.folder)
        self.assertTrue(other.exists())
        for damaged in ("[]", "{", '{"files": 1}'):
            listed.write_text(damaged, encoding="utf-8")
            with self.assertRaises(ValueError):
                start.bring_up_to_date(self.folder)

    def test_start_leaves_a_draft_of_somebody_else(self):
        self.folder.mkdir()
        (self.folder / "AGENTS.md.part").write_text("mine", encoding="utf-8")
        start.write_new(self.folder, start.family_files())
        self.assertEqual((self.folder / "AGENTS.md.part").read_text(encoding="utf-8"), "mine")


class OtherCountriesTest(unittest.TestCase):
    def page(self, name):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "book.html"
            with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.redirect_stderr(said):
                code = book.main(["--family", str(EXAMPLES / name / "family.md"), "--out", str(out)])
            self.assertEqual(code, 0, said.getvalue())
            return out.read_text(encoding="utf-8")

    def test_what_is_forgotten_when_a_family_is_told(self):
        def told(people):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "family.md"
                path.write_text("# Family record\n## People\n" + people + "\n## Sources\n### S-1 Told in the conversation\n- kind: memory\n- says: words\n", encoding="utf-8")
                return "\n".join(family.Record(path).left_out())
        teller = "### P-1 ? The one who tells\n- living: yes\n- parent: P-2 [S-1]\n### P-2 Odd Vik\n"
        self.assertEqual("", told(teller + "- living: unknown\n"))
        self.assertIn("no card", told("### P-2 Odd Vik\n- living: unknown\n"))
        self.assertIn("connected to nobody: P-3 Liv", told(teller + "- living: unknown\n### P-3 Liv\n"))
        self.assertIn("without a reason: P-2", told(teller + "- living: no\n"))
        for reason in ("- died: yes [S-1]", "- because: they said that he is dead", "- born: 1890 [S-1]"):
            self.assertEqual("", told(teller + f"- living: no\n{reason}\n"), reason)
        self.assertEqual("", told(teller + "- living: no\n### P-12 Per Vik\n- living: no\n- born: 1921 [S-1]\n- died: 1990 [S-1]\n- parent: P-2 [S-1]\n"))

    def test_italy_to_argentina(self):
        page = self.page("ancona-rosario")
        self.assertIn("Kingdom of Italy", page)
        self.assertIn("Domingo Bellandi", page)
        self.assertEqual(family.Record(EXAMPLES / "ancona-rosario" / "family.md").repeated(), [])

    def test_iranian_names_and_dates(self):
        page = self.page("tabriz")
        self.assertIn("3 August 1932, Tabriz (12 Mordad 1311 (Solar Hijri))", page)
        self.assertIn("Yusuf son of Rahim", page)
        record = family.Record(EXAMPLES / "tabriz" / "family.md")
        self.assertEqual((record.errors, record.notes), ([], []))
        years = [book.year_of(r["birth_estimate"]) for r in record.tables()["person-register.csv"]]
        self.assertEqual(years, [1932, 1901])

    def test_a_hidden_iranian_name_stays_hidden(self):
        with tempfile.TemporaryDirectory() as folder:
            text = (EXAMPLES / "tabriz" / "family.md").read_text(encoding="utf-8")
            path = Path(folder) / "family.md"
            path.write_text(text.replace("- living: no\n- born: 12 ", "- living: yes\n- born: 12 "), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(book.main(["--family", str(path), "--out", str(Path(folder) / "b.html")]), 0)
            self.assertNotIn("Parvin", (Path(folder) / "b.html").read_text(encoding="utf-8"))
