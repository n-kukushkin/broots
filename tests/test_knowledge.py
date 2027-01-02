"""Modules of knowledge: the right guides for one sentence, none for a place that nobody knows, and a new module without touching broots."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from broots import knowledge

ISLAND = {"format": 1, "name": "island", "title": "The invented Isle of Kest",
          "places": [["kest", "kesta"], ["port amble"]], "unless": {"kest": ["canada"]},
          "guides": [{"file": "start.md", "use": "who kept records", "base": True},
                     {"file": "sea.md", "use": "sailors", "topics": ["sailor", "ship"], "years": [1800, 1900], "programs": ["tool.py"]},
                     {"file": "long.md", "use": "the harbour", "section": "Harbour", "places": ["port amble"]},
                     {"file": "trees.md", "use": "tree files", "topics": ["gedcom"], "anywhere": True}],
          "finder": {"program": "tool.py", "args": ["--limit", "{limit}"], "year": "--year", "words": [["sailor", "matros"]]},
          "look_for_new": ["*.md"], "ignore": {"README.md": "about the module"}}
TOOL = "import sys\nprint('found', *sys.argv[1:])\n"


class KnowledgeTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        change = patch.dict(os.environ, {"BROOTS_HOME": str(self.root / "home"), "BROOTS_UPSTREAM_DIR": str(self.root / "cache")})
        change.start()
        self.addCleanup(change.stop)
        self.module = self.root / "island"
        self.module.mkdir()
        for name, text in {"start.md": "# Start\n", "sea.md": "# Sea\n", "trees.md": "# Trees\n", "README.md": "", "tool.py": TOOL,
                           "long.md": "# Long\n## Town\ntext\n## Harbour books\none\n### More\ntwo\n## Last\n"}.items():
            (self.module / name).write_text(text, encoding="utf-8")
        self.manifest()

    def manifest(self, **changes):
        (self.module / knowledge.MANIFEST).write_text(json.dumps({**ISLAND, **changes}), encoding="utf-8")

    def run_it(self, function, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = function(list(args))
        return code, out.getvalue() + err.getvalue()

    def files(self, question, **options):
        result = knowledge.answer(question, offline=True, **options)
        return {one["name"]: [guide["file"] for guide in one["guides"]] for one in result["modules"]}

    def test_regional_specialist_can_require_both_place_and_topic(self):
        guide = dict(ISLAND["guides"][1], places=["port amble"], require_both=True)
        data = dict(ISLAND, guides=[guide])
        self.assertEqual(knowledge.shape(data), [])
        module = knowledge.Module(self.module, data, "island")
        self.assertIn("both place and topic", " ".join(knowledge.described(module)))
        for question in ("sailor records from Port Amble", "Port Amble in 1850, ship lists"):
            self.assertEqual(knowledge.choose(module, question)[0][0][1], guide)
        for question in ("Kest sailor", "Port Amble birth", "Port Amble sailor 1910"):
            self.assertFalse(knowledge.choose(module, question)[0], question)
        for invalid in (dict(places=[]), dict(topics=[]), dict(base=True),
                        dict(anywhere=True), dict(require_both="false")):
            self.assertTrue(knowledge.shape(dict(data, guides=[dict(guide, **invalid)])), invalid)
        del guide["require_both"]
        self.assertTrue(knowledge.choose(module, "Kest sailor")[0])
        self.assertTrue(knowledge.choose(module, "Port Amble birth")[0])

    def test_regional_guide_accepts_an_alias_but_respects_place_exclusions(self):
        guide = dict(ISLAND["guides"][1], places=["kest"], require_both=True)
        module = knowledge.Module(self.module, dict(ISLAND, guides=[guide]), "island")
        selected, _ = knowledge.choose(module, "ship Kesta")
        self.assertEqual(selected[0][2], ["kesta", "ship"])
        self.assertFalse(knowledge.choose(module, "ship Kesta Canada Port Amble")[0])

    def test_a_new_module_works_without_a_change_in_broots(self):
        self.assertEqual(self.files("a sailor of Kest"), {})
        self.assertEqual(self.run_it(knowledge.manage, "check", str(self.module))[0], 0)
        self.assertEqual(self.run_it(knowledge.manage, "add", str(self.module))[0], 0)
        self.assertEqual(self.files("a sailor of Kest"), {"island": ["sea.md", "start.md"]})
        self.assertIn("island: The invented Isle", self.run_it(knowledge.manage, "list")[1])
        self.assertEqual(self.run_it(knowledge.manage, "remove", "island")[0], 0)
        self.assertEqual(self.files("a sailor of Kest"), {})

    def test_only_what_fits_is_named(self):
        knowledge.add(str(self.module))
        self.assertEqual(self.files("a sailor of Kest, 1950"), {"island": ["start.md"]})  # other years
        self.assertEqual(self.files("a sailor of Kest in Canada"), {})  # another Kest
        self.assertEqual(self.files("a sailor of Osaka"), {})
        self.assertEqual(self.files("I have a gedcom file")["island"], ["trees.md"])
        self.assertEqual(self.files("the kestrel"), {})
        lines = next(one for one in knowledge.answer("Port Amble", offline=True)["modules"][0]["guides"] if one["file"] == "long.md")["lines"]
        self.assertEqual(lines, [4, 7])

    def test_programs_run_only_when_allowed(self):
        knowledge.add(str(self.module))
        one = knowledge.answer("a sailor of Kest, 1850", offline=True)["modules"][0]
        self.assertNotIn("catalogue", one)
        self.assertEqual(one["guides"][0]["programs"], [])
        knowledge.add(str(self.module), programs=True)
        one = knowledge.answer("a sailor of Kest, 1850", limit=3, offline=True)["modules"][0]
        self.assertEqual(one["catalogue"]["answer"], "found --limit 3 --year 1850 kest kesta sailor matros")

    def test_mistakes_of_a_module_are_named(self):
        self.manifest(guides=[{"file": "gone.md", "use": "x", "base": True}, {"file": "long.md", "use": "x", "section": "Nowhere", "base": True},
                              {"file": "a/../../secret.md", "use": "x", "base": True}])
        code, said = self.run_it(knowledge.manage, "check", str(self.module))
        self.assertEqual(code, 1)
        for part in ("gone.md: there is no such guide", "no section", "a/../../secret.md: there is no such guide", "sea.md is not mentioned"):
            self.assertIn(part, said)
        self.assertEqual(self.run_it(knowledge.manage, "add", str(self.module))[0], 2)
        self.manifest(guides=[{"file": "sea.md", "use": "x"}])
        self.assertIn("say when it helps", self.run_it(knowledge.manage, "check", str(self.module))[1])
        self.manifest(name="kinship")
        self.assertIn("comes with broots", self.run_it(knowledge.manage, "add", str(self.module))[1])

    def test_a_repository_needs_a_fixed_version(self):
        self.assertIn("--ref", self.run_it(knowledge.manage, "add", "https://example.com/x.git")[1])

    def test_the_record_gives_the_places(self):
        record = self.root / "family.md"
        record.write_text("# F\n## People\n### P-1 Ada\n- living: no\n- born: 1850, Port Amble [S-1]\n- fact: She was a ship's cook\n"
                          "## Sources\n### S-1 Entry\n- kind: document\n- place: Port Amble\n", encoding="utf-8")
        knowledge.add(str(self.module))
        code, said = self.run_it(knowledge.main, "--family", str(record), "--person", "P-1", "--offline")
        self.assertEqual(code, 0)
        self.assertIn("--open island long.md 4-7", said)
        self.assertIn("## Harbour books\none", self.run_it(knowledge.main, "--open", "island", "long.md", "4-7")[1])
        for wrong in (["island"], ["island", "../secret"], ["island", "long.md", "x"], ["nobody", "long.md"]):
            self.assertEqual(self.run_it(knowledge.main, "--open", *wrong)[0], 2)
        self.assertIn("sea.md", said)
        self.assertEqual(self.run_it(knowledge.main)[0], 2)

    def test_a_broken_manifest_is_named_and_stops_nothing(self):
        for wrong in ([], {"format": 1}, {**ISLAND, "guides": 5}, {**ISLAND, "guides": [{"file": 5, "use": "x", "base": True}]}, {**ISLAND, "places": ["kest"]},
                      {**ISLAND, "guides": [{"file": "x;touch y;.md", "use": "x", "base": True}]}, {**ISLAND, "finder": {"program": "../tool.py"}}, {**ISLAND, "unless": 3},
                      {**ISLAND, "finder": {"program": None}}, {**ISLAND, "look_for_new": ["."]}):
            self.manifest()
            knowledge.add(str(self.module), programs=True)
            (self.module / knowledge.MANIFEST).write_text(json.dumps(wrong), encoding="utf-8")
            self.assertEqual(self.run_it(knowledge.manage, "check", str(self.module))[0], 1, wrong)
            self.assertEqual(self.run_it(knowledge.manage, "add", str(self.module))[0], 2, wrong)
            code, said = self.run_it(knowledge.main, "--offline", "a sailor of Kest")
            self.assertEqual(code, 0, wrong)
            self.assertIn("not used", said)
            self.assertEqual(self.run_it(knowledge.manage, "list")[0], 0)

    def test_a_program_of_a_module_runs_only_from_its_folder_and_only_when_allowed(self):
        (self.root / "outside.py").write_text("print('out')", encoding="utf-8")
        knowledge.add(str(self.module))
        self.assertEqual(self.run_it(knowledge.manage, "run", "island", "--", "tool.py")[0], 2)
        knowledge.add(str(self.module), programs=True)
        self.assertEqual(self.run_it(knowledge.manage, "run", "island", "--", "tool.py")[0], 0)
        self.assertEqual(self.run_it(knowledge.manage, "run", "island", "--", "../outside.py")[0], 2)
        self.manifest(finder={"program": "a/../../outside.py"})
        self.assertNotIn("catalogue", knowledge.answer("a sailor of Kest", offline=True)["modules"][0])

    def test_a_question_nobody_knows_leads_to_the_general_way(self):
        self.assertIn("any-country.md", self.run_it(knowledge.main, "--offline", "born in Osaka, Japan, 1890")[1])


class KinshipRoutesTest(unittest.TestCase):
    """The file about kinship, without kinship itself."""
    def setUp(self):
        self.data = json.loads((knowledge.SHIPPED / "kinship.json").read_text(encoding="utf-8"))
        self.module = knowledge.Module(None, self.data, "test")

    def first(self, question):
        return [guide["file"].split("/")[-1] for _, guide, _ in knowledge.choose(self.module, question)[0]]

    def test_the_file_is_sound(self):
        self.assertEqual(knowledge.shape(self.data), [])
        self.assertIn("unles", " ".join(knowledge.shape({**self.data, "unles": {}})))  # a misspelled word must not pass in silence

    def test_one_sentence_of_a_beginner_finds_its_guide(self):
        for question, guide in {
            "my great-grandfather Stepan, Tambov province, was taken prisoner in 1915": "ww1-search.md",
            "Jewish family from Vitebsk, emigrated 1905": "yizkor-books.md",
            "Lutheran, born 1870 near Tartu": "estonia.md",
            "Greek Catholic peasants near Lemberg, 1840": "habsburg-galicia-bukovina.md",
            "grandmother from Riga, 1901": "latvia.md",
            "taught at a village school in Omsk region, 1959": "soviet-teachers.md",
            "peasants of Poltava, revision list of 1811": "regional-source-routes.md",
            "Kuban Cossack, 1850": "kuban-black-sea-cossacks.md",
            "deported from Grozny, Chechen family, 1944": "chechnya-deportation.md",
            "taken to Germany as an Ostarbeiter from Kharkiv in 1942": "germany-forced-labour.md",
        }.items():
            self.assertIn(guide, self.first(question), question)
            self.assertLessEqual(len(self.first(question)), knowledge.MOST)

    def test_other_countries_are_left_to_other_modules(self):
        for question in ("born in Naples, Italy, 1890", "from Galicia, Spain, 1890", "Odessa, Texas, 1920", "Mendoza, Argentina", "Tabriz, Iran, 1932", "Osaka, Japan"):
            self.assertEqual(self.first(question), [], question)


if __name__ == "__main__":
    unittest.main()
