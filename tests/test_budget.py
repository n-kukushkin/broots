from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

from broots.budget import Window, finish, pending, reserve


class BudgetTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve() / "usage.sqlite"
        timer = patch("broots.budget.time.time", return_value=1000)
        self.clock = timer.start()
        self.addCleanup(timer.stop)
        self.day = Window(900, 1100, 1)
        self.week = Window(500, 2000, 2)
        self.limit = Window(500, 2000, 2000, "basis_points", 990, 1800, 200, True)

    def take(self, key, *limits, account="local_a"):
        return reserve(self.path, account, key, limits, approved=True)

    def test_two_helpers_share_one_last_step(self):
        ready = Barrier(2)

        def take(key):
            ready.wait(timeout=5)
            return self.take(key, self.day)

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(take, ["first", "second"]), ["reserved", "step limit"])
        self.assertEqual(self.take("first", self.day, account="local_b"), "reserved")

    def test_reset_only_reopens_one_window(self):
        self.assertEqual(self.take("one", self.day, self.week), "reserved")
        self.assertEqual(self.take("two", self.day, self.week), "step limit")
        self.clock.return_value = 1100
        self.assertEqual(self.take("two", self.day, self.week), "invalid or expired window")
        self.assertEqual(self.take("two", Window(1100, 1300, 3), self.week), "reserved")
        self.assertEqual(self.take("three", Window(1100, 1300, 3), self.week), "step limit")

    def test_failed_or_interrupted_attempt_is_counted_once(self):
        self.assertEqual(self.take("one", self.limit, self.week), "reserved")
        self.assertEqual(self.take("one", self.limit, self.week), "already charged")
        self.assertEqual(self.take("retry", self.limit, self.week), "account limit")
        finish(self.path, "local_a", "one")
        self.assertEqual(self.take("retry", self.limit, self.week), "account limit")
        self.clock.return_value = 1010
        reading = replace(self.limit, observed=1005)
        self.assertEqual(self.take("retry", reading, self.week), "reserved")
        self.assertEqual(self.take("again", self.week), "step limit")

    def test_no_fallback_from_unknown_usage(self):
        for change in (dict(measured=False), dict(used=None), dict(observed=939),
                       dict(observed=1001), dict(used=-1), dict(used=True)):
            self.assertEqual(self.take("one", self.day, replace(self.limit, **change)),
                             "fresh measurement required")
        self.assertEqual(self.take("one", replace(self.limit, maximum=None)), "upper bound required")
        self.assertEqual(self.take("one", replace(self.limit, used=1801)), "account limit")
        self.assertEqual(self.take("one", self.day), "reserved")

    def test_stop_before_reserving(self):
        self.assertEqual(reserve(self.path, "local_a", "one", [self.day]), "approval required")
        self.assertEqual(self.take("one"), "limit required")
        self.assertFalse(self.path.exists())

    def test_open_charge_across_reset_requires_reconciliation(self):
        self.assertEqual(self.take("one", self.limit), "reserved")
        self.clock.return_value = 2001
        new = replace(self.limit, start=2000, end=3000, observed=2001)
        self.assertEqual(self.take("two", new), "reconcile prior window")
        finish(self.path, "local_a", "one")
        self.assertEqual(self.take("two", new), "reconcile prior window")
        self.clock.return_value = 2003
        self.assertEqual(self.take("two", replace(new, observed=2002)), "reserved")

    def test_new_percentage_limit_must_cover_previous_step(self):
        self.assertEqual(self.take("one", self.day), "reserved")
        self.assertEqual(self.take("two", self.limit), "reconcile prior window")
        finish(self.path, "local_a", "one")
        self.assertEqual(self.take("two", self.limit), "reconcile prior window")
        self.clock.return_value = 1002
        self.assertEqual(self.take("two", replace(self.limit, observed=1001)), "reserved")

    def test_changed_reset_time_cannot_hide_an_open_reservation(self):
        self.assertEqual(self.take("one", self.limit), "reserved")
        shifted = replace(self.limit, end=2100)
        self.assertEqual(self.take("two", shifted), "reconcile prior window")
        self.assertEqual(self.take("two", shifted, account="local_b"), "reserved")

    def test_recovery_only_lists_unfinished_attempts_on_this_account(self):
        self.path = self.path.with_name("trial #1.sqlite")
        self.assertEqual(self.take("done", self.week), "reserved")
        self.assertEqual(self.take("done", self.week, account="local_b"), "reserved")
        self.assertEqual(self.take("interrupted", self.week), "reserved")
        finish(self.path, "local_a", "done")
        before = self.path.read_bytes()
        self.assertEqual(pending(self.path, "local_a"), ["interrupted"])
        self.assertEqual(pending(self.path, "local_b"), ["done"])
        self.assertEqual(self.path.read_bytes(), before)
        finish(self.path, "local_a", "interrupted")
        self.assertEqual(pending(self.path, "local_a"), [])
        self.assertEqual(self.take("retry", self.week), "step limit")

    def test_missing_ledger_is_not_an_empty_recovery_list(self):
        with self.assertRaises(sqlite3.OperationalError):
            pending(self.path, "local_a")
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            pending(Path("relative.sqlite"), "local_a")
        with self.assertRaises(ValueError):
            pending(self.path, "")

    def test_finish_requires_an_existing_ledger_and_exact_ids(self):
        self.path = self.path.with_name("usage #1.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            finish(self.path, "1", "1")
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            finish(Path("relative.sqlite"), "1", "1")
        self.assertEqual(self.take("1", self.limit, account="1"), "reserved")
        for account, attempt in ((True, "1"), ("1", True), (1, "1"), ("1", 1),
                                 ("other", "1"), ("1", "other")):
            with self.assertRaises(ValueError):
                finish(self.path, account, attempt)
        self.clock.return_value = 1002
        self.assertEqual(self.take("2", replace(self.limit, observed=1001), account="1"), "account limit")
        self.assertEqual(pending(self.path, "1"), ["1"])

    def test_finish_rejects_clock_rollback_and_keeps_first_completion(self):
        self.assertEqual(self.take("one", self.limit), "reserved")
        self.clock.return_value = 999
        with self.assertRaisesRegex(ValueError, "clock"):
            finish(self.path, "local_a", "one")
        self.assertEqual(pending(self.path, "local_a"), ["one"])
        self.clock.return_value = 1001
        finish(self.path, "local_a", "one")
        self.clock.return_value = 1003
        finish(self.path, "local_a", "one")
        self.assertEqual(self.take("two", replace(self.limit, observed=1002)), "reserved")
