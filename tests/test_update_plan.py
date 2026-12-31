import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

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

    def test_update_only_writes_missing_or_changed_destinations(self):
        with patch.object(start, "put", wraps=start.put) as put:
            start.bring_up_to_date(self.root)
            put.assert_not_called()
            missing = self.root / "CLAUDE.md"
            original = missing.read_bytes()
            missing.unlink()
            start.bring_up_to_date(self.root)
            put.assert_called_once_with(missing, original.decode("utf-8"))
            self.assertEqual(missing.read_bytes(), original)

    def test_repeat_keeps_an_identical_incoming_guide_without_rewriting_it(self):
        guide = self.root / "AGENTS.md"
        original = guide.read_bytes()
        guide.write_bytes(b"local instructions")
        draft = self.root / ".broots/new/AGENTS.md"
        with patch.object(start, "put", wraps=start.put) as put:
            start.bring_up_to_date(self.root)
            put.assert_called_once_with(draft, original.decode("utf-8"))
            put.reset_mock()
            self.assertEqual(start.bring_up_to_date(self.root)[1], ["AGENTS.md"])
            put.assert_not_called()
        self.assertEqual(draft.read_bytes(), original)
        self.assertEqual(guide.read_bytes(), b"local instructions")

    def test_version_only_update_still_records_the_release(self):
        old = json.loads(self.manifest.read_text(encoding="utf-8"))
        old["version"] = "older"
        self.manifest.write_text(json.dumps(old), encoding="utf-8")
        with patch.object(start, "put", wraps=start.put) as put:
            start.bring_up_to_date(self.root)
            put.assert_called_once_with(self.manifest, start.family_files()[start.INSTALLED])
        self.assertEqual(update_plan.plan(self.root)["state"], "same")

    def test_interrupted_cleanup_keeps_the_manifest_needed_to_retry(self):
        name = ".broots/program/broots/retired.py"
        retired = self.root / name
        retired.write_bytes(b"# retired")
        old = json.loads(self.manifest.read_text(encoding="utf-8"))
        old["files"][name] = start.digest("# retired")
        self.manifest.write_text(json.dumps(old), encoding="utf-8")
        before = self.manifest.read_bytes()
        with patch.object(Path, "unlink", side_effect=PermissionError), self.assertRaises(PermissionError):
            start.bring_up_to_date(self.root)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual(update_plan.plan(self.root)["removed"], 1)
        start.bring_up_to_date(self.root)
        self.assertFalse(retired.exists())
        self.assertEqual(update_plan.plan(self.root)["state"], "same")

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

    def test_edited_incoming_copy_stops_repeat_update_before_any_write(self):
        (self.root / "AGENTS.md").write_bytes(b"local instructions")
        start.bring_up_to_date(self.root)
        draft = self.root / ".broots/new/AGENTS.md"
        draft.write_bytes(b"unfinished local revision")
        (self.root / "CLAUDE.md").unlink()
        before = self.snapshot()
        plan = update_plan.plan(self.root)
        self.assertEqual(plan["pending_conflicts"], 1)
        self.assertNotIn("unfinished", json.dumps(plan))
        with self.assertRaisesRegex(ValueError, "edited copies"):
            start.bring_up_to_date(self.root)
        self.assertEqual(before, self.snapshot())
        draft.unlink()
        start.bring_up_to_date(self.root)
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), b"local instructions")
        self.assertEqual(update_plan.plan(self.root)["pending_conflicts"], 0)

    def test_update_rejects_same_duplicate_manifest_as_preview(self):
        self.manifest.write_bytes(b'{"files":{},' + self.manifest.read_bytes()[1:])
        before = self.snapshot()
        for check in (update_plan.plan, start.bring_up_to_date):
            with self.assertRaisesRegex(ValueError, "Repeated key"):
                check(self.root)
        self.assertEqual(before, self.snapshot())
