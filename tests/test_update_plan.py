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

    def test_local_code_change_stops_before_first_write(self):
        path = self.root / ".broots/program/broots/brief.py"
        path.write_bytes(b"# local changes\n")
        (self.root / "CLAUDE.md").unlink()
        before = self.snapshot()
        self.assertEqual(update_plan.plan(self.root)["local_changes"], 1)
        with self.assertRaisesRegex(ValueError, "local edits"):
            start.bring_up_to_date(self.root)
        self.assertEqual(self.snapshot(), before)

    def test_removed_entry_cannot_claim_a_family_file(self):
        old = json.loads(self.manifest.read_text(encoding="utf-8"))
        story = self.root / "family.md"
        story.write_bytes(b"my story")
        for name in ("family.md", ".broots/program/broots/../../../family.md",
                     ".broots/program/broots/..\\..\\..\\family.md"):
            old["files"][name] = start.digest("my story")
        self.manifest.write_text(json.dumps(old), encoding="utf-8")
        start.bring_up_to_date(self.root)
        self.assertEqual(story.read_bytes(), b"my story")

    def test_manifest_is_not_proof_of_installed_contents(self):
        self.assertTrue(update_plan.plan(self.root)["candidate_files_match"])
        (self.root / "AGENTS.md").write_bytes(b"custom instructions")
        (self.root / "CLAUDE.md").unlink()
        before = self.snapshot()
        result = update_plan.plan(self.root)
        self.assertEqual(result["state"], "same")
        self.assertFalse(result["candidate_files_match"])
        self.assertEqual(result["candidate_files_different"], 2)
        self.assertEqual(self.snapshot(), before)

    def test_version_label_can_differ_with_matching_files(self):
        old = json.loads(self.manifest.read_text(encoding="utf-8"))
        old["version"] = "older"
        self.manifest.write_text(json.dumps(old), encoding="utf-8")
        result = update_plan.plan(self.root)
        self.assertEqual(result["state"], "different")
        self.assertTrue(result["candidate_files_match"])
        self.assertEqual(result["candidate_files_different"], 0)
        self.assertNotEqual(result["action"], "No package changes")
