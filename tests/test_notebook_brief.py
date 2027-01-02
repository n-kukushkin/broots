"""A migration check must not silently substitute the working case."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from broots import brief, notebook


class NotebookBriefTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "notebook.json"
        self.path.with_name("family.md").write_text("# Unrelated case", encoding="utf-8")

    def run_brief(self, *args, code=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(brief.main(["--notebook", str(self.path), *args]), code)
        return output.getvalue()

    def test_all_states_and_repeated_links_without_private_text(self):
        book = notebook.blank()
        book["records"] = [
            dict(kind="question", id="Q", fields=dict(text="Private question", state="closed")),
            dict(kind="contradiction", id="C", fields=dict(text="Private conflict", state="open")),
        ]
        book["dependencies"] = [[["question", "Q"], ["contradiction", "C"]]] * 2
        data = json.dumps(book).encode()
        self.path.write_bytes(data)
        report = self.run_brief("--json")
        result = json.loads(report)
        self.assertEqual((result["records"], result["dependencies"]), (2, 2))
        self.assertEqual(result["by_kind"], dict(dict.fromkeys(notebook.REQUIRED, 0), question=1, contradiction=1))
        text = self.run_brief()
        self.assertIn("question: 1", text)
        self.assertIn("contradiction: 1", text)
        self.assertNotIn("Private", report + text)
        self.assertEqual(data, self.path.read_bytes())

    def test_invalid_snapshot_yields_no_partial_counts(self):
        book = notebook.blank()
        book["dependencies"] = [[["question", "Q"], ["document", "D"]]]
        self.path.write_text(json.dumps(book), encoding="utf-8")
        self.assertEqual(self.run_brief("--json", code=2), "")

    def test_explicit_current_directory_is_still_a_source(self):
        case = ["--case", "."]
        snapshot = ["--notebook", str(self.path)]
        for args in (case + snapshot, snapshot + case):
            with self.assertRaises(SystemExit) as error, contextlib.redirect_stderr(io.StringIO()):
                brief.main(args)
            self.assertEqual(error.exception.code, 2)
