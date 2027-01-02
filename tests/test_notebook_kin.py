import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from broots import kin, migrate, notebook


class NotebookKinTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "trial" / "notebook.json"

    def answer(self, *args, code=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(kin.main([*args, "--json"]), code)
        return json.loads(output.getvalue()) if code == 0 else output.getvalue()

    def test_same_answer_for_every_person_after_migration(self):
        case = Path(__file__).resolve().parents[1] / "examples" / "gavrilov"
        migrate.convert(case, self.path.parent)
        book = migrate.read_notebook(self.path)
        book["adapters"] = {}
        book["records"].append(dict(kind="question", id="Q", fields=dict(text="Who?", state="open")))
        before = json.dumps(book).encode()
        self.path.write_bytes(before)
        for record in book["records"]:
            if record["kind"] == "person":
                key = record["id"]
                self.assertEqual(self.answer(key, "--case", str(case)), self.answer(key, "--notebook", str(self.path)))
        self.assertEqual(before, self.path.read_bytes())

    def test_roles_disputes_and_missing_people(self):
        self.path.parent.mkdir()
        book = notebook.blank()
        for key in "ABCD":
            book["records"].append(dict(kind="person", id=key, fields=dict(label=key)))
        for key, role in (("B", "adoptive"), ("C", "")):
            fields = {"from": key, "to": "A", "kind": "parent-of", "role": role,
                      "state": "corroborated", "challenges": "D1"}
            book["records"].append(dict(kind="relationship", id="R" + key, fields=fields))
        self.path.write_text(json.dumps(book), encoding="utf-8")
        data = self.answer("--notebook", str(self.path))
        people = {row["id"]: row for row in data["people"]}
        self.assertFalse(people["B"]["by_blood"])
        self.assertFalse(people["C"]["certain"])
        self.assertEqual(data["not_connected"], [{"id": "D", "name": "D"}])
        book["records"][-1]["fields"]["from"] = "Z"
        self.path.write_text(json.dumps(book), encoding="utf-8")
        self.assertEqual(self.answer("--notebook", str(self.path), code=2), "")
