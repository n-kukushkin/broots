"""Everything the family folder says, in one SQLite file that can be asked quickly. The files stay the only truth.

.broots/index.sqlite is made from family.md, the tree, the registers, the log of archive requests, stories, texts and the public modules. Delete it and
the next question builds it again. Nothing is ever written into it alone, with one exception that is a copy and not a truth: earlier versions of the
files, kept so that a lost line can be brought back.

Every question first compares the files with what was read. Only the places that changed are read again. Many programs may ask while one builds: they see the last
complete state. Changes go the other way: commits.py writes the files, refuses whoever read an older state, and the index follows.
"""
import argparse
import bisect
import contextlib
import datetime
import functools
import hashlib
import itertools
import json
import os
import re
import sqlite3
import sys
import unicodedata
import zlib
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

from . import commits, inquiry, textio, together
from .coverage import outcome
from .evidence import clean, read_rows, split_ids, standing, status_of
from .family import Record
from .names import name_words
from .research import REGISTERS, from_tables, from_tree
from .tree import Tree, unpack

TOKENS = "tokenize = \"unicode61 remove_diacritics 2\""  # where a word begins and ends
VERSION = 1  # of the tables below. Another number: the index is built anew
MARK = 0x62726F6F  # application_id, so that no other database is ever overwritten
MODULES = Path(__file__).resolve().parent / "modules"
TEXTS, TEXT_LIMIT = (".md", ".txt"), 20_000_000
KEEP, KEEP_LARGE, LARGE = 50, 3, 1_000_000  # earlier versions of one file
LEAD = ("the tree", "the registers", "family.md")  # which place is read first; not which one is right

TABLES = """
person(place, id, name, sex, living, also)
name(place, person, name)
name_word(place, person, name, word)
link(place, kind, a, b, role, status, standing, why)
link_source(place, kind, a, b, source, side)
event(place, id, kind, date, first, last, where_, standing, words)
event_person(place, event, person)
event_source(place, event, source, side)
claim(place, id, text, kind, status, standing, why)
claim_person(place, claim, person)
claim_source(place, claim, source, side)
source(place, id, title, kind, date, kept, reference, link, origin, summary)
source_person(place, source, person)
search(place, id, day, source, goal, query, filters, scope, result, outcome, next)
search_person(place, search, person)
fact(place, id, owner, kind, value, date, where_, details, status, sources, why, origin)
record(place, xref, kind, value, details)
change(place, number, time, actor, why, what, key, before, after)
request(place, id, status, question, institution, wanted, period, follow_up, updated)
request_event(place, request, number, time, kind, actor, body)
directory(place, kind, id, country, title, status, checked, body)
"""
INDEXES = ("person(id, place)", "name_word(word)", "name_word(person, place)", "name(person, place)", "link(b, kind, place)", "link(a, kind, place)", "link_source(source, place)", "event(id, place)", "event(kind, first)",
           "event_person(person, place)", "event_person(event, place)", "event_source(source, place)", "event_source(event, place)", "claim(id, place)", "claim_person(person, place)", "claim_source(source, place)",
           "claim_source(claim, place)", "source(id, place)", "source_person(person, place)", "search(id, place)", "search_person(person, place)", "fact(owner)", "record(xref)", "change(key)", "request_event(request)", "directory(id)")
VIEWS = {
    "leading": "SELECT value AS place FROM meta WHERE key = 'lead'",
    "people": "SELECT person.* FROM person JOIN leading USING (place)",
    "parents": "SELECT link.a AS parent, link.b AS child, link.role, link.status, link.standing, link.why FROM link JOIN leading USING (place) WHERE kind = 'parent-of' AND standing != 'refuted'",
    "claim_evidence": "SELECT claim.place, claim.id AS claim, claim.text, claim.standing, claim_source.side, claim_source.source AS source, source.title, source.origin FROM claim "
                      "JOIN claim_source ON claim_source.place = claim.place AND claim_source.claim = claim.id LEFT JOIN source ON source.place = claim.place AND source.id = claim_source.source",
    "dangling": "SELECT place, 'claim' AS what, claim AS id, source AS missing FROM claim_source AS one WHERE place != 'the tree' AND NOT EXISTS (SELECT 1 FROM source WHERE source.place = one.place AND source.id = one.source) "
                "UNION ALL SELECT place, 'link', a || ' ' || b, source FROM link_source AS one WHERE place != 'the tree' AND NOT EXISTS (SELECT 1 FROM source WHERE source.place = one.place AND source.id = one.source) "
                "UNION ALL SELECT place, 'claim', claim, person FROM claim_person AS one WHERE NOT EXISTS (SELECT 1 FROM person WHERE person.place = one.place AND person.id = one.person)",
}
PLACES = ("family.md", "the tree", "the registers", "requests", "directory")  # each is read as a whole; texts one by one


def folded(text, words=True):
    """The Russian yo as ye, the way most people write it. Case and other accents are the business of the search in all words; without it the text itself is folded."""
    text = text.replace("\u0451", "\u0435").replace("\u0401", "\u0415")
    return text if words else text.casefold()


