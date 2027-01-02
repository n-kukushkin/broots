"""Coordinator-only handoffs. Helpers get a packet and can return one proposal."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time


ACTIONS = {"reader": "transcription", "auditor": "finding", "researcher": "lead",
           "archivist": "draft", "editor": "revision"}


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Packet:
    role: str
    question: str
    pages: tuple

    def fingerprint(self):
        return digest([self.role, self.question, [hashlib.sha256(p).hexdigest() for p in self.pages]])


@dataclass(frozen=True)
class Grant:
    task: str
    attempt: str
    packet: Packet


def _check_ids(*keys):
    # SQLite would match a boolean or number to an unrelated text identifier.
    for key in keys:
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", key):
            raise ValueError("Expected a local identifier")


@contextmanager
def _ledger(path, *, create=False):
    if not isinstance(path, Path) or not path.is_absolute():
        raise ValueError("Use a private local ledger")
    mode = "rwc" if create else "rw"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        if create:
            db.execute("""CREATE TABLE IF NOT EXISTS handoffs (
                task TEXT, attempt TEXT PRIMARY KEY, role TEXT, packet TEXT,
                expires INTEGER, model TEXT, mark TEXT, state TEXT, answer TEXT)""")
        db.execute("UPDATE handoffs SET state='expired' WHERE state='open' AND expires<=?",
                   (int(time.time()),))
        yield db
        db.commit()


def issue(path, task, attempt, role, question, pages, *, expires, model, clean=False):
    """Pass only the packet to the helper. Keep the grant in its coordinator callback."""
    _check_ids(task, attempt, model)
    pages = tuple(pages)
    if role not in ACTIONS or not isinstance(question, str) or not question.strip():
        raise ValueError("Expected a role and a question")
    if not pages or not all(type(page) is bytes and page for page in pages):
        raise ValueError("Supply approved nonempty byte copies")
    packet = Packet(role, question, pages)
    fingerprint = packet.fingerprint()
    mark = "separate, not isolated" if clean is True else "self-check"
    with _ledger(path, create=True) as db:
        if type(expires) is not int or not int(time.time()) < expires < 2**63:
            raise ValueError("Expected a future expiry")
        if db.execute("""SELECT 1 FROM handoffs WHERE attempt=? OR
                       (task=? AND state IN ('open','submitted'))""", (attempt, task)).fetchone():
            raise ValueError("Attempt used or task already open or submitted")
        db.execute("INSERT INTO handoffs VALUES (?,?,?,?,?,?,?,'open',NULL)",
                   (task, attempt, role, fingerprint, expires, model, mark))
    return Grant(task, attempt, packet)


def submit(path, grant, action, text):
    """Seal a proposal by digest only. The coordinator keeps the original privately."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty proposal")
    _check_ids(grant.task, grant.attempt)
    packet = grant.packet
    if action != ACTIONS[packet.role]:
        raise PermissionError("Action outside this role")
    fingerprint = packet.fingerprint()
    answer = digest([grant.task, grant.attempt, fingerprint, action, text])
    with _ledger(path) as db:
        changed = db.execute("""UPDATE handoffs SET state='submitted', answer=?
            WHERE task=? AND attempt=? AND packet=? AND role=? AND state='open' AND expires>?""",
            (answer, grant.task, grant.attempt, fingerprint, packet.role, int(time.time())))
        if changed.rowcount != 1:
            raise PermissionError("No matching active grant")
    return answer


def stop(path, task, attempt):
    """Revoke this attempt only. A late stop must not cancel its successor."""
    _check_ids(task, attempt)
    with _ledger(path) as db:
        return db.execute("""UPDATE handoffs SET state='stopped'
            WHERE task=? AND attempt=? AND state='open'""", (task, attempt)).rowcount == 1


def status(path, task):
    """Coordinator view, including incomplete attempts. No automatic retry."""
    _check_ids(task)
    with _ledger(path) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM handoffs WHERE task=? ORDER BY rowid", (task,))]


def lookup(path, attempt):
    """Find a task from a budget attempt ID after restart. Return no grant or answer."""
    _check_ids(attempt)
    if not isinstance(path, Path) or not path.is_absolute():
        raise ValueError("Use a private local ledger")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT task, state, expires FROM handoffs WHERE attempt=?",
                         (attempt,)).fetchone()
    if row is None:
        return None
    task, state, expires = row
    if state == "open" and expires <= int(time.time()):
        state = "expired"
    return {"task": task, "state": state}


def compare(path, first, left, second, right):
    """Verify two sealed readings of the same packet before comparing exact text."""
    fingerprint = first.packet.fingerprint()
    if (first.attempt == second.attempt or first.packet.role not in ("reader", "auditor")
            or fingerprint != second.packet.fingerprint()):
        raise ValueError("Expected two different attempts on the same material")
    for grant, text in ((first, left), (second, right)):
        action = ACTIONS[grant.packet.role]
        expected = digest([grant.task, grant.attempt, fingerprint, action, text])
        if not any(row["attempt"] == grant.attempt and row["state"] == "submitted"
                   and row["answer"] == expected for row in status(path, grant.task)):
            raise ValueError("Unverified submission")
    return "same text" if left == right else "review differences"


def prepare(path, task, attempt, role, question, pages, *, expires, model,
            ready, reserve, clean=False):
    """Return a coordinator grant only after both checks and one budget reservation."""
    if ready() is not True:
        raise PermissionError("Coordinator paused")
    grant = issue(path, task, attempt, role, question, pages,
                  expires=expires, model=model, clean=clean)
    accepted = False
    try:
        # Never hold the task lock while waiting for the budget ledger.
        result = reserve(attempt)
        if type(result) is not str or result != "reserved":
            raise PermissionError("Budget reservation denied")
        if ready() is not True:
            raise PermissionError("Coordinator paused")
        with _ledger(path) as db:
            active = db.execute("""SELECT 1 FROM handoffs WHERE task=? AND attempt=?
                                AND state='open' AND expires>?""",
                                (task, attempt, int(time.time()))).fetchone()
            if not active:
                raise PermissionError("Attempt stopped or expired")
        accepted = True
        return grant
    finally:
        if not accepted:
            stop(path, task, attempt)
