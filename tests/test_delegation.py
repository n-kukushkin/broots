from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from broots import delegation as d


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root / "grants.sqlite"
        timer = patch("broots.delegation.time.time", return_value=100)
        self.clock = timer.start()
        self.addCleanup(timer.stop)

    def issue(self, attempt="a", task="t", role="reader", clean=False):
        return d.issue(self.path, task, attempt, role, "What is on this page?",
                       [b"invented evidence"], expires=200, model="demo", clean=clean)

    def test_only_selected_material_leaves_the_coordinator(self):
        prior = self.root / "prior.txt"
        prior.write_bytes(b"prior guess")
        grant = self.issue(clean=True)
        self.assertEqual(grant.packet.pages, (b"invented evidence",))
        self.assertNotIn("prior guess", repr(grant.packet))
        self.assertEqual(d.status(self.path, "t")[0]["mark"], "separate, not isolated")
        for action in ("send", "change relationship", "approve", "finding"):
            with self.assertRaises(PermissionError):
                d.submit(self.path, grant, action, "proposal")
        self.assertEqual(prior.read_bytes(), b"prior guess")

    def test_other_task_and_changed_packet_denied(self):
        first = self.issue()
        second = self.issue("b", "other")
        wrong = replace(first.packet, pages=(b"unapproved",))
        for grant in (replace(first, attempt=second.attempt), replace(first, packet=wrong)):
            with self.assertRaises(PermissionError):
                d.submit(self.path, grant, "transcription", "Result")

    def test_expiry_stop_and_retry(self):
        first = self.issue()
        self.assertTrue(d.stop(self.path, "t", "a"))
        next_try = self.issue("b")
        self.assertFalse(d.stop(self.path, "t", "a"))
        self.clock.return_value = 200
        for grant in (first, next_try):
            with self.assertRaises(PermissionError):
                d.submit(self.path, grant, "transcription", "Result")
        self.assertEqual([r["state"] for r in d.status(self.path, "t")], ["stopped", "expired"])

    def test_only_one_answer_survives(self):
        grant = self.issue(role="auditor")

        def submit(text):
            try:
                return d.submit(self.path, grant, "finding", text)
            except PermissionError:
                return None

        with ThreadPoolExecutor(2) as pool:
            answers = list(filter(None, pool.map(submit, ["First proposal", "Second proposal"])))
        row, = d.status(self.path, "t")
        self.assertEqual(answers, [row["answer"]])
        self.assertEqual(row["mark"], "self-check")
        self.assertEqual(row["model"], "demo")
        with self.assertRaises(ValueError):
            self.issue("b")
        for text in (b"proposal", b"invented evidence", b"What is on this page?"):
            self.assertNotIn(text, self.path.read_bytes())

    def test_all_five_roles_return_only_proposals(self):
        for role, action in d.ACTIONS.items():
            grant = self.issue(role, role, role)
            self.assertEqual(d.status(self.path, role)[0]["state"], "open")
            with self.assertRaises(ValueError):
                self.issue(role + "2", role, role)
            d.submit(self.path, grant, action, "Example")
            self.assertEqual(d.status(self.path, role)[0]["state"], "submitted")

    def test_compare_requires_both_original_answers(self):
        a = self.issue()
        b = self.issue("b", "second")
        d.submit(self.path, a, "transcription", "Line 8")
        with self.assertRaises(ValueError):
            d.compare(self.path, a, "Line 8", b, "Line 3")
        d.submit(self.path, b, "transcription", "Line 3")
        self.assertEqual(d.compare(self.path, a, "Line 8", b, "Line 3"), "review differences")
        for other in (a, b):
            with self.assertRaises(ValueError):
                d.compare(self.path, a, "Line 8", other, "Line 8")

    def prepare(self, reserve, ready=lambda: True, attempt="a"):
        return d.prepare(self.path, "t", attempt, "reader", "Which line?", [b"page"],
                         expires=200, model="demo", ready=ready, reserve=reserve)

    def test_pause_and_invalid_task_cost_no_steps(self):
        calls = []
        with self.assertRaises(PermissionError):
            self.prepare(calls.append, ready=lambda: 1)
        self.assertFalse(self.path.exists())
        self.issue()
        with self.assertRaises(ValueError):
            self.prepare(calls.append, attempt="second")
        self.assertEqual(calls, [])

    def test_rejected_or_interrupted_reservation_stops_attempt(self):
        for key, result in (("a", "step limit"), ("b", True), ("c", None)):
            with self.assertRaises(PermissionError):
                self.prepare(lambda _: result, attempt=key)
        with self.assertRaises(TimeoutError):
            self.prepare(lambda _: self.fail_reservation(), attempt="d")
        self.assertEqual([r["state"] for r in d.status(self.path, "t")], ["stopped"] * 4)

    @staticmethod
    def fail_reservation():
        raise TimeoutError

    def test_recheck_after_reservation(self):
        checks = iter([True, False])
        with self.assertRaises(PermissionError):
            self.prepare(lambda _: "reserved", ready=lambda: next(checks))

        def cancel(key):
            self.assertTrue(d.stop(self.path, "t", key))
            return "reserved"

        def delay(key):
            self.clock.return_value = 200
            return "reserved"

        for key, reserve in (("b", cancel), ("c", delay)):
            with self.assertRaises(PermissionError):
                self.prepare(reserve, attempt=key)
        self.assertEqual([r["state"] for r in d.status(self.path, "t")],
                         ["stopped", "stopped", "expired"])

    def test_only_one_reservation_for_concurrent_attempts(self):
        calls = []

        def take(key):
            try:
                return self.prepare(lambda k: calls.append(k) or "reserved", attempt=key)
            except ValueError:
                return None

        with ThreadPoolExecutor(2) as pool:
            grants = list(filter(None, pool.map(take, ("one", "two"))))
        grant, = grants
        self.assertEqual(calls, [grant.attempt])
        d.submit(self.path, grant, "transcription", "Line 3")

    def test_recover_by_attempt_without_task_id_or_ledger_writes(self):
        self.path = self.root / "tasks #1.sqlite"
        self.issue("old")
        d.stop(self.path, "t", "old")
        self.issue("new")
        done = self.issue("done", "other")
        d.submit(self.path, done, "transcription", "A fictional line")
        before = self.path.read_bytes()
        self.assertEqual(d.lookup(self.path, "old"), {"task": "t", "state": "stopped"})
        self.assertEqual(d.lookup(self.path, "new"), {"task": "t", "state": "open"})
        self.clock.return_value = 200
        self.assertEqual(d.lookup(self.path, "new"), {"task": "t", "state": "expired"})
        self.assertEqual(d.lookup(self.path, "done"), {"task": "other", "state": "submitted"})
        self.assertIsNone(d.lookup(self.path, "unknown"))
        self.assertEqual(self.path.read_bytes(), before)

    def test_recovery_never_creates_a_missing_ledger(self):
        with self.assertRaises(sqlite3.OperationalError):
            d.lookup(self.path, "a")
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            d.lookup(Path("tasks.sqlite"), "a")

    def test_numeric_values_cannot_address_text_ids(self):
        grant = self.issue("1", "1")
        for key in (1, True):
            with self.assertRaises(ValueError):
                d.lookup(self.path, key)
            with self.assertRaises(ValueError):
                d.status(self.path, key)
            with self.assertRaises(ValueError):
                d.stop(self.path, "1", key)
            with self.assertRaises(ValueError):
                d.submit(self.path, replace(grant, task=key), "transcription", "Line")
        self.assertEqual(d.lookup(self.path, "1")["state"], "open")
        d.submit(self.path, grant, "transcription", "Line")

    def test_only_issue_can_initialize_a_task_ledger(self):
        grant = self.issue()
        other = self.root / "other.sqlite"
        for existing in (False, True):
            if existing:
                with closing(sqlite3.connect(other)) as db:
                    db.execute("CREATE TABLE unrelated (id TEXT)")
                before = other.read_bytes()
            for method, args in ((d.status, ("t",)), (d.stop, ("t", "a")),
                                 (d.submit, (grant, "transcription", "Line"))):
                with self.assertRaises(sqlite3.OperationalError):
                    method(other, *args)
                self.assertEqual(other.exists(), existing)
                if existing:
                    self.assertEqual(other.read_bytes(), before)
