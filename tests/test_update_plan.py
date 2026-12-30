import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from broots import start, update_plan


class UpdatePlanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "case"
        start.write_new(self.root, start.family_files())
        self.manifest = self.root / start.INSTALLED

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_same_version_different_build(self):
        self.assertEqual(update_plan.plan(self.root)["state"], "same")
        old = json.loads(self.manifest.read_text(encoding="utf-8"))
        old["files"]["run.py"] = "1" * 64
        old["files"][".broots/program/broots/old.py"] = "2" * 64
        self.manifest.write_text(json.dumps(old), encoding="utf-8")
        (self.root / "family.md").write_text("private words", encoding="utf-8")
        (self.root / "AGENTS.md").write_text("custom", encoding="utf-8")
        (self.root / "CLAUDE.md").unlink()
        before = self.snapshot()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(start.update(["--plan", str(self.root)]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["state"], "same-version-different-build")
        self.assertEqual([result[k] for k in ("removed", "changed", "local_changes", "missing")], [1, 1, 1, 1])
        self.assertNotIn("private words", out.getvalue())
        self.assertEqual(self.snapshot(), before)

    def test_unmanaged_and_corrupt(self):
        self.manifest.write_text('{"files": {}, "files": {}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            update_plan.plan(self.root)
        self.manifest.unlink()
        self.assertEqual(update_plan.plan(self.root)["state"], "unmanaged")
        self.assertFalse(self.manifest.exists())
