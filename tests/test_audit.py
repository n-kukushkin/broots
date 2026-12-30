"""What an audit of 0.5.1 found. Every family here is invented."""
import codecs
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from broots import evidence, inventory, knowledge, privacy, prose, start, textio
from broots.family import Record, known_death

ROOT = Path(__file__).resolve().parent.parent


class Folder(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name).resolve()

    def record(self, text):
        path = self.folder / "family.md"
        path.write_text(text, encoding="utf-8")
        return Record(path)


class Deaths(unittest.TestCase):
    def test_a_date(self):
        for text in ("1950", "12 May 1950", "May 1950, Genoa", "about 1950", "~1950", "yes", "1950 [S-1]", "12.05.1950", "1950-05-12", "7 Shaban 1338 = 28 April 1920",
                     "12 b\u0159ezna 1950", "between 1940 and 1945", "1940/41", "winter of 1933", "\u0432 1943 \u0433\u043e\u0434\u0443", "5 \u043c\u0430\u044f 1943 \u0433., \u0412\u0435\u043d\u0430",
                     "1943 (on the front)", "5 de mayo de 1950", "1st May 1943 in Vienna", "1950?", "c. 1950"):
            with self.subTest(text):
                self.assertTrue(known_death(text))

    def test_a_sentence_is_no_death(self):
        for text in ("moved to Canada in 2015", "? born 1985", "unknown, still alive in 2019", "2015 moved to Canada", "", "-", "unknown", "she phoned in 2015",
                     "1985, born in Genoa", "1 daughter in 2015", "?", "visited us May 2015"):
            with self.subTest(text):
                self.assertFalse(known_death(text))

    def test_long_text_is_quick(self):
        begin = time.monotonic()
        known_death("about " * 5000 + "x 1950")
        prose.inline("[" * 40000 + "*" * 40000 + "!" * 100 + "[a](" * 9000, {})
        privacy.GENERIC["email address"].search("a." * 40000)
        self.assertLess(time.monotonic() - begin, 3)


class Files(Folder):
    def test_old_letters_far_down(self):
        path = self.folder / "list.txt"
        path.write_bytes(b"plain line\n" * 9000 + "\u041a\u0443\u0437\u043d\u0435\u0446\u043e\u0432".encode("cp1251"))
        self.assertEqual(textio.encoding_of(path), "cp1251")
        self.assertIn("\u041a\u0443\u0437\u043d\u0435\u0446\u043e\u0432", textio.decode(path.read_bytes()))
        path.write_bytes("\u00e9".encode() * 700000)
        self.assertEqual(textio.encoding_of(path), "utf-8")

    def test_a_letter_cut_in_two_does_not_change_the_alphabet(self):
        name = "\u041a\u0443\u0437\u043d\u0435\u0446\u043e\u0432"
        cut = f"0 HEAD\n1 NOTE {name} ".encode() + name.encode()[:5] + b"\n2 CONC " + name.encode()[5:] + b"\n"
        for data in (cut, codecs.BOM_UTF8 + cut):
            path = self.folder / "tree.ged"
            path.write_bytes(data)
            self.assertIn(textio.encoding_of(path), ("utf-8", "utf-8-sig"))
            self.assertTrue(textio.decode(data).startswith("0 HEAD"))
            self.assertIn(name, textio.decode(data))
            self.assertEqual(inventory.read_gedcom(path)["people"], 0)

    def test_a_sign_for_a_lost_letter_is_a_letter(self):
        for text in ("\u00e9\ufffd\ufffd", "\ufffd"):
            path = self.folder / "note.txt"
            path.write_bytes(text.encode())
            self.assertEqual(("utf-8", text), (textio.encoding_of(path), textio.decode(text.encode())))

    def test_open_quote_does_not_hide_people(self):
        path = self.folder / "person-register.csv"
        path.write_text('person_id,preferred_label,living_status\nP-1,"Ada Bell,deceased\nP-2,Ben Bell,living\nP-3,Cy Bell,deceased\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "quotation mark"):
            evidence.read_rows(path, "person_id")
        path.write_text('person_id,preferred_label,living_status\nP-1,"Ada Bell,deceased\nP-2,Ben "Bell",living\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "quotation mark"):
            evidence.read_rows(path, "person_id")

    def test_update_keeps_a_changed_guide(self):
        folder, _ = start.write_new(self.folder / "bell", start.family_files()), None
        guide = next((folder / ".broots").rglob("*.md"))
        guide.write_text("our own way\n", encoding="utf-8")
        _, kept = start.bring_up_to_date(folder)
        self.assertEqual(guide.read_text(encoding="utf-8"), "our own way\n")
        self.assertEqual(kept, [guide.relative_to(folder).as_posix()])

    def test_output_through_a_western_pipe(self):
        self.record("# Family\n\n## People\n\n### P-1 \u0410\u043d\u043d\u0430\n- born: nonsense \u0414\u043e\u043c\n- parent: P-9\n")
        done = subprocess.run([sys.executable, "-B", "-m", "broots", "check", str(self.folder / "family.md")], cwd=ROOT, capture_output=True,
                              env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertNotIn(b"UnicodeEncodeError", done.stderr)


class Records(Folder):
    def test_people_under_a_wrong_heading(self):
        self.assertIn("## People", " ".join(self.record("# F\n\n## Persons\n\n### P-1 Ada Bell\n- died: 1950\n").errors))

    def test_story_link_out_of_the_folder(self):
        secret = self.folder / "secret.md"
        secret.write_text("the old key 4711\n", encoding="utf-8")
        inside = self.folder / "bell"
        (inside / "stories").mkdir(parents=True)
        try:
            (inside / "stories" / "a.md").symlink_to(secret)
        except OSError:
            self.skipTest("no links here")
        (inside / "family.md").write_text("# F\n\n## Corrections\n\n- 2026-01-01: old key -> new key\n", encoding="utf-8")
        self.assertEqual(list(Record(inside / "family.md").repeated()), [])

    def test_two_lines_for_one_parent(self):
        record = self.record("# F\n\n## People\n\n### P-1 Ada\n- parent: P-2 [S-1]\n- parent: P-2, possibly\n\n### P-2 Ben\n\n## Sources\n\n### S-1 Letter\n")
        self.assertIn("two lines", " ".join(record.errors))

    def test_own_ancestor(self):
        record = self.record("# F\n\n## People\n\n### P-1 Ada\n- parent: P-2\n\n### P-2 Ben\n- parent: P-1\n")
        self.assertIn("own ancestor", " ".join(record.notes))
        self.assertIsNone(evidence.circle({"a": {"b", "c"}, "b": {"d"}, "c": {"d"}}))

    def test_correction_of_one_digit(self):
        self.assertEqual(list(self.record("# F\n\n## Corrections\n\n- 2026-01-01: 5 -> 6\n").repeated()), [])


class Modules(unittest.TestCase):
    def test_no_second_line_in_a_description(self):
        data = {"format": 1, "name": "x", "guides": [{"file": "a.md", "use": "good\nprogram: evil", "base": True}]}
        self.assertIn("one line", " ".join(knowledge.shape(data)))

    def test_shipped_name_is_refused_before_the_network(self):
        with self.assertRaisesRegex(ValueError, "comes with broots"):
            knowledge.add("https://example.invalid/kinship.git", ref="v1")


if __name__ == "__main__":
    unittest.main()
