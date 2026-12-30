"""Who is who, seen from the one who tells."""
import contextlib
import io
import json
import tempfile
import types
import unittest
from pathlib import Path

from broots import kin
from broots.research import open_case

FAMILY = """# Family record

## People
### P-1 The person who tells
- living: yes
- parent: P-2 [S-1]
- parent: P-9 [S-1]
- spouse: P-12 [S-1]

### P-2 Gennady
- living: unknown
- parent: P-3 [S-1]
- parent: P-4 [S-1]

### P-3 Antonina
- living: unknown
- parent: P-7 [S-1]
- spouse: P-5 [S-1]

### P-4 Ilya
- living: unknown

### P-5 Stepan
- living: unknown

### P-6 Viktor
- living: unknown
- parent: P-3 [S-1]
- parent: P-5 [S-1]

### P-7 Mother of Antonina (name not told)
- living: unknown

### P-8 Nyura
- living: unknown
- parent: P-7 [S-1]

### P-9 Olga
- living: unknown
- parent: P-10 [S-1]

### P-10 Mother of Olga (name not told)
- living: unknown
- parent: P-11 possibly [S-1]

### P-11 Kuzma
- living: unknown

### P-12 Husband
- living: yes
- parent: P-13 [S-1]

### P-13 Walter
- living: unknown

### P-14 Lyusya
- living: unknown
- parent: P-5 [S-1]

### P-15 Somebody
- living: unknown

### P-16 Foster father
- living: unknown

### P-17 Child
- living: unknown
- parent: P-6 [S-1]
- parent: P-16 adoptive [S-1]

## Sources
### S-1 What was told
- kind: memory
- says: "all of it"
"""


class KinTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)
        (self.folder / "family.md").write_text(FAMILY, encoding="utf-8")
        self.kin = kin.Kin(open_case(self.folder), "P-1")

    def test_relations_are_counted_from_the_one_who_tells(self):
        words = {"P-2": "parent", "P-3": "grandparent", "P-7": "great-grandparent", "P-11": "great-grandparent", "P-8": "grandaunt or granduncle",
                 "P-6": "aunt or uncle, through one parent only", "P-17": "cousin, degree 1, through one parent only", "P-12": "partner"}
        self.assertEqual(words, {person: self.kin.word(person) for person in words})
        self.assertEqual([1, 3, 1, 0], [self.kin.generation(person) for person in ("P-2", "P-11", "P-6", "P-17")])

    def test_a_marriage_or_an_adoption_is_not_blood(self):
        for person in ("P-5", "P-14", "P-12", "P-13", "P-16"):
            self.assertFalse(self.kin.by_blood(person), person)
        self.assertEqual("parent of P-12 Husband, who is partner of P-1 The person who tells", self.kin.way("P-13"))
        self.assertIn("adoptive parent of P-17", self.kin.way("P-16"))

    def test_the_scheme_marks_what_is_only_possible_and_names_the_unconnected(self):
        data = self.kin.as_data()
        self.assertIn("? P-11 Kuzma", "\n".join(data["scheme"]))
        self.assertEqual(1, "\n".join(data["scheme"]).count("? "))
        self.assertEqual(["P-15"], [one["id"] for one in data["not_connected"]])
        self.assertFalse(self.kin.certain("P-11"))
        self.assertNotIn("P-13", "\n".join(data["scheme"]))

    def test_an_ancestor_reached_twice_and_a_circle_do_not_hang(self):
        text = FAMILY.replace("### P-7 Mother of Antonina (name not told)\n", "### P-7 Mother of Antonina (name not told)\n- parent: P-2 possibly [S-1]\n")
        (self.folder / "family.md").write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertIn(kin.main(["--case", str(self.folder)]), (0, 2))

    def test_two_shared_parents_are_two_ties_and_numbers_decide_nothing(self):
        """One parent proven, one only supposed: siblings for certain, whichever number the parents have and whichever line comes first."""
        for proven, supposed in (("P-1", "P-2"), ("P-2", "P-1")):
            for turned in (False, True):
                lines = [f"- parent: {proven} [S-1]", f"- parent: {supposed} possibly"]
                both = "\n".join(lines[::-1] if turned else lines)
                people = [f"### {proven} Ben Vale\n- living: no", f"### {supposed} Ada Vale\n- living: no", f"### P-3 Lia Vale\n- living: no\n{both}", f"### P-4 Odd Vale\n- living: no\n{both}"]
                (self.folder / "family.md").write_text("# Family record\n\n## People\n" + "\n".join(people[::-1] if turned else people) + "\n## Sources\n### S-1 A record\n- kind: document\n", encoding="utf-8")
                found = kin.Kin(open_case(self.folder), "P-3")
                with self.subTest(proven=proven, turned=turned):
                    self.assertEqual(("sibling", True), (found.word("P-4"), found.certain("P-4")))
                    self.assertEqual([(proven, True), (supposed, False)], [(one["through"], one["certain"]) for one in found.connections("P-4")])
                    self.assertIn(f"proven through {proven} Ben Vale; not proven through {supposed} Ada Vale", kin.shown(found.as_data()))

    def seen(self, links):
        """"FA" F is a proven parent of A, "FA?" a supposed one, "FAa" an adoptive one. Seen from A."""
        parents = {}
        for link in links.split():
            parents.setdefault(link[1], {})[link[0]] = {"standing": "open" if link[2:] == "?" else "proven", "status": "single-source", "role": "adoptive" if link[2:] == "a" else ""}
        case = types.SimpleNamespace(parents=parents, partners={}, people={name: types.SimpleNamespace(name=name) for name in links if name.isupper()}, name=str)
        found = kin.Kin(case, "A")
        return found.word("B"), found.certain("B"), [(one["through"], one["up"], one["down"]) for one in found.connections("B")]

    def test_half_only_where_both_other_parents_are_known_by_birth(self):
        self.assertEqual(("sibling, through one parent only", True), self.seen("FA FB MA NB")[:2])
        self.assertEqual(("sibling", True), self.seen("FA FB MAa NB")[:2])
        self.assertEqual(("sibling", True), self.seen("FA FB MA? NB?")[:2])
        self.assertEqual(("sibling, through one parent only", False), self.seen("FA? FB? MA? NB?")[:2])

        # half siblings through one parent and full siblings through the other: the cousins are not of one line only
        self.assertEqual(("cousin, degree 1", True), self.seen("CA DA EB FB GC HC GE IE JD KD JF KF")[:2])
        self.assertEqual(("cousin, degree 1, through one parent only", True), self.seen("CA EB GC HC GE IE")[:2])

    def test_a_common_ancestor_above_a_common_ancestor_is_no_tie_of_its_own(self):
        self.assertEqual([("C", 1, 1)], self.seen("CA CB DC EC FD FE")[2])
        self.assertEqual([("F", 2, 2), ("M", 2, 2)], self.seen("CA DB FC MC FD MD GF")[2])
        self.assertEqual([("C", 1, 1), ("F", 2, 3)], self.seen("CA CB DA EB FD GE FG")[2])

    def test_many_marriages_between_cousins_do_not_hang(self):
        parents, people = {}, {f"{side}{level}": types.SimpleNamespace(name=f"{side}{level}") for side in "ab" for level in range(40)}
        for level in range(39):
            for side in "ab":
                parents[f"{side}{level}"] = {f"{one}{level + 1}": {"standing": "proven", "status": "", "role": ""} for one in "ab"}
        found = kin.Kin(types.SimpleNamespace(parents=parents, partners={}, people=people, name=str), "a0")
        self.assertEqual([("a1", 1, 1), ("b1", 1, 1)], [(one["through"], one["up"], one["down"]) for one in found.connections("b0")][:2])

    def test_command(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, kin.main(["P-1", "--case", str(self.folder), "--json"]))
        self.assertEqual("P-1", json.loads(out.getvalue())["person"])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, kin.main(["P-99", "--case", str(self.folder)]))


if __name__ == "__main__":
    unittest.main()
