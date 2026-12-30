"""A tree on its way out and into another broots. Invented families, some of them made by chance."""
import contextlib
import io
import json
import random
import tempfile
import unittest
from pathlib import Path

from broots import exchange, gedcom, tree
from test_tree import OAK, packed

OLD = Path(__file__).resolve().parent.parent / "examples" / "old-archive" / "tree.ged"
ZOE = """0 @I4@ INDI
1 NAME Zoe /Oak/
1 SEX F
1 FAMC @F1@
"""


def by_chance(chance, size):
    """A file with families of any size, half families and parents married twice."""
    people, families = {n: [] for n in range(size)}, []
    for number in range(size):
        older = range(number + 1, size)
        children = [child for child in range(number) if not any(kind == "FAMC" for kind, _ in people[child])]
        parents = [number] + chance.sample(list(older), min(len(older), chance.choice([0, 1, 1])))
        children = chance.sample(children, min(len(children), chance.choice([0, 1, 2, 3])))
        if chance.random() < 0.7 and (children or len(parents) > 1):
            families.append((parents, children))
            for one in parents:
                people[one].append(("FAMS", len(families)))
            for child in children:
                people[child].append(("FAMC", len(families)))
    lines = ["0 HEAD", "1 GEDC", "2 VERS 5.5.1", "1 CHAR UTF-8"]
    for number, ties in people.items():
        lines += [f"0 @I{number}@ INDI", f"1 NAME Name{number} /Oak/", "1 BIRT", f"2 DATE {1990 - 5 * number}", *(f"1 {kind} @F{family}@" for kind, family in ties)]
    for number, (parents, children) in enumerate(families, 1):
        lines += [f"0 @F{number}@ FAM", *(f"1 {kind} @I{one}@" for kind, one in zip(("HUSB", "WIFE"), parents)), *(f"1 CHIL @I{child}@" for child in children), "1 MARR", "2 PLAC Little Bay"]
    return "\n".join([*lines, "0 TRLR", ""])


class ExchangeTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder, self.files = Path(place.name), 0

    def run_tree(self, name, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tree.main(["--tree", str(self.folder / name), *map(str, args)])
        return code, out.getvalue(), err.getvalue()

    def ok(self, name, *args):
        code, out, err = self.run_tree(name, *args)
        self.assertEqual(0, code, err)
        return out + err

    def file(self, text):
        self.files += 1
        path = self.folder / f"{self.files}.ged"
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
        return path

    def out(self, name, *args):
        self.files += 1
        path = self.folder / f"{self.files}.ged"
        self.ok(name, "export", path, *args)
        return path

    def tables(self, name):
        return {table: (self.folder / name / f"{table}.csv").read_text(encoding="utf-8") for table in tree.COLUMNS}

    def ties(self, name):
        """{(parent, child)} that a reader of the tree takes for a family."""
        return {(row["parent_or_partner"], row["person"]) for row in tree.Tree.load(self.folder / name).links if row["type"] == "parent-of" and row["status"] != "contradicted"}

    def test_a_rejected_parent_does_not_come_back(self):
        self.ok("a", "import", OLD)
        self.ok("a", "set", "P-2 P-1", "--status", "contradicted", "--why", "another man of that name")
        for name, args in (("b", ()), ("c", ("--plain",))):
            self.ok(name, "import", self.out("a", *args))
            line = self.ok(name, "line", "P-1")
            self.assertNotIn("Stepan", line)
            self.assertNotIn("Prokofy", line)
            self.assertIn("Maria", line)
        self.assertEqual(self.tables("a"), self.tables("b"))
        self.assertIn("another man of that name", self.ok("b", "show", "P-1"))

    def test_the_other_child_keeps_both_parents(self):
        self.ok("a", "import", self.file(OAK.replace("1 CHIL @I1@\n", "1 CHIL @I1@\n1 CHIL @I4@\n").replace("0 @F1@", ZOE + "0 @F1@")))
        self.ok("a", "set", "P-2 P-1", "--status", "contradicted", "--why", "x")
        self.ok("b", "import", self.out("a", "--plain"))
        self.assertEqual({("P-3", "P-1"), ("P-2", "P-4"), ("P-3", "P-4")}, self.ties("b"))
        self.assertIn(" 0 problems", self.ok("b", "check"))

    def test_the_source_export_is_what_came_in(self):
        self.ok("a", "import", self.file(OAK))
        self.ok("a", "set", "T-4", "--date", "1900", "--why", "x")
        self.ok("a", "set", "T-5", "--remove", "--why", "x")
        self.ok("a", "set", "P-2 P-1", "--status", "contradicted", "--why", "x")
        self.ok("a", "add", "Eli /Oak/", "--why", "x")
        self.ok("a", "link", "P-4", "parent-of", "P-2", "--why", "x")
        self.assertEqual(packed(OAK.encode()), packed(self.out("a", "--as", "source").read_bytes()))

    def test_the_verified_export_holds_only_what_is_proven(self):
        self.ok("a", "import", self.file(OAK))
        self.ok("a", "set", "P-3 P-1", "--status", "corroborated", "--source", "S-1;S-2", "--why", "x")
        self.ok("a", "set", "T-4", "--status", "single-source", "--source", "S-1", "--why", "x")
        text = self.out("a", "--as", "verified").read_text(encoding="utf-8")
        self.assertIn("12 MAY 1901", text)
        self.assertIn("single-source, source S-1 of the family record", text)
        for other in ("Ben", "1950", "1899", "_BROOTS", "DEAT"):
            self.assertNotIn(other, text)
        self.ok("b", "import", self.file(text))
        self.assertEqual(1, len(self.ties("b")))
        self.assertIn(" 0 problems", self.ok("b", "check"))

    def test_another_program_changed_or_damaged_the_file(self):
        self.ok("a", "import", self.file(OAK))
        self.ok("a", "set", "P-2 P-1", "--status", "contradicted", "--why", "another man")
        self.ok("a", "set", "T-4", "--status", "single-source", "--source", "S-1", "--why", "read")
        self.ok("a", "say", "P-1", "OCCU", "--value", "miller", "--why", "told")
        miller = next(fact["fact_id"] for fact in tree.Tree.load(self.folder / "a").facts if fact["kind"] == "OCCU")
        self.ok("a", "set", miller, "--status", "contradicted", "--why", "of a namesake")
        text = self.out("a").read_text(encoding="utf-8")
        changed = self.file(text.replace("0 TRLR", "0 @I9@ INDI\n1 NAME New /Oak/\n0 TRLR"))
        said = self.ok("b", "import", changed)
        self.assertIn("another program changed", said)
        self.assertIn("another man", said)
        self.assertIn("miller: contradicted. of a namesake", said)
        self.assertEqual({("P-3", "P-1")}, self.ties("b"))
        self.assertEqual("single-source", next(fact["status"] for fact in tree.Tree.load(self.folder / "b").facts if fact["kind"] == "BIRT"))
        self.assertIn("folder of its own", self.run_tree("a", "compare", changed)[2])
        self.assertIn("damaged", self.ok("c", "import", self.file(text.replace("another man", "a man"))))
        self.assertEqual({("P-3", "P-1")}, self.ties("c"))

    def test_decisions_go_from_one_installation_to_the_other(self):
        self.ok("a", "import", self.file(OAK))
        self.ok("b", "import", self.file(OAK))
        self.ok("a", "set", "P-2 P-1", "--status", "contradicted", "--why", "another man")
        self.ok("a", "set", "T-4", "--status", "single-source", "--source", "S-1", "--why", "read")
        self.ok("a", "set", "P-3 P-1", "--status", "single-source", "--source", "S-1", "--why", "read")
        self.ok("a", "add", "Eli /Oak/", "--status", "hypothesis", "--why", "told in a")
        self.ok("b", "set", "P-3 P-1", "--status", "hypothesis", "--why", "b is not sure")
        self.ok("b", "add", "Zoe /Reed/", "--why", "told in b")
        file = self.out("a")
        found = json.loads(self.ok("b", "compare", file, "--json"))
        self.assertEqual(["decision"] * 3, [one["change"] for one in found if one["change"] != "new"])
        self.assertEqual([True], [one["conflict"] for one in found if one["theirs"][2] == "read" and one["kind"].startswith("parent-of")])
        self.assertIn("1 left", self.ok("b", "take", file, "--all"))
        self.assertEqual({("P-3", "P-1")}, self.ties("b"))
        now = tree.Tree.load(self.folder / "b")
        self.assertEqual(["Zoe Reed", "Eli Oak"], [row["name"] for row in now.people[3:]])
        self.assertEqual("b is not sure", next(row["why"] for row in now.links if row["parent_or_partner"] == "P-3"))
        self.assertEqual("told in a", next(fact["why"] for fact in now.facts if fact["value"] == "Eli /Oak/"))
        self.assertEqual([("decision", True)], [(one["change"], one["conflict"]) for one in json.loads(self.ok("b", "compare", file, "--json"))])
        self.ok("a", "link", "P-4", "parent-of", "P-2", "--why", "told in a")
        self.ok("b", "take", self.out("a"), "--all")
        self.assertIn(("P-5", "P-2"), self.ties("b"))
        self.assertIn(" 0 problems", self.ok("b", "check"))

    def test_a_rejected_couple_does_not_come_back(self):
        self.ok("a", "import", self.file(OAK.replace("1 FAMC @F1@", "1 FAMC @F1@\n2 PEDI ADOPTED")))
        self.ok("a", "set", "P-2 P-3", "--status", "contradicted", "--why", "never lived together")
        self.ok("b", "import", self.out("a", "--plain"))
        links = tree.Tree.load(self.folder / "b").links
        self.assertEqual([("P-2", "parent-of", "P-1", "adoptive"), ("P-3", "parent-of", "P-1", "adoptive")], sorted((row["parent_or_partner"], row["type"], row["person"], row["role"]) for row in links))
        self.assertIn(" 0 problems", self.ok("b", "check"))
        self.ok("c", "import", self.out("a"))
        self.assertEqual(self.tables("a"), self.tables("c"))

    def test_a_couple_that_is_not_proven_is_named_as_such(self):
        self.ok("a", "import", self.file(OAK))
        for pair in ("P-2 P-1", "P-3 P-1"):
            self.ok("a", "set", pair, "--status", "single-source", "--source", "S-1", "--why", "x")
        text = self.out("a", "--as", "verified").read_text(encoding="utf-8")
        self.assertIn("That they were a couple is not proven", text)
        self.assertNotIn("MARR", text)
        self.ok("a", "set", "P-2 P-3", "--status", "single-source", "--source", "S-1", "--why", "x")
        self.assertNotIn("a couple is not proven", self.out("a", "--as", "verified").read_text(encoding="utf-8"))

    def test_what_they_took_out_stays_as_a_decision(self):
        for name in ("a", "b"):
            self.ok(name, "import", self.file(OAK))
        self.ok("a", "set", "T-4", "--date", "1902", "--why", "misread")
        self.ok("a", "set", "T-4", "--remove", "--why", "of a namesake")
        file = self.out("a")
        self.assertEqual(["decision"], [one["change"] for one in json.loads(self.ok("b", "compare", file, "--json"))])
        self.ok("b", "take", file, "--all")
        self.assertEqual([("removed", "of a namesake")], [(fact["status"], fact["why"]) for fact in tree.Tree.load(self.folder / "b").facts if fact["fact_id"] == "T-4"])
        self.assertEqual([], json.loads(self.ok("b", "compare", file, "--json")))

    def test_what_they_took_out_is_known_also_where_it_never_was(self):
        self.ok("a", "import", self.file(OAK))
        self.ok("a", "set", "T-4", "--remove", "--why", "of a namesake")
        without = self.file(OAK.replace("1 BIRT\n2 DATE 12 MAY 1901\n2 PLAC Little Bay\n2 _WEIRD kept\n", ""))
        self.ok("b", "import", without)
        file = self.out("a")
        self.ok("b", "take", file, "--all")
        self.assertEqual([("removed", "of a namesake")], [(fact["status"], fact["why"]) for fact in tree.Tree.load(self.folder / "b").facts if fact["kind"] == "BIRT"])
        self.assertEqual([], json.loads(self.ok("b", "compare", file, "--json")))
        self.assertEqual([], json.loads(self.ok("b", "compare", self.file(OAK), "--json")))  # and the old file does not bring it back

    def test_what_proves_an_adoption_proves_no_birth(self):
        adopted = OAK.replace("1 FAMC @F1@", "1 FAMC @F1@\n2 PEDI ADOPTED")
        self.ok("a", "import", self.file(adopted))
        self.ok("a", "set", "P-3 P-1", "--status", "corroborated", "--source", "S-1;S-2", "--why", "the court paper")
        text = self.out("a").read_text(encoding="utf-8")
        said = self.ok("b", "import", self.file(text.replace("2 PEDI ADOPTED", "2 PEDI BIRTH", 1)))
        self.assertIn("parent-of Ada Oak (adoptive): corroborated. the court paper", said)
        self.assertEqual({("", "imported")}, {(row["role"], row["status"]) for row in tree.Tree.load(self.folder / "b").links if row["type"] == "parent-of"})
        self.ok("a", "take", self.file(OAK), "--all")
        now = next(row for row in tree.Tree.load(self.folder / "a").links if row["parent_or_partner"] == "P-3")
        self.assertEqual(("", "imported", ""), (now["role"], now["status"], now["source_ids"]))
        self.assertIn("as adoptive it was: corroborated", now["why"])

    def test_families_by_chance(self):
        for seed in range(60):
            chance = random.Random(seed)
            text = by_chance(chance, chance.randint(3, 14))
            self.ok(f"a{seed}", "import", self.file(text))
            one = tree.Tree.load(self.folder / f"a{seed}")
            for row in one.links:
                row["status"], row["source_ids"] = chance.choice([("imported", ""), ("contradicted", ""), ("corroborated", "S-1;S-2")])
            wanted = {(row["parent_or_partner"], row["person"]) for row in one.links if row["type"] == "parent-of" and row["status"] != "contradicted"}
            couples = {frozenset((row["parent_or_partner"], row["person"])) for row in one.links if row["type"] == "spouse-of" and row["status"] != "contradicted"}
            proven = {(one.people[int(row["parent_or_partner"][2:]) - 1]["name"], one.people[int(row["person"][2:]) - 1]["name"]) for row in one.links
                      if row["type"] == "parent-of" and row["status"] == "corroborated"}
            with self.subTest(seed=seed):
                self.assertEqual(packed(text.encode()), packed(gedcom.write(exchange.source(one))))
                for plain in (False, True):
                    path = self.file(gedcom.write(exchange.research(one, plain)))
                    self.ok(f"b{seed}{plain}", "import", path)
                    self.assertEqual(wanted, self.ties(f"b{seed}{plain}"))
                    self.assertEqual(couples, {frozenset((row["parent_or_partner"], row["person"])) for row in tree.Tree.load(self.folder / f"b{seed}{plain}").links if row["type"] == "spouse-of" and row["status"] != "contradicted"})
                    self.assertIn(" 0 problems", self.ok(f"b{seed}{plain}", "check"))
                self.assertEqual([row["status"] for row in one.links], [row["status"] for row in tree.Tree.load(self.folder / f"b{seed}False").links])
                self.ok(f"v{seed}", "import", self.file(gedcom.write(exchange.verified(one))))
                sure = tree.Tree.load(self.folder / f"v{seed}")
                names = {row["person_id"]: row["name"] for row in sure.people}
                self.assertEqual(proven, {(names[row["parent_or_partner"]], names[row["person"]]) for row in sure.links if row["type"] == "parent-of"})
                self.assertIn(" 0 problems", self.ok(f"v{seed}", "check"))


if __name__ == "__main__":
    unittest.main()
