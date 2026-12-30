import contextlib
import io
import tempfile
import unittest
import urllib.parse
from datetime import date
from pathlib import Path
from unittest import mock

from broots import feedback

RECORD = "# Family record\n\n## People\n\n### P-1 \u0410\u043d\u043d\u0430 \u0413\u0430\u0432\u0440\u0438\u043b\u043e\u0432\u0430\n- born: 14 May 1931, \u0417\u0430\u0440\u0435\u0447\u044c\u0435\n- written as: Anna Smith-Lowell\n\n## Places\n- Tabriz | 38.1, 46.3\n"
DRAFT = "# The book stops at a letter\n- kind: problem\n\n## What happened\nThe Oak family was typed in & it stopped.\n\n## How to repeat it\n1. Start\n\n## Expected\nA book.\n\n## Versions\nbroots 0.6.0\n"


class FeedbackTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)
        (self.folder / "family.md").write_text(RECORD, encoding="utf-8")

    def run_main(self, *args, text=DRAFT):
        (self.folder / "draft.md").write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err, \
                mock.patch.object(feedback.subprocess, "run", side_effect=AssertionError("nothing may be sent here")):
            code = feedback.main(["--family", str(self.folder), *args])
        return code, out.getvalue(), err.getvalue()

    def draft(self):
        return str(self.folder / "draft.md")

    def test_the_whole_text_is_shown_and_nothing_sent(self):
        code, out, err = self.run_main("check", self.draft())
        self.assertEqual((code, err), (0, ""))
        for part in ("The book stops at a letter", "The Oak family was typed in & it stopped.", "broots 0.6.0", "Nothing was sent", "--code "):
            self.assertIn(part, out)

    def test_the_family_does_not_get_through(self):
        for words in ("Gavrilova", "Gavriloff", "GAVRILOV", "\u0413\u0430\u0432\u0440\u0438\u043b\u043e\u0432\u043e\u0439", "Lowell", "on 14 May 1931", "write to ada" + "@mail.test.net", "in /Us" + "ers/ada/family"):
            with self.subTest(words):
                code, out, err = self.run_main("check", self.draft(), text=DRAFT.replace("A book.", f"A book {words}."))
                self.assertEqual((code, out), (2, ""))
                self.assertIn("must go", err)

    def test_a_full_name_in_small_letters_does_not_get_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "family.md").write_text("# Family\n\n## People\n\n### P-1 Ada Oak\n- living: unknown\n", encoding="utf-8")
            self.assertIn("a name from the family record: Ada Oak", feedback.looked_through("it lost ada oak twice", Path(tmp))[0])
            Path(tmp, "people.csv").write_text("id,name,names_as_written\n1,Jo Li,Ada Elm;Al Oak\n", encoding="utf-8")
            self.assertEqual(["a name from the family record: Jo Li"], feedback.looked_through("about jo li", Path(tmp))[0])
            self.assertEqual(["a name from the family record: Al Oak"], feedback.looked_through("about al oak", Path(tmp))[0])
            must, look = feedback.looked_through("an oak table", Path(tmp))
            self.assertEqual(([], 1), (must, len(look)))

    def test_a_short_name_is_a_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "family.md").write_text("# Family\n\n## People\n\n### P-1 Li\n- living: unknown\n", encoding="utf-8")
            self.assertEqual(["a name from the family record: Li"], feedback.looked_through("Li", Path(tmp))[0])
            self.assertEqual(1, len(feedback.looked_through("li", Path(tmp))[1]))
            for name in ("Natalie", "Gavrilova", "Andreyev", "Marie-Louise", "M\u00fcller", "Ng"):
                Path(tmp, "family.md").write_text(f"# Family\n\n## People\n\n### P-1 {name}\n- living: unknown\n", encoding="utf-8")
                with self.subTest(name):
                    self.assertTrue(feedback.looked_through(name, Path(tmp))[0])
                    self.assertTrue(any(feedback.looked_through(name.casefold(), Path(tmp))))

    def test_an_old_date_does_not_get_through_however_it_is_written(self):
        for written in ("May 3, 1890", "3 may 1890", "3rd of May 1890", "1890-05-03", "3.5.1890", "03/05/1890", "03-May-1890", "May 3,1890", "1890 May 3", "3 May  1890"):
            with self.subTest(written):
                self.assertIn("a full date", " ".join(feedback.looked_through(f"it stopped at {written} twice", self.folder)[0]))
        self.assertEqual([], feedback.looked_through(f"tried on 3 May {date.today().year}, 1890 pages", self.folder)[0])

    def test_a_place_is_shown_to_the_person(self):
        code, out, _ = self.run_main("check", self.draft(), text=DRAFT.replace("A book.", "A guide for Tabriz."))
        self.assertEqual((code, "look at this: a place from the family record: Tabriz" in out), (0, True))

    def test_only_what_was_shown_goes_out(self):
        code = self.run_main("check", self.draft())[1].split("--code ")[1].strip()
        done, _, err = self.run_main("send", self.draft(), "--code", code, text=DRAFT.replace("A book.", "Two books."))
        self.assertEqual((done, "not the one that was shown" in err), (2, True))
        done, out, _ = self.run_main("send", self.draft(), "--code", code)
        self.assertEqual((done, "Nothing was sent" in out), (0, True))
        asked = urllib.parse.parse_qs(urllib.parse.urlsplit(out.split("\n")[1]).query)
        self.assertEqual((asked["template"], asked["happened"]), (["1-problem.yml"], ["The Oak family was typed in & it stopped."]))

    def test_the_fields_of_the_forms_are_there(self):
        forms = Path(feedback.__file__).resolve().parent.parent / ".github/ISSUE_TEMPLATE"
        for form, fields in feedback.KINDS.values():
            text = (forms / form).read_text(encoding="utf-8")
            for name, heading, _ in fields:
                self.assertRegex(text, rf"id: {name}\n    attributes:\n      label: {heading}\n")

    def test_sent_with_the_account_of_the_person(self):
        code = self.run_main("check", self.draft())[1].split("--code ")[1].strip()
        done = lambda out: mock.Mock(returncode=0, stdout=out, stderr="")
        with mock.patch.object(feedback.shutil, "which", return_value="gh"), mock.patch.object(feedback.subprocess, "run", side_effect=[done("ada\n"), done("https://x/1\n")]) as run, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(feedback.main(["--family", str(self.folder), "send", self.draft(), "--code", code, "--by", "github"]), 0)
        self.assertIn("Sent as ada: https://x/1", out.getvalue())
        self.assertIn("The Oak family was typed in & it stopped.", run.call_args[1]["input"])

    def test_asked_once(self):
        self.assertIn("Nobody has asked yet", self.run_main("status")[1])
        self.run_main("asked")
        self.assertIn("Do not ask again", self.run_main("status")[1])
        self.run_main("asked", "no")
        self.assertIn("Do not ask again", self.run_main()[1])

    def test_a_draft_with_a_part_missing(self):
        self.assertIn("expected", self.run_main("check", self.draft(), text=DRAFT.replace("## Expected\nA book.\n", ""))[2])


if __name__ == "__main__":
    unittest.main()