def stamp(path):
    """Tells without reading whether a file is still the same."""
    info = os.stat(path)
    return [info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def asks(question):
    """A question sees the files as they are now, and one state of the index for the whole answer."""
    @functools.wraps(question)
    def asked(store, *args, **more):
        store.refresh()
        store.db.execute("BEGIN")
        try:
            return question(store, *args, **more)
        finally:
            store.db.execute("COMMIT")
    return asked


def whole(word):
    """The beginning of a short number is in half of all rows: "3" stands for 3 and not for 3000, which is also what a call number means."""
    last = word.split()[-1]
    return last.isdigit() and len(last) < 3


def excerpts(bodies, tokens):
    """For each text the place that holds most of the words, with the words in brackets.

    SQLite finds and marks them, so that words end where they end in the search itself; but in short pieces, because a long table with many numbers takes minutes.
    """
    ways = [f'"{one}"' + ("" if whole(one) else "*") for one in tokens]
    longest = max([8, *(len(re.findall(r"[^\W_]+", one)) for one in tokens)])
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"CREATE VIRTUAL TABLE piece USING fts5(body, {TOKENS})")
        for body in bodies:
            body = body.replace("\x02", " ").replace("\x03", " ")  # our marks
            db.execute("DELETE FROM piece")
            db.executemany("INSERT INTO piece(rowid, body) VALUES (?, ?)", pieces(body, words=longest))
            for query in (" AND ".join(ways), " OR ".join(ways)):
                found = db.execute("SELECT rowid FROM piece WHERE piece MATCH ? ORDER BY rank, rowid LIMIT 1", (query,)).fetchone()
                if found:
                    marked = db.execute("SELECT highlight(piece, 0, char(2), char(3)) FROM piece WHERE piece MATCH ? AND rowid = ?", (query, found[0])).fetchone()[0]
                    yield passage(marked, tokens, found[0] > 1)
                    break
            else:
                yield " ".join(body[:160].split())


