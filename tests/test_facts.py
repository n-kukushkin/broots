import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ci"))
import facts  # noqa: E402


class FactsTest(unittest.TestCase):
    def test_a_number_is_filled_in_and_an_unknown_one_is_noticed(self):
        self.assertEqual("over <!--tests-->400<!--/--> tests", facts.filled("over <!--tests-->9<!--/--> tests", {"tests": "400"}))
        self.assertIn("?", facts.filled("<!--moons-->9<!--/-->", {}))

    def test_a_changed_program_names_its_documents_and_pictures(self):
        programs, pictures = facts.touched("", ["broots/inquiry.py", "tests/test_kin.py", "ci/check.py"])
        self.assertEqual(["broots/inquiry.py"], list(programs))
        self.assertIn("docs/COMMANDS.md", programs["broots/inquiry.py"])
        self.assertIn("PRIVACY.md", programs["broots/inquiry.py"])
        self.assertEqual(["ci/pictures.py, letter.png"], pictures)
        self.assertEqual(({}, []), facts.touched("", ["tests/test_kin.py", "docs/BOOK.md"]))

    def test_every_picture_rule_names_programs_that_exist(self):
        names = [path.relative_to(ROOT).as_posix() for path in (ROOT / "broots").glob("*.py")]
        for picture, pattern in facts.SHOWN.items():
            with self.subTest(picture):
                self.assertTrue(any(re.match(pattern, name) for name in names))


if __name__ == "__main__":
    unittest.main()
