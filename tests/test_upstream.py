"""A toy project stands in for the real one, so the suite needs no network."""
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from broots import upstream

SCRIPT = "import argparse\np = argparse.ArgumentParser()\np.add_argument('--case-dir')\n{more}p.parse_args()\n"
CONTRACT = {"csv_columns": {"assets/a.csv": ["id", "status"]}, "script_options": {"scripts/tool.py": ["--case-dir"]}}


class UpstreamTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        environment = patch.dict(os.environ, {"BROOTS_UPSTREAM_DIR": str(self.root / "cache")})
        environment.start()
        self.addCleanup(environment.stop)
        self.repo = self.root / "toy"
        self.repo.mkdir()
        self.git("init", "-q")
        self.commit("v1", header="id,status")
        self.path = self.root / "lock.json"
        commit = self.git("rev-parse", "HEAD")
        self.lock = {"toy": {"url": str(self.repo), "version": "v1", "commit": commit, "digest": "",
                             "license_file": "LICENSE", "license_sha256": hashlib.sha256(b"MIT\n").hexdigest()}}
        upstream.resolve("toy", str(self.repo), commit)
        self.lock["toy"]["digest"] = upstream.materialize("toy", commit)[1]
        upstream.write_lock(self.lock, self.path)

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=self.repo,
                              capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, tag, header="id,status", license_text="MIT\n", more="", test="pass"):
        for name, body in {"assets/a.csv": header + "\n", "LICENSE": license_text, "scripts/tool.py": SCRIPT.format(more=more),
                           "tests/test_x.py": "import unittest\nclass T(unittest.TestCase):\n    def test(self):\n        " + test + "\n"}.items():
            (self.repo / name).parent.mkdir(exist_ok=True)
            (self.repo / name).write_text(body, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", tag)
        self.git("tag", tag)

    def update(self, ref, **options):
        return upstream.update("toy", self.lock, ref, path=self.path, contract=CONTRACT, execute=True, **options)

    def test_install_verifies_and_tampering_is_detected(self):
        directory = upstream.install("toy", self.lock)
        (directory / "scripts/tool.py").write_text("changed", encoding="utf-8")
        with self.assertRaises(upstream.UpstreamError):
            upstream.verify("toy", self.lock)

    def test_extra_files_and_planted_bytecode_are_detected(self):
        directory = upstream.install("toy", self.lock)
        for name in ("scripts/__pycache__/x.pyc", "scripts/argparse.py"):
            with self.subTest(name=name):
                (directory / name).parent.mkdir(exist_ok=True)
                (directory / name).write_bytes(b"1")
                with self.assertRaises(upstream.UpstreamError):
                    upstream.verify("toy", self.lock)
                (directory / name).unlink()
                upstream.verify("toy", self.lock)

    def test_files_changed_between_check_and_update_are_not_pinned(self):
        self.commit("v2")
        report = upstream.check("toy", self.lock, "v2", contract=CONTRACT)
        (upstream.cache_dir() / "toy" / report["commit"] / "scripts/tool.py").write_text("changed", encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(upstream.UpstreamError):
            self.update("v2")
        self.assertEqual(self.path.read_bytes(), before)

    def test_check_shows_changes_and_runs_nothing_unless_asked(self):
        marker = self.root / "ran"
        self.commit("v2", more=f"open({str(marker)!r}, 'w').close()\n")
        report = upstream.check("toy", self.lock, "v2", contract=CONTRACT)
        self.assertEqual((report["changed_files"], report["problems"], marker.exists()), (["M\tscripts/tool.py"], [], False))
        with self.assertRaises(upstream.UpstreamError):
            upstream.update("toy", self.lock, "v2", path=self.path, contract=CONTRACT)
        self.assertFalse(marker.exists())
        upstream.check("toy", self.lock, "v2", contract=CONTRACT, execute=True)
        self.assertTrue(marker.exists())

    def test_a_project_without_a_contract_is_not_updated(self):
        self.commit("v2")
        report = upstream.update("toy", self.lock, "v2", path=self.path, execute=True)
        self.assertTrue(any("no contract" in problem for problem in report["problems"]))
        self.assertNotIn("updated", report)

    def test_foreign_tests_do_not_see_the_callers_secrets(self):
        self.commit("v2", test="import os; self.assertNotIn('TOY_TOKEN', os.environ)")
        with patch.dict(os.environ, {"TOY_TOKEN": "x"}):
            self.assertEqual(self.update("v2", run_tests=True)["problems"], [])

    def test_compatible_update_is_pinned_and_can_be_rolled_back(self):
        first = self.lock["toy"]["commit"]
        self.commit("v2", header="id,status,new", more="p.add_argument('--new')\n")
        report = self.update("v2", run_tests=True)
        self.assertEqual((report["problems"], report["updated"]), ([], True))
        saved = upstream.read_lock(self.path)
        self.assertEqual((saved["toy"]["version"], saved["toy"]["previous"][0]["commit"]), ("v2", first))
        upstream.verify("toy", saved)
        self.assertEqual(upstream.rollback("toy", saved, self.path), "v1")
        restored = upstream.read_lock(self.path)
        self.assertEqual(restored["toy"]["commit"], first)
        upstream.verify("toy", restored)
        with self.assertRaises(upstream.UpstreamError):
            upstream.rollback("toy", restored, self.path)

    def test_breaking_changes_leave_the_pin_alone(self):
        before = self.path.read_bytes()
        cases = {"column": dict(header="id"), "license": dict(license_text="Other\n"), "tests": dict(test="self.fail()")}
        for number, (name, change) in enumerate(cases.items(), 3):
            with self.subTest(name=name):
                self.commit(f"v{number}", **change)
                self.assertTrue(self.update(f"v{number}", run_tests=True)["problems"])
                self.assertEqual(self.path.read_bytes(), before)

    def test_a_renamed_option_is_not_mistaken_for_the_old_one(self):
        self.commit("v9")
        (self.repo / "scripts/tool.py").write_text(SCRIPT.replace("--case-dir", "--case-directory").format(more=""), encoding="utf-8")
        self.git("commit", "-qam", "rename")
        self.git("tag", "v10")
        self.assertIn("scripts/tool.py: option --case-dir is gone", self.update("v10")["problems"])

    def test_unsafe_names_and_refs_are_refused(self):
        self.path.write_text(json.dumps({"../x": {}}), encoding="utf-8")
        with self.assertRaises(upstream.UpstreamError):
            upstream.read_lock(self.path)
        with self.assertRaises(upstream.UpstreamError):
            upstream.check("toy", self.lock, "--upload-pack=x", contract=CONTRACT)


if __name__ == "__main__":
    unittest.main()
