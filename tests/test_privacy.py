import contextlib
import io
import json
import os
import subprocess
import tempfile
import unicodedata
import unittest
import urllib.parse
from pathlib import Path

from broots import privacy
from letters import cyr


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        self.root.mkdir()
        self.terms = Path(temporary.name) / "terms.txt"
        self.terms.write_text(cyr("# fictional\n~Zernov~\n~Krasnosel^e~\n"), encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def scan(self, name, body, *extra):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = privacy.main(["--root", str(self.root), "--terms", str(self.terms), *extra])
        return code, out.getvalue()

    def git(self, *args, zone="+0000", author="Someone"):
        stamp = "1700000000 " + zone
        environment = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        subprocess.run(["git", "-C", str(self.root), "-c", f"user.name={author}", "-c", "user.email=a@example.com", *args],
                       check=True, capture_output=True, env=environment)

    def commit(self, message="ok", **options):
        self.git("add", "-A")
        self.git("commit", "-qm", message, **options)

    def test_clean_text_passes(self):
        self.assertEqual(self.scan("a.md", "A fictional family, name@example.com, F-9999/88/7")[0], 0)

    def test_inflected_surname_and_yo_are_found_without_printing_them(self):
        for text in (cyr("~zapis^ o Zernovoj~"), cyr("~ZERNOVA~"), cyr("~Zyornov~"), cyr("1868_~rozhd~_~Zernov~_x.jpg"), unicodedata.normalize("NFD", cyr("~Zyornov~")),
                     cyr("\\u0417\\u0435~rnov~"), urllib.parse.quote(cyr("x/~Zernov~")), cyr("~Ze~\u0301~rnov~"), cyr("~Zer~\u00ad~nov~"), cyr("~Zer~\u200b~nov~"),
                     json.dumps(cyr("~data~\n~Zernov~")), json.dumps(cyr("~data~\r\n~Zernov~"), ensure_ascii=False), cyr("~data~\\t~Zernov~")):
            with self.subTest(text=text):
                code, out = self.scan("a.md", "ok\n" + text)
                self.assertEqual(code, 1)
                self.assertIn("a.md:2: private term", out)
                self.assertNotIn(cyr("~erno~"), out.casefold())

    def test_generic_leaks_untracked_files_and_binaries(self):
        for body in ("/Users/" + "someone/x", "someone" + "@mail.test", "+7 900 " + "123-45-67", "8 900 " + "123-45-67", cyr("~pochta~") + cyr("@~primer~.~rf~"), b"\xff\xd8\xff\x00"):
            with self.subTest(body=body):
                self.assertEqual(self.scan("b.txt", body)[0], 1)

    def test_file_and_folder_names_are_checked_and_masked(self):
        for name in (cyr("~Zernov~.txt"), cyr("1868_~Zernov~.md"), cyr("~Zernov~/a.md")):
            with self.subTest(name=name):
                code, out = self.scan(name, "ok")
                self.assertEqual(code, 1)
                self.assertNotIn(cyr("~Zernov~"), out)
                (self.root / name).unlink()

    def test_links_are_checked_and_a_link_to_a_folder_is_not_an_error(self):
        os.symlink("..", self.root / "folder")
        self.assertEqual(self.scan("a.md", "ok")[0], 0)
        os.symlink(cyr("../~Zernov~"), self.root / "link")
        self.assertEqual(self.scan("a.md", "ok")[0], 1)

    def test_staged_text_is_checked_even_if_the_file_was_cleaned(self):
        self.scan("a.md", cyr("~Zernov~"))
        self.git("add", "a.md")
        code, out = self.scan("a.md", "ok")
        self.assertEqual((code, "(staged)" in out), (1, True))

    def test_a_subfolder_does_not_narrow_the_check(self):
        self.scan("a.md", cyr("~Zernov~"))
        self.scan("docs/b.md", "ok")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(privacy.main(["--root", str(self.root / "docs"), "--terms", str(self.terms)]), 1)

    def test_history_keeps_what_was_deleted_or_renamed(self):
        self.scan("a.md", cyr("~Zernov~"))
        self.scan(cyr("~Krasnosel^e~.md"), "ok")
        self.commit()
        (self.root / cyr("~Krasnosel^e~.md")).unlink()
        self.scan("a.md", "ok")
        self.commit()
        code, out = self.scan("a.md", "ok")
        self.assertEqual((code, out.count("history, ")), (1, 2))
        self.assertEqual(self.scan("a.md", "ok", "--no-history")[0], 0)

    def test_message_author_and_time_zone_are_checked(self):
        cases = [(dict(message="ok"), 0), (dict(message=cyr("~O Zernove~")), 1), (dict(author=cyr("~Zernov~")), 1), (dict(zone="+0900"), 1)]
        for number, (options, expected) in enumerate(cases):
            with self.subTest(options=options):
                self.scan(f"{number}.md", str(number))
                self.commit(**options)
                self.assertEqual(self.scan("a.md", "ok")[0], expected)
                if expected:
                    self.git("update-ref", "HEAD", "HEAD~1")

    def test_a_patch_is_checked_for_its_time_zone(self):
        patch = self.root.parent / "x.patch"
        for zone, expected in (("+0000", 0), ("+0900", 1)):
            patch.write_text(f"Date: Sun, 27 Dec 2026 11:00:00 {zone}\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(privacy.main(["--terms", str(self.terms), str(patch)]), expected)

    def test_a_folder_is_checked_without_git(self):
        folder = self.root / "family"
        (folder / "ideas").mkdir(parents=True)
        (folder / ".gitignore").write_text("*\n", encoding="utf-8")
        (folder / "ideas" / "text.md").write_text(cyr("About ~Zernov~\n"), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(privacy.main(["--terms", str(self.terms), str(folder)]), 1)
        self.assertIn("checked 2 items, 1 findings", out.getvalue())

    def test_nothing_checked_is_not_a_pass(self):
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("*\n", encoding="utf-8")
        (self.root / "text.md").write_text(cyr("About ~Zernov~\n"), encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(privacy.main(["--terms", str(self.terms), "--root", str(self.root), "--no-history"]), 2)
        self.assertIn("no file was checked", err.getvalue())

    def test_utf8_signature_does_not_hide_a_pattern_or_turn_a_comment_into_a_term(self):
        self.terms.write_text("re:Sample(ton|ville)\n", encoding="utf-8-sig")
        code, report = self.scan("a.md", "Sampleton")
        self.assertEqual(code, 1)
        self.assertNotIn("Sampleton", report)
        self.terms.write_text("# no terms yet\n", encoding="utf-8-sig")
        self.assertEqual(self.scan("a.md", "Other")[0], 2)

    def test_patterns_and_a_list_with_yo_work(self):
        self.terms.write_text(cyr("~Zyornov~\nre:\\bI\\d{6}\\b\n"), encoding="utf-8")
        for text in (cyr("~Zernov~"), "I123456"):
            self.assertEqual(self.scan("a.md", text)[0], 1)

    def test_the_list_itself_may_not_be_in_the_repository(self):
        self.terms = self.root / "terms.txt"
        self.terms.write_text(cyr("~Zernov~\n"), encoding="utf-8")
        self.assertEqual(self.scan("a.md", "ok")[0], 2)

    def test_missing_or_empty_list_is_not_a_pass(self):
        self.terms.write_text("# nothing\n", encoding="utf-8")
        self.assertEqual(self.scan("a.md", "ok")[0], 2)
        self.assertEqual(privacy_exit_without_terms(self.root), 2)


def privacy_exit_without_terms(root):
    with contextlib.redirect_stderr(io.StringIO()):
        return privacy.main(["--root", str(root), "--terms", ""])


class PhoneTest(unittest.TestCase):
    def test_a_formal_date_is_no_phone_number(self):
        phone = privacy.GENERIC["phone number"]
        self.assertFalse(phone.search('"formal": "+1850-03-03"'))
        self.assertTrue(phone.search("+" + "1 555 010 0199"))
        self.assertTrue(phone.search("+" + "1555-010-0199"))


if __name__ == "__main__":
    unittest.main()
