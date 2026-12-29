import json
import re
import sys
import unittest
from pathlib import Path

from broots import knowledge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ci"))
import countries  # noqa: E402


class CountriesTest(unittest.TestCase):
    def setUp(self):
        self.folders = sorted(path.parent for path in countries.MODULES.glob(f"*/{knowledge.MANIFEST}"))
        self.assertTrue(self.folders)

    def test_every_country_is_whole(self):
        for folder in self.folders:
            with self.subTest(folder.name):
                manifest = knowledge.load(folder)
                module = knowledge.Module(folder, manifest, "test")
                self.assertEqual((manifest["name"], module.problems(), module.unknown()), (folder.name, [], []))
                sources = json.loads((folder / "sources.json").read_text(encoding="utf-8"))
                self.assertEqual(countries.problems(sources), [])
                self.assertEqual((folder / "sources.md").read_text(encoding="utf-8"), countries.page(manifest["title"], sources), "run python3 ci/countries.py")

    def test_a_question_leads_to_the_country(self):
        for folder in self.folders:
            place = knowledge.load(folder)["places"][0][0]
            found = knowledge.answer(f"grandfather, a baker, lived in {place} about 1900", offline=True)
            self.assertIn(folder.name, [one["name"] for one in found["modules"]])

    def test_the_level_is_honest(self):
        one = {field: "x" for field in countries.FIELDS}
        one.update(url="https://example.org", checked="2026-12-29", records=["x"], level="opened", query="", example="")
        self.assertEqual(countries.problems([one]), [])
        self.assertTrue(countries.problems([{**one, "level": "searched"}]))
        searched = {**one, "level": "searched", "example": "3 results"}
        self.assertEqual(countries.problems([{**searched, "query": "surname Oak"}]), [])
        for lost in ("", "' '", "GET /graves?name=", "name=, place=Oak"):  # letters of another script were dropped on the way
            self.assertTrue(countries.problems([{**searched, "query": lost}]), lost)
        self.assertTrue(countries.problems([{**one, "example": "Smith: 3 results"}]))

    def test_original_letters_reach_the_agent(self):
        """The files are written in codes; the guide is read with the letters of the source, or a search finds nothing."""
        for folder in self.folders:
            for one in json.loads((folder / "sources.json").read_text(encoding="utf-8")):
                if one["level"] == "searched":
                    text = knowledge.read_guide(folder.name, "sources.md", "1-9999")
                    self.assertIn(f"searched for: {one['query']}", text)
                    self.assertNotRegex(text, r"\\u[0-9a-f]{4}")
        self.assertIn(countries.coded("\u0430"), "\\u0430")

    def test_a_shipped_name_is_taken(self):
        with self.assertRaisesRegex(ValueError, "comes with broots"):
            knowledge.not_shipped(self.folders[0].name)
        self.assertTrue(re.fullmatch(r"[a-z-]+", self.folders[0].name))


if __name__ == "__main__":
    unittest.main()
