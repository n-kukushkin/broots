import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from broots import impact

HEADER = "relationship_id,person_a_id,relationship_type,person_b_id,biological_legal_household,status\n"


class ImpactTests(unittest.TestCase):
    def case(self, rows):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        (Path(temporary.name) / "relationship-register.csv").write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8")
        return temporary.name

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = impact.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_notebook_impact_matches_tables_with_native_research(self):
        from broots import migrate

        root = Path(self.case([]))
        source = Path(__file__).resolve().parents[1] / "examples" / "gavrilov"
        migrate.convert(source, root / "trial")
        path = root / "trial" / "notebook.json"
        book = migrate.read_notebook(path)
        book["records"].append(dict(kind="question", id="Q", fields=dict(text="Private question", state="open")))
        book["adapters"] = {}
        before = json.dumps(book).encode()
        path.write_bytes(before)
        for flags in ([], ["--strict-status"], ["--link", "R-0001"], ["--link", "R-0001", "--link", "R-0002"]):
            args = ["--root", "P-0001", "--json"] + flags
            expected = self.run_main("--case-dir", str(source), *args)
            self.assertEqual(expected[0], 0)
            self.assertEqual(self.run_main("--notebook", str(path), *args), expected)
        self.assertEqual(before, path.read_bytes())

    def test_native_challenges_and_non_biological_roles(self):
        from broots import notebook

        path = Path(self.case([])) / "notebook.json"
        book = notebook.blank()
        for key, parent, role in (("R1", "B", ""), ("R2", "C", "adoptive")):
            fields = {"from": parent, "to": "A", "kind": "parent-of", "role": role,
                      "state": "corroborated", "challenges": "D1; D2"}
            book["records"].append(dict(kind="relationship", id=key, fields=fields))
        path.write_text(json.dumps(book), encoding="utf-8")
        code, out, err = self.run_main("--notebook", str(path), "--root", "A", "--json")
        self.assertEqual(code, 0)
        row, = json.loads(out)
        self.assertEqual((row["standing"], row["against"]), ("disputed", ["D1", "D2"]))
        self.assertIn("R2: left out as adoptive", err)

    CHAIN = ["R-1,P-2,parent-of,P-1,biological-or-legal-as-recorded,corroborated",
             "R-2,P-3,parent-of,P-2,biological,hypothesis",
             "R-3,P-4,parent-of,P-3,biological,corroborated",
             "R-4,P-5,parent-of,P-1,,single-source"]

    def test_a_weak_link_carries_everyone_above_it(self):
        links, _ = impact.load_links(self.case(self.CHAIN))
        self.assertEqual(impact.impact(links, "P-1", ("P-2", "P-3")), {"P-3", "P-4"})

    def test_an_ancestor_with_a_second_path_is_kept(self):
        rows = self.CHAIN + ["R-5,P-4,parent-of,P-5,biological,corroborated"]
        links, _ = impact.load_links(self.case(rows))
        self.assertEqual(impact.impact(links, "P-1", ("P-2", "P-3")), {"P-3"})

    def test_queue_is_ordered_by_consequence_and_strict_mode_adds_single_source(self):
        links, _ = impact.load_links(self.case(self.CHAIN))
        self.assertEqual([r["relationship_id"] for r in impact.review_queue(links, "P-1")], ["R-2"])
        strict = impact.review_queue(links, "P-1", impact.CORROBORATED)
        self.assertEqual([(r["relationship_id"], r["lost_ancestors"]) for r in strict], [("R-2", 2), ("R-4", 1)])

    def test_a_link_with_a_source_against_it_is_in_the_queue_whatever_its_status(self):
        case = self.case(self.CHAIN)
        path = Path(case) / "relationship-register.csv"
        head, *rows = path.read_text(encoding="utf-8").splitlines()
        against = {"R-1": "S-4", "R-4": "S-5; S-6"}
        path.write_text("\n".join([head + ",contradicting_artifact_ids", *(f"{row},{against.get(row.split(',')[0], '')}" for row in rows)]) + "\n", encoding="utf-8")
        links, _ = impact.load_links(case)
        queue = [(row["relationship_id"], row["status"], row["against"]) for row in impact.review_queue(links, "P-1")]
        self.assertEqual(queue, [("R-1", "corroborated", ["S-4"]), ("R-2", "hypothesis", []), ("R-4", "single-source", ["S-5", "S-6"])])
        self.assertEqual(len(impact.ancestors(links, "P-1")), 4)  # a doubt takes nobody out of the pedigree
        self.assertIn("against it: S-5, S-6", self.run_main("--case-dir", case, "--root", "P-1")[1])

    def test_both_parents_at_once(self):
        code, out, _ = self.run_main("--case-dir", self.case(self.CHAIN), "--root", "P-1", "--link", "R-1", "--link", "R-4", "--json")
        self.assertEqual((code, json.loads(out)["lost_ancestors"]), (0, ["P-2", "P-3", "P-4", "P-5"]))

    def test_missing_status_counts_as_open(self):
        links, _ = impact.load_links(self.case(["R-1,P-2,parent-of,P-1,,"]))
        self.assertEqual(impact.review_queue(links, "P-1")[0]["status"], "unassessed")

    def test_refuted_and_adoptive_links_are_left_out_aloud(self):
        rows = self.CHAIN + ["R-6,P-8,parent-of,P-1,adoptive,corroborated", "R-7,P-9,parent-of,P-1,biological,contradicted"]
        code, out, err = self.run_main("--case-dir", self.case(rows), "--root", "P-1", "--link", "R-2", "--json")
        self.assertEqual((code, json.loads(out)["lost_ancestors"]), (0, ["P-3", "P-4"]))
        self.assertIn("R-6: left out as adoptive", err)
        self.assertIn("R-7: left out as contradicted", err)

    def test_a_cycle_does_not_hang(self):
        links, _ = impact.load_links(self.case(["R-1,P-2,parent-of,P-1,,corroborated", "R-2,P-1,parent-of,P-2,,corroborated"]))
        self.assertEqual(impact.ancestors(links, "P-1"), {"P-1", "P-2"})

    def test_self_parent_and_unknown_ids_are_errors(self):
        for rows, args in [(["R-1,P-1,parent-of,P-1,,corroborated"], []),
                           (self.CHAIN, ["--link", "R-99"])]:
            with self.subTest(rows=rows):
                self.assertEqual(self.run_main("--case-dir", self.case(rows), "--root", "P-1", *args)[0], 1)
        self.assertEqual(self.run_main("--case-dir", self.case(self.CHAIN), "--root", "P-77")[0], 1)

    def test_of_two_rows_the_weaker_counts(self):
        links, _ = impact.load_links(self.case(["R-1,P-2,parent-of,P-1,,corroborated", "R-2,P-2,parent-of,P-1,,hypothesis"]))
        self.assertEqual([(row["relationship_id"], row["status"]) for row in impact.review_queue(links, "P-1")], [("R-1+R-2", "hypothesis")])

    def test_every_row_of_a_repeated_link_can_be_named(self):
        case = self.case(self.CHAIN + ["R-9,P-3,parent-of,P-2,biological,hypothesis"])
        for number in ("R-2", "R-9"):
            self.assertIn("2 ancestors", self.run_main("--case-dir", case, "--root", "P-1", "--link", number)[1])

    def test_spelling_of_status_and_type_does_not_change_the_result(self):
        links, _ = impact.load_links(self.case(["R-1,P-2,Parent-of,P-1,, Contradicted ", "R-2,P-3,PARENT-OF,P-1,,Corroborated"]))
        self.assertEqual(list(links), [("P-1", "P-3")])

    def test_rows_that_cannot_be_used_are_reported(self):
        rows = self.CHAIN + ["R-5,P-1,child-of,P-6,,corroborated", "R-6,,parent-of,P-1,,corroborated", "R-7,P-7,parent-of,P-1,,proven"]
        _, notes = impact.load_links(self.case(rows))
        self.assertEqual([note.split(":")[0] for note in notes], ["R-5", "R-6", "R-7"])

    def test_a_link_outside_the_pedigree_and_a_cycle_are_errors(self):
        outside = self.case(self.CHAIN + ["R-8,P-9,parent-of,P-8,,corroborated"])
        code, _, err = self.run_main("--case-dir", outside, "--root", "P-1", "--link", "R-8")
        self.assertEqual((code, "not in the pedigree" in err), (1, True))
        loop = self.case(self.CHAIN + ["R-8,P-2,parent-of,P-4,,corroborated"])
        code, _, err = self.run_main("--case-dir", loop, "--root", "P-1")
        self.assertEqual((code, "own ancestor" in err), (1, True))


if __name__ == "__main__":
    unittest.main()
