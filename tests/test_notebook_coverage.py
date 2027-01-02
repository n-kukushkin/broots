import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from broots import coverage, csv_adapter


class NotebookCoverage(unittest.TestCase):
    def report(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(coverage.main([*map(str, args), "--json"]), code, err.getvalue())
        if code:
            self.assertFalse(out.getvalue())
            return err.getvalue()
        if "--notebook" in args:
            self.assertIn("contradictions", err.getvalue())
        return json.loads(out.getvalue())

    def test_snapshot_keeps_page_gaps_without_export_or_layout(self):
        source = Path(__file__).resolve().parents[1] / "examples" / "gavrilov"
        tables = {p.name: p.read_text(encoding="utf-8-sig") for p in source.glob("*.csv")}
        header, activity = tables["search-log.csv"].strip().splitlines()
        tables["search-log.csv"] = (header + ',scope\n' + activity +
                                    ',"pages 1-3, 6-9 of 9, not read 4-5, page by page"\n')
        book = csv_adapter.decode(tables)
        book["adapters"].clear()
        for kind in ("question", "contradiction"):
            book["records"].append(dict(kind=kind, id="X1", fields=dict(text="Why?", state="open")))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name, content in tables.items():
                (folder / name).write_text(content, encoding="utf-8")
            snapshot = folder / "trial.json"
            snapshot.write_text(json.dumps(book), encoding="utf-8")
            before = snapshot.read_bytes()
            for flags in ([], ["--person", "P-0006"]):
                expected = self.report(folder, *flags)
                self.assertIn("4-5", str(expected["searches"][0]["bad"]))
                self.assertEqual(self.report("--notebook", snapshot, *flags), expected)
            self.assertEqual(before, snapshot.read_bytes())

    def test_reject_ambiguous_input(self):
        for args in ([".", "--notebook", "trial"], ["--notebook", "trial", "."]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                coverage.main(args)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trial.json"
            book = csv_adapter.decode({"person-register.csv": "person_id\nP1\n"})
            book["records"][0]["fields"]["extra:person_id"] = "P2"
            path.write_text(json.dumps(book), encoding="utf-8")
            self.assertIn("Ambiguous", self.report("--notebook", path, code=2))
