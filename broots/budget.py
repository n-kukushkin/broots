"""Local admission check for one attempt. Only the coordinator calls this module."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import time
from typing import Optional


@dataclass(frozen=True)
class Window:
    """UTC seconds. A step costs one. A percentage uses hundredths of a percent."""
    start: int
    end: int
    cap: int
    unit: str = "steps"
    observed: Optional[int] = None
    used: Optional[int] = None
    maximum: Optional[int] = None
    measured: bool = False

    def check(self, now):
        if (any(type(n) is not int for n in (self.start, self.end, self.cap))
                or not 0 <= self.start <= now < self.end or self.cap < 0):
            return "invalid or expired window"
        if self.unit == "steps":
            return None
        if self.unit != "basis_points" or self.cap > 10000:
            return "invalid unit or cap"
        if (self.measured is not True or type(self.observed) is not int
                or not max(now - 60, self.start) <= self.observed <= now
                or type(self.used) is not int or not 0 <= self.used <= 10000):
            return "fresh measurement required"
        if type(self.maximum) is not int or not 0 < self.maximum <= 10000:
            return "upper bound required"
        return None


def _valid_id(key):
    return isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key) is not None


def reserve(path, account, attempt, windows, *, approved=False):
    """Return 'reserved' only once. A failure or crash still spends the reservation.

    Use opaque local IDs and all applicable windows. An exception means stop.
    The caller must check permissions and machine load independently.
    """
    if approved is not True:
        return "approval required"
    if not _valid_id(account) or not _valid_id(attempt):
        return "invalid local id"
    if not isinstance(path, Path) or not path.is_absolute():
        return "persistent ledger required"
    windows = tuple(windows)
    if not windows:
        return "limit required"
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS attempts (
            account TEXT, attempt TEXT, started INTEGER, finished INTEGER,
            PRIMARY KEY(account, attempt))""")
        db.execute("CREATE INDEX IF NOT EXISTS by_start ON attempts(account, started)")
        db.execute("""CREATE TABLE IF NOT EXISTS charges (
            account TEXT, attempt TEXT, window_start INTEGER, window_end INTEGER, bound INTEGER,
            PRIMARY KEY(account, attempt, window_start, window_end))""")
        now = int(time.time())
        if db.execute("SELECT 1 FROM attempts WHERE account=? AND attempt=?",
                      (account, attempt)).fetchone():
            return "already charged"
        if db.execute("SELECT 1 FROM attempts WHERE account=? AND started>? LIMIT 1",
                      (account, now)).fetchone():
            return "check clock"
        charges = []
        for window in windows:
            reason = window.check(now)
            if reason:
                return reason
            if window.unit == "steps":
                count, = db.execute("SELECT count(*) FROM attempts WHERE account=? AND started>=?",
                                    (account, window.start)).fetchone()
                if count >= window.cap:
                    return "step limit"
            else:
                # An unresolved attempt may predate this policy or a corrected reset.
                # Without a bound for this exact window its cost is unknown.
                missing, total = db.execute("""
                    SELECT count(*) - count(bound), coalesce(sum(bound), 0)
                    FROM attempts LEFT JOIN charges
                    ON attempts.account=charges.account AND attempts.attempt=charges.attempt
                    AND window_start=? AND window_end=?
                    WHERE attempts.account=? AND (finished IS NULL OR finished>=?)""",
                    (window.start, window.end, account, window.observed)).fetchone()
                if missing:
                    return "reconcile prior window"
                if window.used + total + window.maximum > window.cap:
                    return "account limit"
                charges.append((account, attempt, window.start, window.end, window.maximum))
        db.execute("INSERT INTO attempts VALUES (?,?,?,NULL)", (account, attempt, now))
        db.executemany("INSERT INTO charges VALUES (?,?,?,?,?)", charges)
        db.commit()
    return "reserved"


def pending(path, account):
    """Read unfinished attempt IDs for reconciliation. This never authorizes dispatch."""
    if not isinstance(path, Path) or not path.is_absolute():
        raise ValueError("persistent ledger required")
    if not _valid_id(account):
        raise ValueError("invalid local id")
    # Opening a missing ledger as a new database could hide a recovery error.
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("""SELECT attempt FROM attempts
                          WHERE account=? AND finished IS NULL ORDER BY started, attempt""",
                          (account,))
        return [row[0] for row in rows]


def finish(path, account, attempt):
    """Mark a reconciled attempt complete. Never refund a step or launch more work."""
    if not isinstance(path, Path) or not path.is_absolute():
        raise ValueError("persistent ledger required")
    # SQLite would otherwise treat True and the attempt ID "1" as the same key.
    if not _valid_id(account) or not _valid_id(attempt):
        raise ValueError("invalid local id")
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT started, finished FROM attempts WHERE account=? AND attempt=?",
                         (account, attempt)).fetchone()
        if row is None:
            raise ValueError("unknown reservation")
        if row[1] is not None:
            return
        now = int(time.time())
        if now < row[0]:
            raise ValueError("check clock")
        db.execute("UPDATE attempts SET finished=? WHERE account=? AND attempt=?",
                   (now, account, attempt))
        db.commit()
