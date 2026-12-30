import importlib.util
import unittest
from pathlib import Path
from unittest import mock

from letters import cyr

SPEC = importlib.util.spec_from_file_location("check", Path(__file__).resolve().parent.parent / "ci" / "check.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


class EnglishOnlyTest(unittest.TestCase):
    def test_this_repository_is_in_english(self):
        self.assertEqual(check.problems(), [])

    def test_foreign_text_is_found(self):
        for text in (cyr("a line with ~odno slovo~"), "caf\u00e9", "born \u06f1\u06f3", "hijo de Luis y de la viuda, con sus hijos que por los campos",
                     "der Sohn und "
                     "die Tochter mit dem Vater", "On ne znal, chto eto ego syn i doch"):
            self.assertIsNotNone(check.foreign(text), ascii(text))

    def test_english_passes(self):
        for text in ("Don\u2019t stop \u2013 \u201cgo on\u201d \u2192 the end", "He may die on the way, or come per ship from Santa Fe",
                     "Los Angeles, Las Vegas and El Paso are towns", "Anna Petrovna Lesnaya of Zarechye"):
            self.assertIsNone(check.foreign(text), ascii(text))

    def test_translated_copies_and_codes_are_found(self):
        for name in ("README.ru.md", "docs/QUICKSTART.es.md", "docs/fr/start.md", "locale/x.json", "book_pt-BR.html"):
            self.assertTrue(check.LOCALIZED.search(name), name)
        for name in ("README.md", "docs/it-works.md", "broots/registers/person-register.csv"):
            self.assertFalse(check.LOCALIZED.search(name), name)
        self.assertTrue(check.CODES.search("\\" + "u0430"))

    def test_a_module_may_hold_names_in_other_scripts_but_no_text(self):
        word = "\\" + "u0430" + "\\" + "u0431"
        self.assertTrue(check.search_words("broots/modules/x.json", f'["riga", "{word}", "{word} {word}"]'))
        self.assertFalse(check.search_words("broots/modules/x.json", f'"use": "{word} {word} {word} {word}"'))
        self.assertTrue(check.search_words("evals/cases/told-x.json", f'"{word} {word} {word} {word}"'))
        self.assertFalse(check.search_words("broots/registers/x.json", f'"{word}"'))

    def test_commits_of_others_keep_their_address(self):
        line = "history, commit 0a930f500f84:3: email address"
        for me, expected in (("somebody@example.org", True), ("1+x@users.noreply.github.com", False)):
            mail = "1+x@users.noreply.github.com"
            raw = f"tree 1\nparent 2\nauthor X <{mail}> 1 +0000\ncommitter X <{mail}> 1 +0000\n\nWrite to somebody"
            with mock.patch.object(check, "git", side_effect=lambda *args: raw if args[0] == "cat-file" else me + "\n" if args[0] == "config" else mail + "\n"):
                self.assertEqual(check.theirs(line), expected)
                self.assertFalse(check.theirs(line.replace(":3:", ":6:")), "an address in the message is never excused")

    def test_only_the_fields_of_github_in_a_merge_are_excused(self):
        mail, github = "1+x@users.noreply.github.com", "noreply" + "@github.com"
        raw = f"tree 1\nparent 2\nauthor X <{mail}> 1 -0300\ncommitter GitHub <{github}> 1 -0300\n\nWrite to somebody"
        with mock.patch.object(check, "git", side_effect=lambda *args: raw if args[0] == "cat-file" else (github if args[2:3] == ("--format=%ce",) else mail) + "\n"):
            for place, expected in ((":3: email address", False), (":4: email address", True), (":6: email address", False), (": time zone other than +0000", True)):
                self.assertEqual(expected, check.theirs("history, commit 0a930f500f84" + place), place)
        self.assertFalse(check.theirs("README.md:3: email address"))

    def test_keys_are_found(self):
        for text in ("gh" "p_" + "a1B2" * 9, "sk_" "live_" + "x9" * 12, "-----BEGIN " "RSA PRIVATE KEY-----"):
            self.assertTrue(check.SECRET.search(text))
        self.assertFalse(check.SECRET.search("the task_live_in_a_very_long_name of a risk-management plan"))

    def test_a_country_guide_must_be_checkable(self):
        template = (check.ROOT / "broots/guides/countries/TEMPLATE.md").read_text(encoding="utf-8")
        self.assertTrue(check.country_problems("x", template))
        good = (template.replace("Checked: YEAR-MONTH-DAY by NAME. Tried on: one", "Checked: 2026-12-29 by somebody. Tried on: one")
                .replace("- link: https://", "- link: https://example.org").replace("- checked: YEAR-MONTH-DAY", "- checked: 2026-12-29"))
        self.assertEqual(check.country_problems("x", good), [])
        self.assertEqual(len(check.country_problems("x", good.replace("- link: https://example.org\n", ""))), 1)

    def test_broken_links_are_found(self):
        self.assertIsNone(check.link_problem("README.md", "docs/BOOK.md#living-people"))
        self.assertIsNone(check.link_problem("README.md", "https://example.org/x"))
        for target in ("docs/NONE.md", "docs/BOOK.md#none", "https://github.com/n-kukushkin/broots/blob/main/README.ru.md"):
            self.assertIsNotNone(check.link_problem("README.md", target), target)


if __name__ == "__main__":
    unittest.main()
