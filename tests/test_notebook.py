import csv
import json
from pathlib import Path
import tempfile
import unittest

from broots import csv_adapter, migrate, notebook


class NotebookTest(unittest.TestCase):
    def test_case_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(__file__).resolve().parents[1] / "examples" / "gavrilov"
            dest, restored = Path(tmp) / "trial", Path(tmp) / "restored"
            before = {p.name: p.read_bytes() for p in source.glob("*.csv")}
            count = migrate.convert(source, dest)
            self.assertEqual(migrate.convert(dest / "notebook.json", restored, True), count)
            self.assertEqual(set(before), {p.name for p in restored.iterdir()})
            for name, original in before.items():
                self.assertEqual((source / name).read_bytes(), original)
                with (source / name).open(encoding="utf-8", newline="") as a, (restored / name).open(encoding="utf-8", newline="") as b:
                    self.assertEqual(list(csv.reader(a)), list(csv.reader(b)))
            with self.assertRaises(FileExistsError):
                migrate.convert(source, dest)

    def test_tree_name_variants_survive_the_table_bridge(self):
        import contextlib
        import io
        from broots import tree

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "example.ged"
            source.write_bytes(b"0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @I1@ INDI\n"
                               b"1 NAME Alex /Sampleton/\n2 TRAN Alex /Westmere/\n3 LANG en\n"
                               b"3 GIVN Alex\n3 SURN Northmere\n2 NOTE Unrelated\n"
                               b"1 NAME Alex Hill\n2 NICK Lex\n1 BIRT\n2 PLAC Hill\n"
                               b"3 TRAN Hillside\n4 LANG en\n0 TRLR\n")
            args = ["--tree", str(root / "tree")]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(tree.main(args + ["import", str(source)]), 0)
                self.assertEqual(tree.main(args + ["case", str(root / "tables")]), 0)
            migrate.convert(root / "tables", root / "first")
            first = root / "first/notebook.json"
            book = migrate.read_notebook(first)
            fields = next(r["fields"] for r in book["records"] if r["kind"] == "person")
            self.assertEqual(fields["label"], "Alex Sampleton")
            self.assertEqual(fields["variants"].split(";"),
                             ["Alex Westmere", "Northmere", "Alex Hill", "Lex"])
            migrate.convert(root / "tables", root / "next", previous=first)
            self.assertEqual((root / "next/notebook.json").read_bytes(), first.read_bytes())
            migrate.convert(first, root / "back", restore=True)
            self.assertEqual((root / "tables/person-register.csv").read_bytes(),
                             (root / "back/person-register.csv").read_bytes())

    def test_old_columns_and_extensions(self):
        tables = {"person-register.csv": 'label,person_id,preferred_label\r\n"two,\nlines",001,Lee\r\n'}
        book = csv_adapter.decode(tables)
        self.assertEqual(book["records"][0]["fields"], {"extra:label": "two,\nlines", "label": "Lee"})
        self.assertEqual(csv_adapter.encode(book), tables)
        for bad in ("person_id,person_id\na,b", "person_id\na\na", "person_id\na,b", "person_id\n "):
            with self.assertRaises(ValueError):
                csv_adapter.decode({"person-register.csv": bad})

    def test_new_records_and_cycles(self):
        book = csv_adapter.decode({"person-register.csv": "person_id\n1\n"})
        book["records"].extend([
            dict(kind="question", id="1", fields=dict(text="Same person?", state="open")),
            dict(kind="review", id="2", fields=dict(reviewer="second reader", finding="uncertain"))])
        person, question, review = ["person", "1"], ["question", "1"], ["review", "2"]
        book["dependencies"] = [[person, question], [question, review], [review, question]]
        self.assertEqual(list(notebook.affected(book, *person)), [tuple(question), tuple(review)])
        with self.assertRaisesRegex(ValueError, "cannot represent"):
            csv_adapter.encode(book)
        book["dependencies"].append([review, ["person", "absent"]])
        with self.assertRaises(ValueError):
            notebook.validate(book)
        with self.assertRaises(ValueError):
            notebook.loads('{"format":1,"format":2}')

    def test_explicit_sources_and_missing_citations(self):
        tables = {"artifact-register.csv": "artifact_id,person_ids\nD1,P1\nD2,P1\n",
                  "claims-register.csv": "claim_id,artifact_ids,contradicting_artifact_ids\nC1,D1,D2;D3\n",
                  "relationship-register.csv": "relationship_id,claim_ids\nR1,C1\n"}
        book = csv_adapter.decode(tables)
        for key in ("D1", "D2"):
            self.assertEqual(list(notebook.affected(book, "document", key)),
                             [("assertion", "C1"), ("relationship", "R1")])
        self.assertEqual(book["adapters"]["unresolved_citations"], [[["document", "D3"], ["assertion", "C1"]]])
        self.assertEqual(csv_adapter.decode(csv_adapter.encode(book)), book)
        with self.assertRaisesRegex(ValueError, "Unknown starting"):
            list(notebook.affected(book, "document", "D3"))

    def test_decisions_and_exact_answers_survive_without_becoming_permissions(self):
        book = csv_adapter.decode({"person-register.csv": "person_id\nP1\n"})
        words = "  Not sure.\nKeep both spellings.  "
        book["records"].extend([
            dict(kind="answer", id="A", fields=dict(question="Q", verbatim=words)),
            dict(kind="question", id="Q", fields=dict(text="Which spelling?", state="open")),
            dict(kind="decision", id="D", fields=dict(outcome="rejected", reason="Different witnesses"))])
        book["dependencies"] = [[["answer", "A"], ["decision", "D"]]]
        restored = notebook.loads(json.dumps(book))
        self.assertEqual(restored, book)
        self.assertEqual(restored["records"][1]["fields"]["verbatim"], words)
        with self.assertRaisesRegex(ValueError, "cannot represent"):
            csv_adapter.encode(restored)
        restored["records"][-1]["fields"]["reason"] = " "
        with self.assertRaisesRegex(ValueError, "reason"):
            notebook.validate(restored)
        book["records"][1]["fields"]["question"] = "missing"
        with self.assertRaisesRegex(ValueError, "existing question"):
            notebook.validate(book)

    def test_repeat_cannot_bind_an_old_identity_to_a_new_person(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            case = base / "case"
            case.mkdir()
            people = case / "person-register.csv"
            people.write_text("person_id,preferred_label\nP1,Westmere\n", encoding="utf-8")
            migrate.convert(case, base / "first")
            previous = base / "first/notebook.json"
            book = migrate.read_notebook(previous)
            identity = dict(kind="identity", id="P2", fields=dict(person="P2", state="open"))
            book["records"].insert(0, identity)
            previous.write_text(json.dumps(book), encoding="utf-8")
            original = previous.read_bytes()
            people.write_text("person_id,preferred_label\nP1,Westmere\nP2,Northe\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "existing person"):
                migrate.convert(case, base / "rejected", previous=previous)
            self.assertFalse((base / "rejected").exists())
            self.assertEqual(previous.read_bytes(), original)
            identity["fields"]["person"] = "P1"
            previous.write_text(json.dumps(book), encoding="utf-8")
            migrate.convert(case, base / "next", previous=previous)
            self.assertEqual(migrate.read_notebook(base / "next/notebook.json")["records"][0], identity)

    def test_repeat_preserves_native_records_and_transitive_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            case = base / "case"
            case.mkdir()
            table = case / "artifact-register.csv"
            table.write_text("artifact_id,summary\n001,Page one\n", encoding="utf-8")
            migrate.convert(case, base / "first")
            previous = base / "first/notebook.json"
            book = migrate.read_notebook(previous)
            chain = [["document", "001"]]
            for kind in ("date_note", "contradiction", "question", "conclusion"):
                fields = dict(text="  First line\nsecond line  ", state="open")
                book["records"].append(dict(kind=kind, id="A", fields=fields))
                chain.append([kind, "A"])
            book["dependencies"] = [list(pair) for pair in zip(chain, chain[1:])]
            previous.write_text(json.dumps(book), encoding="utf-8")
            original = previous.read_bytes()
            table.write_text("artifact_id,summary\n002,Page two\n001,Page one\n", encoding="utf-8")
            migrate.convert(case, base / "next", previous=previous)
            result = base / "next/notebook.json"
            second = migrate.read_notebook(result)
            self.assertEqual(second["records"][:-1], book["records"])
            self.assertEqual(second["records"][-1]["id"], "002")
            self.assertEqual(list(notebook.affected(second, *chain[0])), list(map(tuple, chain[1:])))
            migrate.convert(case, base / "again", previous=result)
            self.assertEqual(result.read_bytes(), (base / "again/notebook.json").read_bytes())
            self.assertEqual(previous.read_bytes(), original)
            for rows in ("001,Changed", "002,Other"):
                table.write_text("artifact_id,summary\n" + rows, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "changed or disappeared"):
                    migrate.convert(case, base / "rejected", previous=previous)
                self.assertFalse((base / "rejected").exists())

    def test_repeat_does_not_reinstate_a_removed_citation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            case = base / "case"
            case.mkdir()
            (case / "artifact-register.csv").write_bytes(b"artifact_id\nD1\nD2\n")
            claims = case / "claims-register.csv"
            claims.write_bytes(b"claim_id,artifact_ids,contradicting_artifact_ids\nC1,D1,D2\n")
            migrate.convert(case, base / "first")
            previous = base / "first/notebook.json"
            book = migrate.read_notebook(previous)
            book["dependencies"].remove([["document", "D2"], ["assertion", "C1"]])
            previous.write_text(json.dumps(book), encoding="utf-8")
            before = previous.read_bytes()
            with claims.open("ab") as out:
                out.write(b"C2,D2,\n")
            with self.assertRaisesRegex(ValueError, "missing dependency"):
                migrate.convert(case, base / "next", previous=previous)
            self.assertFalse((base / "next").exists())
            self.assertEqual(previous.read_bytes(), before)

    def test_repeat_then_restore_after_appending_to_an_earlier_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            case = base / "case"
            case.mkdir()
            (case / "artifact-register.csv").write_bytes(b"artifact_id\nA\n")
            claims = case / "claims-register.csv"
            claims.write_bytes(b"claim_id,artifact_ids\nC9,A\n")
            (case / "person-register.csv").write_bytes(b"person_id,source_artifact_ids\nP1,A\n")
            migrate.convert(case, base / "first")
            claims.write_bytes(b"claim_id,artifact_ids\nC9,A\nC2,A\n")
            migrate.convert(case, base / "again", previous=base / "first/notebook.json")
            path = base / "again/notebook.json"
            before = path.read_bytes()
            self.assertEqual(migrate.convert(path, base / "back", restore=True), 4)
            for table in case.iterdir():
                self.assertEqual((base / "back" / table.name).read_text(), table.read_text())
            self.assertEqual(path.read_bytes(), before)
            book = migrate.read_notebook(path)
            book["dependencies"].append(book["dependencies"][0])
            with self.assertRaisesRegex(ValueError, "cannot represent"):
                csv_adapter.encode(book)
            book["dependencies"].clear()
            with self.assertRaisesRegex(ValueError, "cannot represent"):
                csv_adapter.encode(book)