def passage(marked, tokens, later, room=16):
    """About sixteen words around the best place of a marked piece. snippet() of SQLite would do, but it cuts a phrase at its edge."""
    parts, hits, size = [], [], 0
    for part in marked.split("\x02"):
        inside, end, rest = part.partition("\x03")
        if end:
            hits.append((size, size + len(inside)))
        parts.append(inside + rest)
        size += len(parts[-1])
    text, wanted = "".join(parts), [plain(one) + (" " if whole(one) else "") for one in tokens]
    signs = "".join("x" if sign.isalnum() or unicodedata.category(sign)[0] == "M" else " " for sign in text)
    starts = [found.start() for found in re.finditer("x+", signs)] or [0]
    best, most = hits[:1], 0
    for number, (begin, _) in enumerate(hits):
        at = max(0, bisect.bisect_right(starts, begin) - 1) + room
        near = [hits[number], *itertools.takewhile(lambda hit: at >= len(starts) or hit[1] <= starts[at], hits[number + 1:number + room])]
        kinds = len({one for one in wanted for begin, end in near if one in plain(text[begin:end]) + " "})
        if kinds > most:
            best, most = near, kinds
        if most == len(wanted):
            break
    first, last = max(0, bisect.bisect_right(starts, best[0][0]) - 1), bisect.bisect_left(starts, best[-1][1])
    spare = max(0, room - (last - first))
    first, last = max(0, first - spare // 2), last + spare - spare // 2
    begin, end = starts[first] if first else 0, starts[last] if last < len(starts) else len(text)
    shown, at = [], begin
    for one, two in hits:
        if begin <= one and two <= end:
            shown += [text[at:one], "[", text[one:two], "]"]
            at = two
    return ("... " if later or begin else "") + " ".join("".join([*shown, text[at:end]]).split()) + (" ..." if end < len(text) else "")


def plain(text):
    """Letters and digits without marks, with a space before each word."""
    bare = "".join(sign for sign in unicodedata.normalize("NFKD", text.casefold()) if unicodedata.category(sign)[0] != "M")
    return "".join(" " + word for word in re.findall(r"[^\W_]+", bare))


def beginnings(text):
    """Where a word begins for certain: after a space or a plain sign. A dash in an empty column is no word."""
    return [found.start() for found in re.finditer(r"[^\s\x00-\x2f\x3a-\x40\x5b-\x60\x7b-\x7f]+", text) if any(map(str.isalnum, found.group()))]


def pieces(body, size=600, over=200, words=8):
    """(number, piece): each repeats the end of the one before, at least so many words of it, so that words near each other stand together in one.

    It is cut only where a word begins for certain. Without such a place the piece grows: half a word would be a find that is none. Words are counted and not
    only signs, because the columns of a list can be empty and wide.
    """
    starts = beginnings(body)
    number, first, begin = 1, 0, 0
    while True:
        last = max(first + 2 * words, bisect.bisect_left(starts, begin + size))
        if last >= len(starts):
            break
        yield number, body[begin:starts[last]]
        first = max(first + 1, min(last - words, bisect.bisect_right(starts, starts[last] - over) - 1))
        number, begin = number + 1, starts[first]
    yield number, body[begin:]


class Store:
    """with Store(folder) as store: store.search("oak"). Reads everywhere; writes only its own index."""

    def __init__(self, folder=".", texts=()):
        self.folder = Path(folder).resolve()
        if not self.folder.is_dir():
            raise ValueError(f"{folder}: there is no such folder")
        self.path = self.folder / ".broots" / "index.sqlite"
        if self.path.parent.is_symlink() or self.path.is_symlink():
            raise ValueError(f"{self.path}: this is a link to another place; nothing was changed")
        self.path.parent.mkdir(exist_ok=True)
        self.db = None
        try:
            try:
                self.open()
            except sqlite3.DatabaseError as error:
                self.anew(error)
            if texts:
                now = sorted({*self.meta("texts", []), *(str(Path(one).resolve()) for one in texts)})
                with self.change():
                    self.put("texts", now)
        except BaseException:
            self.close()  # nobody gets this object, so nobody else could let go of the file
            raise

    def anew(self, error):
        """The index cannot be read: put it aside and begin another. The files have everything."""
        if isinstance(error, sqlite3.OperationalError) and ("locked" in str(error) or "disk" in str(error) or "unable to open" in str(error)):
            raise ValueError(f"{self.path}: {error}. If another program is building the index, try again")
        self.close()
        aside = self.path.with_name(f"aside-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.sqlite")
        for tail in ("", "-wal", "-shm"):
            if Path(f"{self.path}{tail}").exists():
                os.replace(f"{self.path}{tail}", f"{aside}{tail}")
        self.open()
        print(f"note: the index is built anew from the files ({error}). The old one is kept as {aside.name}", file=sys.stderr)

    def open(self):
        if not self.path.exists():
            os.close(os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600))  # private from the first moment
        self.db = sqlite3.connect(str(self.path), timeout=60, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("BEGIN")  # the three answers must be of one moment: another program may be making the tables just now
        mark, version = (self.db.execute(f"PRAGMA {name}").fetchone()[0] for name in ("application_id", "user_version"))
        tables = self.db.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]
        self.db.execute("COMMIT")
        if mark not in (0, MARK) or mark == 0 and (version or tables):
            self.close()
            raise ValueError(f"{self.path} is a database of another program; nothing was changed")
        try:
            self.db.execute("PRAGMA journal_mode = WAL")  # who asks does not wait for who builds
        except sqlite3.OperationalError:
            pass
        self.db.execute("PRAGMA synchronous = NORMAL")
        self.db.execute("PRAGMA foreign_keys = OFF")
        if version != VERSION or mark != MARK:
            self.create()
        wanted = {line.partition("(")[0] for line in TABLES.strip().splitlines()} | {*VIEWS, "meta", "file", "file_text", "version", *map(text_table, (*PLACES, "texts"))}
        missing = wanted - {row[0] for row in self.db.execute("SELECT name FROM sqlite_master")}
        if missing:
            raise sqlite3.DatabaseError(f"a table is missing: {min(missing)}")

    def create(self):
        with self.change():
            if self.db.execute("PRAGMA user_version").fetchone()[0] == VERSION:
                return  # somebody else was quicker
            for kind, name in [tuple(row) for row in self.db.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' AND name != 'version'")]:
                if not re.match(r"text_.*_(data|idx|content|docsize|config)$", name):
                    self.db.execute(f"DROP {kind} IF EXISTS {name}")
            self.db.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value) WITHOUT ROWID")
            self.db.execute("CREATE TABLE file(place, name, stamp, digest, PRIMARY KEY (place, name)) WITHOUT ROWID")
            self.db.execute("CREATE TABLE file_text(id INTEGER PRIMARY KEY, name UNIQUE)")
            self.db.execute("CREATE TABLE IF NOT EXISTS version(name, digest, saved, body BLOB, PRIMARY KEY (name, digest))")
            for line in TABLES.strip().splitlines():
                self.db.execute(f"CREATE TABLE {line}")
            for one in INDEXES:
                self.db.execute(f"CREATE INDEX {re.sub(r'[^a-z_]+', '_', one).strip('_')}_i ON {one}")
            for name, query in VIEWS.items():
                self.db.execute(f"CREATE VIEW {name} AS {query}")
            self.words = self.can_search()
            for place in (*PLACES, "texts"):
                self.new_text(place)
            self.put("words", self.words)
            self.db.execute(f"PRAGMA application_id = {MARK}")
            self.db.execute(f"PRAGMA user_version = {VERSION}")

    def can_search(self):
        try:
            self.db.execute("CREATE VIRTUAL TABLE temp.trial USING fts5(x)")
            self.db.execute("DROP TABLE temp.trial")
            return True
        except sqlite3.OperationalError:
            return False

    def new_text(self, place):
        name = text_table(place)
        self.db.execute(f"DROP TABLE IF EXISTS {name}")
        self.db.execute(f"CREATE VIRTUAL TABLE {name} USING fts5(kind UNINDEXED, id UNINDEXED, title, body, {TOKENS})" if self.words
                        else f"CREATE TABLE {name}(kind, id, title, body)")

    @contextmanager
    def change(self):
        """All of it or nothing, and nobody else writes meanwhile."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def close(self):
        if self.db:
            self.db.close()
            self.db = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def meta(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row and key != "lead" else row[0] if row else default

    def put(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value if key == "lead" else json.dumps(value)))

    # --- what lies in the folder

    def files(self):
        """{place: {name: path}} of everything that is read as a whole."""
        found = {place: {str(path.relative_to(self.folder)): path for path in paths} for place, paths in together.files(self.folder).items()}
        if found["the tree"]:
            journal = next(iter(found["the tree"].values())).parent / "journal.jsonl"
            found["the tree"].update({str(journal.relative_to(self.folder)): journal} if journal.is_file() else {})
        log = self.folder / "requests.jsonl"
        found["requests"] = {log.name: log} if log.is_file() else {}
        found["directory"] = {f"{path.parent.name}/{path.name}": path for path in sorted(MODULES.glob("*/*.json"))}
        return found

    def texts(self):
        """{name: path} of stories, texts and folders that were named with --texts."""
        found = {}
        for root in (self.folder / "stories", self.folder / "texts", *map(Path, self.meta("texts", []))):
            for folder, below, names in os.walk(root):
                below[:] = sorted(one for one in below if not one.startswith("."))
                for name in names:
                    path = Path(folder) / name
                    if path.suffix.lower() in TEXTS and not name.startswith(".") and (root == self.folder / "stories" or not path.is_symlink()) and path.is_file():
                        found[str(path.relative_to(self.folder)) if self.folder in path.parents else str(path)] = path
        return found

    def refresh(self):
        """Read again what has changed since the last time. Returns the names of the places that were read. Every question below begins with it."""
        try:
            return self.follow()
        except sqlite3.DatabaseError as error:
            self.anew(error)
            return self.follow()

    def follow(self):
        commits.settle(self.folder)
        for _ in range(5):
            stale = self.stale()
            if not stale:
                return []
            with textio.alone(self.folder), self.change():  # nobody changes the family while it is read
                commits.recover(self.folder)
                stale = self.stale()  # somebody else may have done it while we waited
                done = [place for place in stale if self.read(place, stale[place])]
                if self.stale():  # a file changed while it was being read
                    self.db.execute("ROLLBACK")
                    self.db.execute("BEGIN IMMEDIATE")
                    continue
                there = {row[0] for row in self.db.execute("SELECT DISTINCT place FROM person")}
                self.put("lead", next((place for place in LEAD if place in there), ""))
                self.put("revision", self.read_revision())
                self.put("built", datetime.datetime.now().isoformat(timespec="seconds"))
            return done
        raise ValueError("the files change faster than they can be read. Try again when the other program has finished")

    def read_revision(self):
        """together.revision, worked out from the files as they were read, and not from what may lie there by now."""
        written = []
        for place, name, mark in self.db.execute("SELECT place, name, digest FROM file"):
            path = Path(name)
            if place in LEAD and path.name != "journal.jsonl":
                written.append((place, path.name, mark))
            elif place == "texts" and path.parent == Path("stories") and path.suffix == ".md":
                written.append(("stories", path.name, mark))
        return together.revision_of(written)

    def stale(self):
        """{place: {name: (path, stamp)}} of places where something is new, changed or gone."""
        known, now = defaultdict(dict), {**self.files(), "texts": self.texts()}
        for place, name, mark in self.db.execute("SELECT place, name, stamp FROM file"):
            known[place][name] = mark
        found = {}
        for place, files in now.items():
            marks = {}
            for name, path in files.items():
                try:
                    marks[name] = (path, json.dumps(stamp(path)))
                except FileNotFoundError:
                    continue
            if {name: mark for name, (_, mark) in marks.items()} != known.get(place, {}):
                found[place] = marks
        return found

    def read(self, place, marks):
        """Take one place in anew. False when only the times of its files had changed."""
        before = {row["name"]: (row["stamp"], row["digest"]) for row in self.db.execute("SELECT name, stamp, digest FROM file WHERE place = ?", (place,))}
        if place == "texts":
            return self.read_texts(marks, before)
        data = {name: path.read_bytes() for name, (path, _) in marks.items()}
        same = {name: digest(one) for name, one in data.items()} == {name: old for name, (_, old) in before.items()}
        if not same:
            for line in TABLES.strip().splitlines():
                self.db.execute(f"DELETE FROM {line.partition('(')[0]} WHERE place = ?", (place,))
            self.words = self.meta("words")
            self.new_text(place)
            if data:
                getattr(self, "read_" + text_table(place)[5:])(place, data)
            for name, one in data.items() if place != "directory" else ():
                self.remember(name, one)
        self.db.execute("DELETE FROM file WHERE place = ?", (place,))
        self.db.executemany("INSERT INTO file VALUES (?, ?, ?, ?)", [(place, name, mark, digest(data[name])) for name, (_, mark) in marks.items()])
        return not same

    def remember(self, name, data):
        self.db.execute("INSERT OR IGNORE INTO version VALUES (?, ?, ?, ?)", (name, digest(data), datetime.datetime.now().isoformat(timespec="microseconds"), zlib.compress(data, 6)))
        self.db.execute("DELETE FROM version WHERE name = ? AND digest NOT IN (SELECT digest FROM version WHERE name = ? ORDER BY saved DESC LIMIT ?)", (name, name, KEEP if len(data) < LARGE else KEEP_LARGE))

    def many(self, table, rows):
        rows = iter(rows)
        first = next(rows, None)
        if first is not None:
            query = f"INSERT INTO {table} VALUES ({', '.join('?' * len(first))})"
            self.db.execute(query, first)
            self.db.executemany(query, rows)

    def text(self, place, rows):
        """(kind, id, title, body) for the search in all words."""
        self.many(text_table(place), ((kind, number, folded(title or "", self.words), folded(body or "", self.words)) for kind, number, title, body in rows))

    # --- one reader for each place

    def read_family_md(self, place, data):
        record = Record(self.folder / "family.md")
        if record.errors:
            raise ValueError("family.md needs corrections first; run \"check\"\n  " + "\n  ".join(record.errors[:5]))
        self.registers(place, record.tables())

    def read_the_registers(self, place, data):
        self.registers(place, {name: read_rows(self.folder / name, key, name == "person-register.csv") for name, key in REGISTERS.items()})

    def registers(self, place, tables):
        case = from_tables(tables, self.folder)
        self.research(place, case)
        claims, sources, searches = (tables.get(name, []) for name in ("claims-register.csv", "artifact-register.csv", "search-log.csv"))
        self.many("claim", ((place, clean(row, "claim_id"), clean(row, "claim_text"), clean(row, "claim_type"), status_of(row), standing(row), clean(row, "rationale")) for row in claims))
        self.many("claim_person", ((place, clean(row, "claim_id"), one) for row in claims for one in split_ids(clean(row, "subject_person_ids"))))
        self.many("claim_source", ((place, clean(row, "claim_id"), one, side) for row in claims for column, side in (("artifact_ids", "for"), ("contradicting_artifact_ids", "against")) for one in split_ids(clean(row, column))))
        self.many("source", ((place, clean(row, "artifact_id"), clean(row, "source_title"), clean(row, "source_type"), clean(row, "record_date"), clean(row, "repository_or_archive"), clean(row, "archival_reference"),
                              clean(row, "source_url_or_path"), clean(row, "independence_group"), clean(row, "summary")) for row in sources))
        self.many("source_person", ((place, clean(row, "artifact_id"), one) for row in sources for one in split_ids(clean(row, "person_ids"))))
        self.many("search", ((place, clean(row, "search_id"), clean(row, "timestamp"), clean(row, "source_or_domain"), clean(row, "research_goal"), clean(row, "query"), clean(row, "filters"), clean(row, "scope"),
                              clean(row, "result_status"), outcome(clean(row, "result_status"), clean(row, "blocker")), clean(row, "next_step")) for row in searches))
        self.many("search_person", ((place, clean(row, "search_id"), one) for row in searches for one in split_ids(clean(row, "target_person_ids"))))
        whole = lambda row: " | ".join(value for value in row.values() if isinstance(value, str) and value)
        for kind, name, key, title in (("claim", "claims-register.csv", "claim_id", "claim_type"), ("source", "artifact-register.csv", "artifact_id", "source_title"), ("search", "search-log.csv", "search_id", "source_or_domain"),
                                       ("person", "person-register.csv", "person_id", "preferred_label"), ("link", "relationship-register.csv", "relationship_id", "relationship_type")):
            self.text(place, ((kind, clean(row, key), clean(row, title), whole(row)) for row in tables.get(name, [])))

    def read_the_tree(self, place, data):
        tree = Tree.load(next(path for path in together.files(self.folder)["the tree"]).parent)
        self.research(place, from_tree(tree, tree.folder))
        self.many("fact", ((place, *(row[column] for column in ("fact_id", "owner", "kind", "value", "date", "place", "details", "status", "source_ids", "why", "origin"))) for row in tree.facts))
        self.many("record", ((place, row["xref"], row["kind"], row["value"], row["details"]) for row in tree.records))
        self.many("source", ((place, row["xref"], next((node.value for node in unpack(row["details"]) if node.tag == "TITL"), "") or row["value"], "tree", "", "", "", "", row["xref"], "") for row in tree.records if row["kind"] == "SOUR"))
        ids = {row["xref"]: row["person_id"] for row in tree.people}
        words = defaultdict(list)
        for row in tree.facts:
            words[ids.get(row["owner"], row["owner"])] += [part for part in (row["value"], row["date"], row["place"], row["why"], *(node.value for node in every(unpack(row["details"])))) if part]
        self.text(place, (("person", row["person_id"], row["name"], " | ".join(words.pop(row["person_id"], []))) for row in tree.people))
        self.text(place, (("family", owner, "", " | ".join(parts)) for owner, parts in words.items()))
        self.text(place, (("record", row["xref"], row["kind"], " | ".join([row["value"], *(node.value for node in every(unpack(row["details"])) if node.value)])) for row in tree.records))
        journal = tree.folder / "journal.jsonl"
        with open(journal, encoding="utf-8") if journal.is_file() else open(os.devnull, encoding="utf-8") as lines:
            for line in lines:
                entry = json.loads(line)
                many = len(entry["rows"]) > 1000  # an import: the rows are the tables themselves
                self.many("change", [(place, entry["change"], entry["time"], entry.get("actor", ""), entry["why"], "", "", "", f"{len(entry['rows'])} rows")] if many else (
                    (place, entry["change"], entry["time"], entry.get("actor", ""), entry["why"], row["table"], " ".join(row["key"]), json.dumps(row["before"], ensure_ascii=False), json.dumps(row["after"], ensure_ascii=False))
                    for row in entry["rows"]))

    def research(self, place, case):
        """People, links and dated events: the same from every place, because research.py has read them."""
        self.many("person", ((place, one.id, one.name, one.sex, one.living, "; ".join(one.also)) for one in case.people.values()))
        self.many("name", ((place, one.id, name) for one in case.people.values() for name in dict.fromkeys((one.name, *one.also)) if name))
        self.many("name_word", ((place, one.id, name, word) for one in case.people.values() for name in dict.fromkeys((one.name, *one.also)) for word in dict.fromkeys(name_words(name))))
        self.many("link", ((place, kind, a, b, link["role"], link["status"], link["standing"], "; ".join(link["why"])) for (kind, a, b), link in case.links.items()))
        self.many("link", ((place, "parent-of", a, b, role or "", "contradicted", "refuted", "") for a, b, role in sorted(case.rejected, key=str) if ("parent-of", a, b) not in case.links))
        self.many("link_source", ((place, *key, source, side) for key, link in case.links.items() for column, side in (("sources", "for"), ("against", "against")) for source in link[column]))
        day = lambda one: one.isoformat() if one else ""
        self.many("event", ((place, one.id, one.kind, one.date.text, day(one.date.first), day(one.date.last), one.place, one.standing, one.words) for one in case.events))
        self.many("event_person", ((place, one.id, person) for one in case.events for person in one.people))
        self.many("event_source", ((place, one.id, source, "for") for one in case.events for source in one.sources))

    def read_requests(self, place, data):
        state = inquiry.requests(self.folder)  # one reader for the log
        for number, now in state.items():
            self.many("request_event", ((place, number, at, one["time"], one["event"], one.get("by", ""), json.dumps(one, ensure_ascii=False)) for at, one in enumerate(now["events"], 1)))
            self.text(place, (("request", number, now.get("wanted", ""), " | ".join(str(value) for value in one.values())) for one in now["events"]))
        self.many("request", ((place, number, *(now.get(key, "") for key in ("status", "question", "institution", "wanted", "period", "follow_up", "updated"))) for number, now in state.items()))

    def read_directory(self, place, data):
        rows = []
        for name, one in data.items():
            country, _, file = name.partition("/")
            found = json.loads(one.decode("utf-8"))
            for kind, entries in ({file[:-6]: found}.items() if isinstance(found, list) else ((key[:-1], value) for key, value in found.items() if isinstance(value, list)) if file == "offices.json" else ()):
                rows += [(place, kind, row["id"], country, row.get("name") or row.get("place") or str(row.get("purpose") or row.get("type") or ""), row.get("status") or row.get("level") or "", row.get("checked") or row.get("observed") or "",
                          json.dumps(row, ensure_ascii=False)) for row in entries]
        self.many("directory", rows)
        self.text(place, ((row[1], row[2], row[4], row[7]) for row in rows))

    def read_texts(self, marks, before):
        self.words = self.meta("words")
        table, changed = text_table("texts"), False
        for name in [name for name in before if name not in marks or before[name][0] != marks[name][1]]:
            if name in marks and digest(marks[name][0].read_bytes()) == before[name][1]:
                self.db.execute("UPDATE file SET stamp = ? WHERE place = 'texts' AND name = ?", (marks[name][1], name))
                continue
            row = self.db.execute("SELECT id FROM file_text WHERE name = ?", (name,)).fetchone()
            if row:
                self.db.execute(f"DELETE FROM {table} WHERE rowid = ?", (row[0],))
                self.db.execute("DELETE FROM file_text WHERE name = ?", (name,))
            self.db.execute("DELETE FROM file WHERE place = 'texts' AND name = ?", (name,))
            changed = True
        have = {row[0] for row in self.db.execute("SELECT name FROM file WHERE place = 'texts'")}
        for name, (path, mark) in marks.items():
            if name in have:
                continue
            data, changed = path.read_bytes(), True
            body = textio.decode(data) if len(data) <= TEXT_LIMIT else ""
            row = self.db.execute("INSERT INTO file_text(name) VALUES (?)", (name,)).lastrowid
            self.db.execute(f"INSERT INTO {table}(rowid, kind, id, title, body) VALUES (?, 'text', ?, ?, ?)", (row, name, folded(Path(name).stem, self.words), folded(body, self.words)))
            self.db.execute("INSERT INTO file VALUES ('texts', ?, ?, ?)", (name, mark, digest(data)))
            if name.startswith("stories") and self.folder in path.parents:
                self.remember(name, data)
        return changed

    # --- questions. Each returns plain data

    def rows(self, query, *values):
        return [dict(row) for row in self.db.execute(query, values)]

    @asks
    def status(self):
        count = lambda table: self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        return {"revision": self.meta("revision"), "built": self.meta("built"), "leading": self.meta("lead"), "places": [row[0] for row in self.db.execute("SELECT DISTINCT place FROM file WHERE place != 'directory'")],
                **{f"{table}s": count(table) for table in ("link", "event", "claim", "source", "fact", "change", "request")}, "people": count("people"), "searches": count("search"),
                "texts": self.db.execute("SELECT count(*) FROM file WHERE place = 'texts'").fetchone()[0], "directory": count("directory"), "all_words": bool(self.meta("words"))}

    @asks
    def person(self, number):
        """One card with everything that hangs on it, from every place that knows the number."""
        cards = self.rows("SELECT * FROM person WHERE id = ?", number)
        if not cards:
            raise ValueError(f"{number}: there is no such person")
        named = "SELECT link.place, {0} AS id, (SELECT name FROM person WHERE person.place = link.place AND person.id = {0}) AS name, role, status, standing, why FROM link WHERE {1} = ? AND kind = ?"
        return {"cards": cards, "names": self.rows("SELECT place, name FROM name WHERE person = ?", number), "parents": self.rows(named.format("a", "b"), number, "parent-of"),
                "children": self.rows(named.format("b", "a"), number, "parent-of"), "partners": self.rows(named.format("a", "b"), number, "spouse-of") + self.rows(named.format("b", "a"), number, "spouse-of"),
                "events": self.rows("SELECT event.* FROM event JOIN event_person ON event_person.place = event.place AND event_person.event = event.id WHERE person = ? ORDER BY first", number),
                "claims": self.rows("SELECT claim.* FROM claim JOIN claim_person ON claim_person.place = claim.place AND claim_person.claim = claim.id WHERE person = ?", number),
                "sources": self.rows("SELECT source.* FROM source JOIN source_person ON source_person.place = source.place AND source_person.source = source.id WHERE person = ?", number),
                "searches": self.rows("SELECT search.* FROM search JOIN search_person ON search_person.place = search.place AND search_person.search = search.id WHERE person = ?", number)}

    @asks
    def find(self, name, most=50):
        """People whose name holds all these words, or their beginnings."""
        words = name_words(name)
        if not words:
            return []
        words.sort(key=len, reverse=True)  # the longest one leaves the fewest people
        begins = "one.word >= ? AND one.word < ? || char(1114111)"
        more = " AND EXISTS (SELECT 1 FROM name_word AS one WHERE one.person = person.id AND one.place = person.place AND one.name = first.name AND {})".format(begins)
        return self.rows(f"SELECT DISTINCT person.place, person.id, person.name, person.living FROM name_word AS first CROSS JOIN person ON person.id = first.person AND person.place = first.place WHERE {begins.replace('one.', 'first.')}"
                         + more * (len(words) - 1) + " LIMIT ?", *(word for one in words for word in (one, one)), most)

    @asks
    def search(self, words, most=20, kinds=()):
        """Rows and texts that hold all these words, best first. A word finds its longer forms, a number of one or two digits only itself; "words in quotation marks" must stand together."""
        parts = [(quoted or word) for quoted, word in re.findall(r"\"([^\"]+)\"|(\S+)", words)]
        word = r"[^\W_]+" if self.meta("words") else r"\w+"  # an underscore ends a word of SQLite; without its search the letters themselves are looked for
        tokens = [" ".join(re.findall(word, folded(part, False))) for part in parts]
        tokens = [one for one in tokens if one]
        if not tokens:
            return []
        found = []
        for place in (*PLACES, "texts"):
            table = text_table(place)
            only = f" AND kind IN ({', '.join('?' * len(kinds))})" if kinds else ""
            if self.meta("words"):
                query = " AND ".join(f'"{one}"' + ("" if whole(one) else "*") for one in tokens)
                rows = self.rows(f"SELECT rowid, kind, id, title, rank FROM {table} WHERE {table} MATCH ? AND rank MATCH 'bm25(0, 0, 5, 1)'{only} ORDER BY rank LIMIT ?", query, *kinds, most)
            else:
                where = " AND ".join("instr(title || ' ' || body, ?) > 0" for _ in tokens)
                rows = self.rows(f"SELECT kind, id, title, substr(body, max(1, instr(body, ?) - 60), 160) AS words, 0 AS rank FROM {table} WHERE {where}{only} LIMIT ?", tokens[0], *tokens, *kinds, most)
            found += [dict(row, place=place) for row in rows]
        found = sorted(found, key=lambda row: row["rank"])[:most]
        if self.meta("words"):
            bodies = [self.db.execute(f"SELECT body FROM {text_table(row['place'])} WHERE rowid = ?", (row.pop("rowid"),)).fetchone()[0] or "" for row in found]
            for row, words in zip(found, excerpts(bodies, tokens)):
                row["words"] = words
        return found

    @asks
    def ancestors(self, number, most=60):
        """[(generation, parent, child, standing)] upwards in the leading place, rejected links left out. The shortest way to each."""
        return self.rows("WITH RECURSIVE up(person, child, generation, standing, role) AS (SELECT ?, NULL, 0, '', '' UNION SELECT parents.parent, parents.child, up.generation + 1, parents.standing, parents.role FROM up "
                         "CROSS JOIN parents ON parents.child = up.person WHERE up.generation < ?) SELECT min(generation) AS generation, person, people.name, child, standing, role FROM up CROSS JOIN people ON people.id = up.person "
                         "WHERE generation > 0 GROUP BY person, child ORDER BY generation, person", number, most)

    @asks
    def sql(self, query, values=(), most=1000):
        """Any question in SQL. It cannot change anything, open another file or run for ever."""
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, getattr(sqlite3, "SQLITE_RECURSIVE", 33)}
        steps = [0]

        def enough():
            steps[0] += 1
            return steps[0] > 20_000  # about 200 million steps
        self.db.set_authorizer(lambda action, one, two, *_: sqlite3.SQLITE_OK if action in allowed and not (action == sqlite3.SQLITE_FUNCTION and two == "load_extension") else sqlite3.SQLITE_DENY)
        self.db.set_progress_handler(enough, 10_000)
        try:
            return [dict(row) for row in self.db.execute(query, values).fetchmany(most)]
        except sqlite3.OperationalError as error:
            raise ValueError("this question takes too long. Ask for less" if "interrupted" in str(error) else str(error))
        except sqlite3.DatabaseError as error:
            raise ValueError("only questions are allowed here (SELECT ...)" if "not authorized" in str(error) else str(error))
        except sqlite3.Warning as error:  # two questions at once
            raise ValueError(str(error))
        finally:
            self.db.set_progress_handler(None, 0)
            self.db.set_authorizer(None) if sys.version_info >= (3, 11) else self.db.set_authorizer(lambda *_: sqlite3.SQLITE_OK)

    @asks
    def versions(self, name=""):
        return self.rows("SELECT name, substr(digest, 1, 12) AS version, saved, length(body) AS packed FROM version WHERE name = ? OR ? = '' ORDER BY saved DESC", name, name)

    def earlier(self, name, version):
        """The bytes of one earlier version."""
        found = self.db.execute("SELECT digest, body FROM version WHERE name = ? AND digest LIKE ? || '%'", (name, version)).fetchall()
        if len(found) != 1:
            raise ValueError(f"{name}: {len(found)} versions begin with {version}")
        data = zlib.decompress(found[0]["body"])
        if digest(data) != found[0]["digest"]:
            raise ValueError(f"{name} {version}: this copy is damaged")
        return data


def every(nodes):
    for node in nodes:
        yield node
        yield from every(node.kids)


def text_table(place):
    return "text_" + re.sub(r"\W", "_", place)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots store", description="Ask the whole family folder at once. The files stay the truth; the index is made from them and can be deleted.")
    parser.add_argument("--case", default=".", help="family folder (default: this folder)")
    parser.add_argument("--texts", action="append", default=[], metavar="DIR", help="also search the .md and .txt files of this folder, from now on")
    parser.add_argument("--json", action="store_true")
    todo = parser.add_subparsers(dest="do", required=True)
    todo.add_parser("rebuild", help="put the index aside and make it again from the files; earlier versions of files stay with the old one")
    todo.add_parser("status", help="what is in the index, and the revision of the family")
    one = todo.add_parser("find", help="people by name")
    one.add_argument("name")
    one = todo.add_parser("search", help="all words, in rows, letters, stories and the public directory")
    one.add_argument("words")
    one.add_argument("--kind", action="append", default=[], help="only person, source, claim, search, text, request, institution ...")
    one.add_argument("--most", type=int, default=20)
    one = todo.add_parser("person", help="one card with everything that hangs on it")
    one.add_argument("id")
    one = todo.add_parser("ancestors", help="everybody above one person")
    one.add_argument("id")
    one = todo.add_parser("sql", help="a question in SQL; nothing can be changed by it. Tables: " + ", ".join(line.partition("(")[0] for line in TABLES.strip().splitlines()))
    one.add_argument("query")
    one = todo.add_parser("versions", help="earlier versions of the files")
    one.add_argument("name", nargs="?", default="")
    one = todo.add_parser("restore", help="write an earlier version into a new file; the present file stays")
    one.add_argument("name")
    one.add_argument("version")
    one.add_argument("out")
    one = todo.add_parser("commit", help="replace files of the family together, only if nobody has changed them since they were read")
    one.add_argument("--base", required=True, help="the revision you read (status)")
    one.add_argument("--put", action="append", required=True, metavar="NAME=FILE", help="family.md=/path/of/the/new/text")
    one.add_argument("--why", required=True)
    one.add_argument("--by", default="", help="which agent or person")
    one.add_argument("--key", default="", help="the same key twice is one change")
    args = parser.parse_args(argv)
    try:
        if args.do == "commit":
            pairs = dict(one.split("=", 1) for one in args.put if "=" in one)
            if len(pairs) != len(args.put):
                raise ValueError("--put needs NAME=FILE, each name once")
            found = commits.commit(args.case, {name: Path(path).read_text(encoding="utf-8") for name, path in pairs.items()}, args.base, args.why, args.by, args.key)
        else:
            with Store(args.case, args.texts) as store:
                if args.do == "rebuild":
                    store.anew("asked for")
                    found = store.status()
                elif args.do == "restore":
                    data = store.earlier(args.name, args.version)
                    with open(args.out, "xb") as handle:
                        handle.write(data)
                    found = {"written": args.out, "bytes": len(data)}
                else:
                    found = {"status": store.status, "find": lambda: store.find(args.name), "search": lambda: store.search(args.words, args.most, args.kind), "person": lambda: store.person(args.id),
                             "ancestors": lambda: store.ancestors(args.id), "sql": lambda: store.sql(args.query), "versions": lambda: store.versions(args.name)}[args.do]()
    except FileExistsError as error:
        print(f"broots store: {error.filename} exists; nothing was written", file=sys.stderr)
        return 2
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"broots store: {error}", file=sys.stderr)
        return 2
    if args.json or args.do == "person":
        print(json.dumps(found, ensure_ascii=False, indent=2))
    elif isinstance(found, dict):
        print("\n".join(f"{key}: {value}" for key, value in found.items()))
    else:
        print("\n".join("  ".join(str(value) for key, value in row.items() if value not in ("", None) and key != "rank") for row in found) or "Nothing found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
